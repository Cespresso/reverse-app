#!/bin/bash
# 実機向け arm64 の Release ビルドを 2 種類作る。
#   (a) out/bin/SecretMemo.symbols   : xcodebuild build（Release、strip なし）
#   (b) out/bin/SecretMemo.stripped  : xcodebuild archive（DEPLOYMENT_POSTPROCESSING=YES になり strip が走る）
# どちらも署名なし（CODE_SIGNING_ALLOWED=NO）。
set -euo pipefail
cd "$(dirname "$0")/.."
ROOT=$(pwd)
PROJ="$ROOT/SecretMemo/SecretMemo.xcodeproj"
OUT="$ROOT/out"
mkdir -p "$OUT/bin" "$OUT/logs"

COMMON=(-project "$PROJ" -scheme SecretMemo -configuration Release -sdk iphoneos
        -destination "generic/platform=iOS" CODE_SIGNING_ALLOWED=NO)

# (a) Release のまま
xcodebuild build "${COMMON[@]}" -derivedDataPath "$ROOT/build/dd-build" > "$OUT/logs/build-a.log" 2>&1
cp "$ROOT/build/dd-build/Build/Products/Release-iphoneos/SecretMemo.app/SecretMemo" "$OUT/bin/SecretMemo.symbols"

# (b) archive（App Store 提出前に Xcode が作るものと同じ手順）
xcodebuild archive "${COMMON[@]}" -derivedDataPath "$ROOT/build/dd-archive" \
  -archivePath "$ROOT/build/SecretMemo.xcarchive" > "$OUT/logs/build-b.log" 2>&1
cp "$ROOT/build/SecretMemo.xcarchive/Products/Applications/SecretMemo.app/SecretMemo" "$OUT/bin/SecretMemo.stripped"

# 効いたビルド設定を記録
xcodebuild -showBuildSettings "${COMMON[@]}" 2>/dev/null \
  | grep -E '^\s*(SWIFT_OPTIMIZATION_LEVEL|SWIFT_COMPILATION_MODE|GCC_OPTIMIZATION_LEVEL|DEAD_CODE_STRIPPING|STRIP_INSTALLED_PRODUCT|STRIP_STYLE|STRIP_SWIFT_SYMBOLS|DEPLOYMENT_POSTPROCESSING|DEBUG_INFORMATION_FORMAT|COPY_PHASE_STRIP|ARCHS|IPHONEOS_DEPLOYMENT_TARGET|SWIFT_VERSION|ENABLE_TESTABILITY) =' \
  > "$OUT/logs/build-settings-build.txt"
xcodebuild -showBuildSettings archive "${COMMON[@]}" 2>/dev/null \
  | grep -E '^\s*(STRIP_INSTALLED_PRODUCT|STRIP_STYLE|STRIP_SWIFT_SYMBOLS|DEPLOYMENT_POSTPROCESSING|COPY_PHASE_STRIP) =' \
  > "$OUT/logs/build-settings-archive.txt"
grep -E '^\s*/.*/strip |^Strip ' "$OUT/logs/build-b.log" > "$OUT/logs/strip-command.txt" || true

ls -l "$OUT/bin"
file "$OUT/bin"/*
