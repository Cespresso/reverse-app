#!/usr/bin/env python3
"""題材ごとに、仕込んだ文字列と名前が (a) シンボルあり / (b) シンボルなし のどこに残ったかを判定する。

探す場所:
  strings  : `strings -a` の出力
  ghidra_s : Ghidra が文字列データと認識したもの（strings.tsv）
  decomp   : Ghidra の疑似コードの文字そのまま（decompiled.c）
  imm      : 疑似コード中の 16 進の即値を ASCII に戻したもの
             （Swift は 15 バイト以下の文字列を命令の即値として埋め込むので、strings には出ない）
判定（Android 側と同じ 3 段階）: 文字列がどこかで全部見つかる=読める / 一部=一部 / なし=なし
"""
import json
import re
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "out"

CASES = [
    dict(id="B01", title="役割が名前で分かるクラスとメソッド", needles=["MemoRepository", "searchMemosByKeyword"]),
    dict(id="B02", title="どこからも呼ばれないクラス", needles=["UnusedAnalyticsTracker", "unused-tracker-event"]),
    dict(id="L07", title="コードに書いた API キー・URL", needles=["demo-api-key-7c3f9a2e1b", "api.internal.example.com"]),
    dict(id="L09", title="ログのメッセージ", needles=["refresh token stored in EncryptedPrefs"]),
    dict(id="L10", title="struct の文字列化（プロパティ名）", needles=["UserProfile", "employeeId", "sessionToken"]),
    dict(id="L12", title="case 名を文字列にする enum", needles=["SALARY_REVIEW", "INTERNAL_AUDIT"]),
    dict(id="L13", title="エラーメッセージ", needles=["Token refresh failed"]),
    dict(id="L14", title="Codable（CodingKeys 指定）", needles=["ownerDepartment", "is_confidential"]),
    dict(id="L15", title="Codable（キー名は自動生成）", needles=["deviceFingerprint", "lastSyncedAt"]),
    dict(id="L17", title="エンドポイントのパスとヘッダー名", needles=["v1/admin/users/", "/memos", "X-Internal-Admin-Token"]),
]

NAMES = {
    "クラス・型": ["DemoCases", "MemoRepository", "UnusedAnalyticsTracker", "ApiConfig", "DebugLogger", "UserProfile",
               "TokenRefresher", "TokenRefreshError", "MemoCategory", "MemoResponse", "SyncPayload", "MemoApiClient"],
    "メソッド・関数": ["runAll", "addMemo", "searchMemosByKeyword", "countMemos", "trackSecretEvent",
                 "authorizationHeader", "logLogin", "refresh", "historySize", "categoryLabel", "listMemosAsAdmin"],
    "プロパティ": ["memoStore", "apiKey", "baseURL", "employeeId", "email", "sessionToken", "history", "message",
              "memoId", "isConfidential", "ownerDepartment", "deviceFingerprint", "lastSyncedAt"],
}


def decode_immediates(c_text: str) -> str:
    """関数ごとに、16 進の即値をリトルエンディアンの ASCII として連結する。"""
    chunks = []
    for func in c_text.split("// ==== FUNCTION ")[1:]:
        s = ""
        for m in re.finditer(r"0x([0-9a-fA-F]{4,16})\b", func):
            raw = bytes.fromhex(m.group(1).rjust(16, "0"))[::-1]
            if 0xE0 <= raw[7] <= 0xEF:  # Swift の small string の 2 語目（最上位バイトが 0xE0 | 長さ）
                raw = raw[:7]
            txt = raw.rstrip(b"\0")
            if txt and all(0x20 <= b < 0x7F for b in txt):
                s += txt.decode()
            else:
                s += "\n"
        chunks.append(s)
    return "\n".join(chunks)


def load(kind: str) -> dict:
    d = OUT / kind
    decomp = (d / "ghidra/decompiled.c").read_text(errors="replace")
    funcs = (d / "ghidra/functions.tsv").read_text(errors="replace")
    return dict(
        strings=(d / "strings.txt").read_text(errors="replace"),
        ghidra_s="\n".join(l.split("\t", 2)[2] for l in (d / "ghidra/strings.tsv").read_text(errors="replace").splitlines()
                           if l.count("\t") >= 2 and l.split("\t")[1] != "__LINKEDIT"),
        decomp=decomp,
        imm=decode_immediates(decomp),
        nm=(d / "nm-defined.txt").read_text(errors="replace"),
        ghidra_fn="\n".join(l.split("\t")[4] for l in funcs.splitlines() if "\t__text\t" in l),
    )


def verdict(found: list) -> str:
    return "読める" if all(found) else ("一部" if any(found) else "なし")


def main():
    result = {"cases": [], "names": {}}
    data = {k: load(k) for k in ("symbols", "stripped")}
    for c in CASES:
        row = dict(id=c["id"], title=c["title"], needles=[])
        for kind, src in data.items():
            found_any = []
            for n in c["needles"]:
                where = [k for k in ("strings", "ghidra_s", "decomp", "imm") if n in src[k]]
                found_any.append(bool(where))
                row["needles"].append(dict(kind=kind, needle=n, where=where))
            row[kind] = verdict(found_any)
        result["cases"].append(row)

    for group, names in NAMES.items():
        rows = []
        for n in names:
            r = dict(name=n)
            for kind, src in data.items():
                where = []
                if n in src["nm"]:
                    where.append("nm")
                if n in src["ghidra_fn"]:
                    where.append("ghidra_fn")
                # メタデータ: strings の 1 行がその名前そのもの、または ObjC 互換のクラス名（_TtC...）に含まれる
                if any(line == n or (line.startswith("_Tt") and n in line) for line in src["strings"].splitlines()):
                    where.append("metadata")
                r[kind] = where
            rows.append(r)
        result["names"][group] = rows

    (OUT / "judge.json").write_text(json.dumps(result, ensure_ascii=False, indent=2))

    md = ["## 題材ごとの判定\n", "| ID | 題材 | 探した文字列 | (a) シンボルあり | (b) シンボルなし | 見つかった場所（b） |", "|---|---|---|---|---|---|"]
    for row in result["cases"]:
        needles = [x for x in row["needles"] if x["kind"] == "stripped"]
        md.append("| {} | {} | {} | {} | {} | {} |".format(
            row["id"], row["title"], "<br>".join(f"`{x['needle']}`" for x in needles),
            row["symbols"], row["stripped"],
            "<br>".join(", ".join(x["where"]) or "なし" for x in needles)))
    md.append("\n## 名前が残った場所\n")
    md.append("nm = シンボルテーブル、ghidra_fn = Ghidra が付けた関数名、metadata = Swift / ObjC のメタデータ内の文字列\n")
    for group, rows in result["names"].items():
        md += [f"### {group}\n", "| 名前 | (a) シンボルあり | (b) シンボルなし |", "|---|---|---|"]
        for r in rows:
            md.append("| `{}` | {} | {} |".format(r["name"], ", ".join(r["symbols"]) or "なし", ", ".join(r["stripped"]) or "なし"))
        md.append("")
    (OUT / "judge.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
