#!/usr/bin/env python3
"""3 種類のビルドを逆コンパイルし、検査ケースごとの比較レポートを作る。

使い方:
  python3 scripts/report.py              # APK がなければビルドし、レポートを作る
  python3 scripts/report.py --rebuild    # ビルドからやり直す
  python3 scripts/report.py --screenshots  # スライド用の PNG も作る（Chrome が必要）

出力:
  out/report/README.md        一覧表（各ケースの漏れ方・APK サイズ・keep ルール）
  out/report/cases/<id>.md    ケースごとの「元のコード → R8 後」
  out/report/html/<id>.html   スライド用の左右比較ページ
  out/report/png/<id>.png     上記のスクリーンショット（--screenshots 指定時）
"""

import argparse
import html
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from cases import CASES  # noqa: E402

SRC = ROOT / "app/src/main/java/com/example/secretmemo"
OUT = ROOT / "out"
VARIANTS = ["unminified", "release", "hardened"]
LABELS = {"unminified": "R8 なし", "release": "R8（デフォルト）", "hardened": "R8＋対策"}
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
SDK = Path.home() / "Library/Android/sdk"


def apk(variant: str) -> Path:
    return ROOT / f"app/build/outputs/apk/{variant}/app-{variant}.apk"


def build(rebuild: bool) -> None:
    if not rebuild and all(apk(v).exists() for v in VARIANTS):
        return
    tasks = [f":app:assemble{v.capitalize()}" for v in VARIANTS]
    subprocess.run([str(ROOT / "gradlew"), *tasks, "-q"], cwd=ROOT, check=True)
    shutil.rmtree(OUT / "jadx", ignore_errors=True)


def decompile(variant: str) -> Path:
    dest = OUT / "jadx" / variant
    if not dest.exists():
        # --rename-flags none: jadx 側で名前を勝手に読みやすくしない（R8 の結果をそのまま見る）
        subprocess.run(["jadx", "-q", "--rename-flags", "none", "--show-bad-code",
                        "-d", str(dest), str(apk(variant))], check=False)
    return dest


def load_mapping(variant: str) -> dict[str, str]:
    path = ROOT / f"app/build/outputs/mapping/{variant}/mapping.txt"
    mapping = {}
    if path.exists():
        for line in path.read_text().splitlines():
            m = re.match(r"^(\S+) -> (\S+):$", line)
            if m:
                mapping[m.group(1)] = m.group(2)
    return mapping


def load_texts(dest: Path) -> dict[Path, str]:
    texts = {}
    for p in dest.rglob("*"):
        if p.is_file() and p.suffix in {".java", ".xml", ".json", ".txt", ".properties"}:
            try:
                texts[p] = p.read_text(errors="replace")
            except OSError:
                pass
    return texts


def class_status(variant: str, fqcn: str, mapping: dict[str, str], dest: Path) -> tuple[str, str | None]:
    """(状態, 逆コンパイル後のクラス名) を返す。"""
    if variant == "unminified":
        return "そのまま", fqcn
    target = mapping.get(fqcn)
    if target is None:
        # mapping に載らないクラスは、未使用またはメンバーごとインライン化されて消えたもの
        return "削除", None
    if target.startswith("R8$$REMOVED"):
        return "削除（インライン化）", None
    if target == fqcn:
        return "名前そのまま（keep）", target
    return f"変更 → {target}", target


def class_file(dest: Path, name: str) -> Path:
    outer = name.split("$")[0]
    return dest / "sources" / (outer.replace(".", "/") + ".java")


def excerpt(text: str, needle: str | None, max_lines: int = 70, context: int = 14) -> str:
    lines = text.splitlines()
    if len(lines) <= max_lines or needle is None:
        return "\n".join(lines[:max_lines]) + ("\n// …（以下省略）" if len(lines) > max_lines else "")
    idx = next((i for i, l in enumerate(lines) if needle in l), 0)
    start, end = max(0, idx - context), min(len(lines), idx + context + 1)
    head = "// …（前略）\n" if start > 0 else ""
    tail = "\n// …（後略）" if end < len(lines) else ""
    return head + "\n".join(lines[start:end]) + tail


def after_snippet(case: dict, variant: str, dest: Path, texts: dict[Path, str],
                  statuses: list[tuple[str, str | None]], hits: dict[str, Path | None]) -> tuple[str, str]:
    """(表示用のファイル名, コード片) を返す。"""
    for _, name in statuses:
        if name:
            f = class_file(dest, name)
            if f.exists():
                first = next((n for n in case["needles"] if n in texts.get(f, "")), None)
                return str(f.relative_to(dest)), excerpt(texts.get(f, f.read_text()), first)
    # クラスが消えた場合は、文字列が移った先を探して見せる
    for needle, path in hits.items():
        if path is not None:
            return f"{path.relative_to(dest)}（文字列が見つかった場所）", excerpt(texts[path], needle)
    return "—", "// 見つからない（削除された）"


def collect():
    data = {}
    for v in VARIANTS:
        dest = decompile(v)
        data[v] = dict(dest=dest, mapping=load_mapping(v), texts=load_texts(dest))
    results = []
    for case in CASES:
        row = dict(case=case, variants={})
        for v in VARIANTS:
            d = data[v]
            hits = {n: next((p for p, t in d["texts"].items() if n in t), None) for n in case["needles"]}
            statuses = [class_status(v, c, d["mapping"], d["dest"]) for c in case["classes"]]
            file_label, snippet = after_snippet(case, v, d["dest"], d["texts"], statuses, hits)
            row["variants"][v] = dict(hits=hits, statuses=statuses, file=file_label, snippet=snippet)
        results.append(row)
    return results


def apk_sizes() -> list[tuple[str, int, int, str]]:
    rows = []
    analyzer = SDK / "cmdline-tools/latest/bin/apkanalyzer"
    for v in VARIANTS:
        with zipfile.ZipFile(apk(v)) as z:
            dex = sum(i.file_size for i in z.infolist() if i.filename.endswith(".dex"))
        methods = "—"
        if analyzer.exists():
            r = subprocess.run([str(analyzer), "dex", "references", str(apk(v))], capture_output=True, text=True)
            nums = [int(x.split()[-1]) for x in r.stdout.splitlines() if x.strip()]
            methods = f"{sum(nums):,}" if nums else "—"
        rows.append((v, apk(v).stat().st_size, dex, methods))
    return rows


def keep_rule_sources(variant: str = "release") -> list[tuple[str, int]]:
    path = ROOT / f"app/build/outputs/mapping/{variant}/configuration.txt"
    if not path.exists():
        return []
    counts: dict[str, int] = {}
    current = "(不明)"
    for line in path.read_text().splitlines():
        m = re.match(r"# The proguard configuration file for the following section is (.+)", line)
        if m:
            src = m.group(1)
            if " (extracted file" in src:
                # 例: "com.squareup.retrofit2:retrofit:2.11.0 (extracted file: ...)"
                current = src.split(" (extracted file")[0]
            else:
                current = Path(src).name
            continue
        if line.startswith("-keep") or line.startswith("-if"):
            counts[current] = counts.get(current, 0) + 1
    return sorted(counts.items(), key=lambda x: -x[1])


def mark(row_v: dict) -> str:
    found = [n for n, p in row_v["hits"].items() if p is not None]
    if not row_v["hits"]:
        return "—"
    if len(found) == len(row_v["hits"]):
        return "🔴 読める"
    if found:
        return "🟡 一部読める"
    return "🟢 見つからない"


def write_markdown(results, sizes, rules) -> None:
    rep = OUT / "report"
    (rep / "cases").mkdir(parents=True, exist_ok=True)
    lines = ["# 難読化デモ レポート", "",
             "`python3 scripts/report.py` で自動生成。🔴 = 探した文字列がすべて逆コンパイル結果に残っている。", "",
             "## 検査ケース一覧", "",
             "| ID | 章 | 内容 | R8 なし | R8（デフォルト） | R8＋対策 | クラスの扱い（R8 デフォルト） |",
             "|---|---|---|---|---|---|---|"]
    for r in results:
        c = r["case"]
        st = " / ".join(s for s, _ in r["variants"]["release"]["statuses"]) or "—"
        lines.append(f"| [{c['id']}](cases/{c['id']}.md) | {c['chapter']} | {c['title']} | "
                     + " | ".join(mark(r["variants"][v]) for v in VARIANTS) + f" | {st} |")
    lines += ["", "## APK サイズ（③ メリット）", "",
              "| ビルド | APK | DEX（非圧縮） | 参照メソッド数 |", "|---|---|---|---|"]
    for v, size, dex, methods in sizes:
        lines.append(f"| {LABELS[v]} | {size / 1024 / 1024:.2f} MB | {dex / 1024 / 1024:.2f} MB | {methods} |")
    lines += ["", "## keep ルールの出どころ（R8 デフォルト、上位 15 件）", "",
              "ライブラリが同梱する consumer rules も含めて、R8 に渡ったルールを数えたもの。",
              "ここに挙がるライブラリは、名前の一部が難読化されずに残る。", "",
              "| ルールの出どころ | -keep / -if の数 |", "|---|---|"]
    lines += [f"| {src} | {n} |" for src, n in rules[:15]]
    (rep / "README.md").write_text("\n".join(lines) + "\n")

    for r in results:
        c = r["case"]
        md = [f"# {c['id']} {c['title']}", "", f"**伝えたいこと**: {c['expect']}", ""]
        md += ["| | " + " | ".join(LABELS[v] for v in VARIANTS) + " |", "|---|---|---|---|"]
        for n in c["needles"]:
            md.append(f"| `{n}` | " + " | ".join("残る" if r["variants"][v]["hits"][n] else "なし" for v in VARIANTS) + " |")
        for i, cls in enumerate(c["classes"]):
            md.append(f"| `{cls.split('.')[-1]}` クラス | " + " | ".join(r["variants"][v]["statuses"][i][0] for v in VARIANTS) + " |")
        md.append("")
        if c["source"]:
            md += ["## 元の Kotlin コード", "", "```kotlin", (SRC / c["source"]).read_text().rstrip(), "```", ""]
        for v in ("release", "hardened"):
            rv = r["variants"][v]
            md += [f"## {LABELS[v]} を jadx で逆コンパイル", "", f"`{rv['file']}`", "", "```java", rv["snippet"], "```", ""]
        (rep / "cases" / f"{c['id']}.md").write_text("\n".join(md))


HTML_STYLE = """
:root { --bg:#ffffff; --fg:#1f2328; --muted:#59636e; --panel:#f6f8fa; --border:#d1d9e0;
        --red:#cf222e; --green:#1a7f37; --yellow:#9a6700; }
* { box-sizing:border-box; }
body { margin:0; padding:32px 40px; background:var(--bg); color:var(--fg);
       font-family:-apple-system,"Hiragino Sans",sans-serif; }
h1 { margin:0 0 4px; font-size:30px; }
.lead { color:var(--muted); margin:0 0 20px; font-size:18px; }
.cols { display:grid; grid-template-columns:repeat(var(--n),1fr); gap:16px; }
.col h2 { font-size:17px; margin:0 0 6px; }
.col .file { font-size:12px; color:var(--muted); margin-bottom:6px; word-break:break-all; }
pre { margin:0; background:var(--panel); border:1px solid var(--border); border-radius:8px; padding:12px;
      font:12.5px/1.45 ui-monospace,Menlo,monospace; white-space:pre-wrap; word-break:break-all; }
mark { background:#ffd8b5; color:inherit; border-radius:3px; padding:0 2px; }
table { border-collapse:collapse; margin:0 0 20px; font-size:14px; }
td, th { border:1px solid var(--border); padding:4px 10px; text-align:left; }
.found { color:var(--red); font-weight:600; } .gone { color:var(--green); font-weight:600; }
"""


def highlight(code: str, needles: list[str]) -> str:
    out = html.escape(code)
    for n in needles:
        out = out.replace(html.escape(n), f"<mark>{html.escape(n)}</mark>")
    return out


def write_html(results) -> list[Path]:
    dest = OUT / "report" / "html"
    dest.mkdir(parents=True, exist_ok=True)
    pages = []
    for r in results:
        c = r["case"]
        cols = []
        if c["source"]:
            cols.append(("元の Kotlin コード", c["source"], (SRC / c["source"]).read_text().rstrip()))
        for v in ("release", "hardened"):
            rv = r["variants"][v]
            cols.append((LABELS[v] + " の逆コンパイル結果", rv["file"], rv["snippet"]))
        table = ["<table><tr><th>探した文字列 / クラス</th>" + "".join(f"<th>{LABELS[v]}</th>" for v in VARIANTS) + "</tr>"]
        for n in c["needles"]:
            cells = "".join('<td class="found">残る</td>' if r["variants"][v]["hits"][n] else '<td class="gone">なし</td>' for v in VARIANTS)
            table.append(f"<tr><td><code>{html.escape(n)}</code></td>{cells}</tr>")
        for i, cls in enumerate(c["classes"]):
            cells = "".join(f"<td>{html.escape(r['variants'][v]['statuses'][i][0])}</td>" for v in VARIANTS)
            table.append(f"<tr><td><code>{html.escape(cls.split('.')[-1])}</code> クラス</td>{cells}</tr>")
        table.append("</table>")
        body = "".join(
            f'<div class="col"><h2>{html.escape(t)}</h2><div class="file">{html.escape(f)}</div>'
            f"<pre>{highlight(code, c['needles'])}</pre></div>" for t, f, code in cols)
        page = (f'<!doctype html><html lang="ja"><head><meta charset="utf-8"><title>{c["id"]} {html.escape(c["title"])}</title>'
                f"<style>{HTML_STYLE}</style></head><body>"
                f'<h1>{c["id"]} {html.escape(c["title"])}</h1><p class="lead">{html.escape(c["expect"])}</p>'
                + "".join(table) + f'<div class="cols" style="--n:{len(cols)}">{body}</div></body></html>')
        p = dest / f"{c['id']}.html"
        p.write_text(page)
        pages.append(p)
    return pages


def screenshots(pages: list[Path]) -> None:
    if not Path(CHROME).exists():
        print("Chrome が見つからないためスクリーンショットは省略", file=sys.stderr)
        return
    dest = OUT / "report" / "png"
    dest.mkdir(parents=True, exist_ok=True)
    for p in pages:
        subprocess.run([CHROME, "--headless=new", "--hide-scrollbars", "--force-device-scale-factor=2",
                        "--window-size=1600,1000", f"--screenshot={dest / (p.stem + '.png')}", p.as_uri()],
                       capture_output=True, check=False)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--rebuild", action="store_true")
    ap.add_argument("--screenshots", action="store_true")
    args = ap.parse_args()
    build(args.rebuild)
    results = collect()
    write_markdown(results, apk_sizes(), keep_rule_sources())
    pages = write_html(results)
    if args.screenshots:
        screenshots(pages)
    print(f"レポート: {OUT / 'report' / 'README.md'}")


if __name__ == "__main__":
    main()
