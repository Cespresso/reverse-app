# reverse-app

アプリを解析すると何が読めるのかを、自分で作ったサンプルアプリで確かめるためのリポジトリ。
Android は R8 による難読化で何が隠れて何が隠れないかを、iOS は Swift のアプリを Ghidra で解析すると何が残るかを調べている。

解析の対象は、このリポジトリのサンプルアプリを自分でビルドしたものだけ。ストアで配布されているアプリや他人のアプリは対象にしていない。
埋め込んでいる API キーや URL はすべてダミー。

## 構成

| パス | 内容 |
|---|---|
| `app/` | Android のサンプルアプリ（Kotlin、Jetpack Compose）。27 個の検査ケースを仕込んである |
| `scripts/` | Android のビルド、jadx での逆コンパイル、比較レポートの生成 |
| `ios/` | iOS のサンプルアプリ（Swift、SwiftUI）と解析スクリプト。Android と同じケースのうち 10 個を仕込んである |

アプリは「社内メモ」アプリという設定で、漏れたら困る情報（ダミーの API キー、隠し画面、API のパスなど）をケースごとに埋め込んである。
各ファイル冒頭のコメントにケース番号（B01、L07 など）を書いている。ケースの定義は [scripts/cases.py](scripts/cases.py)。

Android のサンプルアプリの画面。「デモを実行」を押すと、各ケースの処理が動いて結果が並ぶ。

| 起動直後 | デモを実行したあと |
|---|---|
| <img src="docs/images/android-main.png" width="270" alt="起動直後の画面"> | <img src="docs/images/android-demo.png" width="270" alt="デモを実行したあとの画面"> |

## Android

ビルドは 3 種類ある。

| ビルドタイプ | 内容 |
|---|---|
| `unminified` | R8 なし（比較の基準） |
| `release` | R8 のデフォルト設定のみ |
| `hardened` | R8 の設定だけでできる対策を追加（[app/proguard-hardened.pro](app/proguard-hardened.pro)） |

必要なもの: JDK 17、Android SDK、[jadx](https://github.com/skylot/jadx)（`brew install jadx`）、Python 3.10 以上、Google Chrome（PNG 出力時）

```bash
# 3 種類をビルド → jadx で逆コンパイル → 比較レポートを生成
python3 scripts/report.py --rebuild --screenshots

# エミュレータ/実機をつないだ状態で、R8 で壊れる例のクラッシュログを取り、retrace で元に戻す
python3 scripts/retrace_demo.py release
```

手で試す場合:

```bash
./gradlew :app:assembleUnminified :app:assembleRelease
jadx -q --rename-flags none --show-bad-code -d out/jadx/release app/build/outputs/apk/release/app-release.apk
grep -rn "demo-api-key-7c3f9a2e1b" out/jadx/release
```

出力は `out/` に入る（git 管理外）。

| パス | 内容 |
|---|---|
| `out/report/README.md` | 全ケースの一覧表、APK サイズ、keep ルールの出どころ |
| `out/report/cases/<id>.md` | ケースごとの「元の Kotlin → R8 後の逆コンパイル結果」 |
| `out/report/png/<id>.png` | 上記を左右に並べた画像 |
| `out/retrace/release/` | 難読化されたクラッシュログ、retrace 後のログ、アプリ画面のスクショ |
| `out/jadx/<variant>/` | 逆コンパイル結果そのもの |

## iOS

手順、環境、結果は [ios/README.md](ios/README.md) にまとめている。

必要なもの: Xcode、[Ghidra](https://github.com/NationalSecurityAgency/ghidra)（`brew install ghidra`）、Python 3

```bash
ios/scripts/build.sh           # シンボルあり・なしの 2 つのバイナリを ios/out/bin/ に作る
ios/scripts/analyze.sh         # strings / nm / Ghidra の出力を ios/out/ に書く
python3 ios/scripts/judge.py   # ケースごとの判定を ios/out/judge.md に書く
```

## 確認した環境

結果はツールのバージョンで変わる。

| 対象 | 環境 |
|---|---|
| 共通 | macOS 26.7.2、Apple Silicon |
| Android | AGP 9.4.0、Kotlin 2.4.10、Gradle 9.7.1、JDK 17、jadx 1.5.6 |
| iOS | Xcode 27.2、Swift 6.4.2、Ghidra 12.2、openjdk@25 |
