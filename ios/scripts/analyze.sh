#!/bin/bash
# 2 つのバイナリを Ghidra headless・strings・nm・otool で解析し、out/ に書き出す。
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
OUT="$ROOT/out"
GHIDRA_HOME="$(brew --prefix ghidra)/libexec"
HEADLESS="$GHIDRA_HOME/support/analyzeHeadless"
export JAVA_HOME="$(brew --prefix openjdk@25)/libexec/openjdk.jdk/Contents/Home"

for kind in symbols stripped; do
  bin="$OUT/bin/SecretMemo.$kind"
  dst="$OUT/$kind"
  mkdir -p "$dst"
  strings -a "$bin" > "$dst/strings.txt"
  nm "$bin" > "$dst/nm.txt" 2>&1 || true
  nm -U "$bin" > "$dst/nm-defined.txt" 2>&1 || true
  nm -U "$bin" | xcrun swift-demangle > "$dst/nm-defined-demangled.txt" 2>&1 || true
  otool -l "$bin" | grep -E "sectname|segname" | paste - - | sort -u > "$dst/sections.txt"
  size -m "$bin" > "$dst/size.txt"

  rm -rf "$ROOT/build/ghidra-$kind"; mkdir -p "$ROOT/build/ghidra-$kind"
  start=$(date +%s)
  "$HEADLESS" "$ROOT/build/ghidra-$kind" proj -import "$bin" -overwrite \
    -scriptPath "$ROOT/scripts/ghidra" -postScript ExportAll.java "$dst/ghidra" \
    > "$OUT/logs/ghidra-$kind.log" 2>&1
  echo "ghidra_seconds=$(( $(date +%s) - start ))" >> "$dst/ghidra/summary.txt"
  cat "$dst/ghidra/summary.txt"
done
