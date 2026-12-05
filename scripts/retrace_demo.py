#!/usr/bin/env python3
"""6 章用: 難読化されたクラッシュログを実機（エミュレータ）で取り、mapping.txt で元に戻す。

前提: adb で端末が 1 台つながっていること。
  python3 scripts/retrace_demo.py [release|hardened]

出力:
  out/retrace/<variant>/obfuscated.txt  端末で出たスタックトレース（難読化されたまま）
  out/retrace/<variant>/retraced.txt    retrace で元の名前に戻したもの
  out/retrace/<variant>/app.png         デモ実行後のアプリ画面
"""

import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SDK = Path.home() / "Library/Android/sdk"
PACKAGE = "com.example.secretmemo"


def adb(*args: str, **kw) -> subprocess.CompletedProcess:
    return subprocess.run(["adb", *args], capture_output=True, text=kw.pop("text", True), **kw)


def tap_text(label: str) -> None:
    adb("shell", "uiautomator", "dump", "/sdcard/ui.xml")
    xml = adb("shell", "cat", "/sdcard/ui.xml").stdout
    for node in ET.fromstring(xml).iter("node"):
        if label in node.get("text", ""):
            x1, y1, x2, y2 = map(int, re.findall(r"\d+", node.get("bounds")))
            adb("shell", "input", "tap", str((x1 + x2) // 2), str((y1 + y2) // 2))
            return
    raise SystemExit(f"画面に「{label}」が見つからない")


def main() -> None:
    variant = sys.argv[1] if len(sys.argv) > 1 else "release"
    apk = ROOT / f"app/build/outputs/apk/{variant}/app-{variant}.apk"
    mapping = ROOT / f"app/build/outputs/mapping/{variant}/mapping.txt"
    out = ROOT / "out/retrace" / variant
    out.mkdir(parents=True, exist_ok=True)

    adb("install", "-r", str(apk))
    adb("shell", "am", "force-stop", PACKAGE)
    adb("logcat", "-c")
    adb("shell", "am", "start", "-n", f"{PACKAGE}/.MainActivity")
    time.sleep(3)

    # 画面キャプチャ用に、先に全ケースを実行しておく
    tap_text("デモを実行")
    time.sleep(2)
    (out / "app.png").write_bytes(adb("exec-out", "screencap", "-p", text=False).stdout)

    tap_text("リフレクションで呼ぶ")
    time.sleep(2)
    log = adb("logcat", "-d", "-s", "AndroidRuntime:E").stdout
    trace = [re.sub(r"^.*?AndroidRuntime: ", "", l) for l in log.splitlines() if "AndroidRuntime" in l]
    obfuscated = "\n".join(trace) + "\n"
    (out / "obfuscated.txt").write_text(obfuscated)

    retrace = SDK / "cmdline-tools/latest/bin/retrace"
    result = subprocess.run([str(retrace), str(mapping)], input=obfuscated, capture_output=True, text=True)
    # retrace が最初に出す案内文は除く
    (out / "retraced.txt").write_text(result.stdout.replace("Waiting for stack-trace input...\n", ""))
    print(f"難読化されたまま: {out / 'obfuscated.txt'}\n元に戻したもの : {out / 'retraced.txt'}")


if __name__ == "__main__":
    main()
