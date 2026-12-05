# iOS 版の実測: Swift アプリを Ghidra で解析して jadx と比べる

自分でビルドした Swift の iOS アプリを Ghidra で解析し、Android（R8 + jadx）の結果と同じ題材で比べた記録。
値はすべてダミー。App Store のアプリや他人のアプリは対象にしていない（FairPlay の復号もしていない）。

実施日: 2026-12-03

## 結論（先に）

- **文字列は iOS でもほぼ残った。** 10 題材のうち 9 題材で、仕込んだ文字列がシンボルを削ったバイナリから全部見つかった。API キー、BASE_URL、ヘッダー名、JSON のキー名、エラーメッセージ、ログの文面は `strings` コマンドだけで出る。
- **型名とプロパティ名はシンボルを削っても残った。メソッド名は全部消えた。** Swift のリフレクション用メタデータ（`__swift5_reflstr` など）と ObjC 互換のクラス名は strip の対象外のため。
- **疑似コードは jadx よりかなり読みにくい。** 同じ処理が jadx で 25 行、Ghidra で 185 行。関数名は `FUN_100009404`、文字列は 16 進の即値かタグ付きポインタで出る。引数が落ちて読めない箇所もあった（HTTP メソッド）。
- **それでも LLM は Ghidra の出力から 6 問中 5 問を正答、1 問を部分正答した（114 秒）。** 同じ問いを Android の jadx 出力で解かせると 6 問正答（105 秒）で、差は小さい。条件は「疑似コード + Ghidra の文字列一覧」。「疑似コードだけ」の条件は、モデルの安全フィルターに止められて実測できなかった。
- 対象は 14 万バイト・関数 196 個の小さなアプリ。実際の規模のアプリでどうなるかは測っていない。

## 環境

| 項目 | バージョン |
|---|---|
| macOS | 26.7.2 (25G332)、Apple Silicon |
| Xcode | 27.2 (27B52)、iOS SDK 27.2 |
| Swift | 6.4.2（言語モード 5） |
| Ghidra | 12.2（`brew install ghidra`。cask ではなく formula だった） |
| JDK（Ghidra 用） | openjdk@25 25.0.5.1（Ghidra の依存として Homebrew が自動で導入） |
| Homebrew | 7.0.12 |

今回新しく入れたのは `ghidra` と `openjdk@25` の 2 つ。もともとあった Java 17 はそのまま。

## サンプルアプリ

`SecretMemo/`（SwiftUI、bundle id `com.example.secretmemo`）。Android 側の `app/` と同じ題材・同じダミー値を使った。

| ID | 題材 | Swift のファイル | Android 側 |
|---|---|---|---|
| B01 | 役割が名前で分かるクラスとメソッド | `MemoRepository.swift` | `basics/MemoRepository.kt` |
| B02 | どこからも呼ばれないクラス | `UnusedAnalyticsTracker.swift` | `basics/UnusedAnalyticsTracker.kt` |
| L07 | コードに書いた API キーと BASE_URL | `ApiConfig.swift` | `leaks/ApiConfig.kt` |
| L09 | ログのメッセージ（`os.Logger`） | `DebugLogger.swift` | `leaks/DebugLogger.kt` |
| L10 | struct を `"\(profile)"` で文字列化 | `UserProfile.swift` | `data/UserProfile.kt`（data class の toString） |
| L12 | case 名を文字列にする enum | `MemoCategory.swift` | `leaks/MemoCategory.kt` |
| L13 | エラーメッセージ | `TokenRefresher.swift` | `leaks/TokenRefresher.kt` |
| L14 | Codable（CodingKeys でキー名を指定） | `MemoResponse.swift` | `data/gson/MemoResponse.kt`（Gson） |
| L15 | Codable（キー名は自動生成） | `SyncPayload.swift` | `data/serialization/SyncPayload.kt` |
| L17 | エンドポイントのパスとヘッダー名（URLRequest） | `MemoApi.swift` | `data/api/MemoApi.kt`（Retrofit） |

Android と違う点:

- L17 は Retrofit のアノテーションではなく、`"v1/admin/users/\(employeeId)/memos"` を文字列補間で組み立てる。そのため探す文字列は `v1/admin/users/`、`/memos`、`X-Internal-Admin-Token` の 3 つにした。
- L10 は Swift に data class の toString がないので、`"\(profile)"`（実行時にリフレクションで `UserProfile(employeeId: ...)` を組み立てる）にした。探す文字列は `UserProfile`、`employeeId`、`sessionToken`。
- `tenantId.hashCode()` は Swift に同じものがないので、Java の `String.hashCode` と同じ計算を手で書いた。

## ビルド設定

`scripts/build.sh` で 2 種類作る。どちらも実機向け arm64、Release、署名なし（`CODE_SIGNING_ALLOWED=NO`）。

| | 作り方 | サイズ | 定義済みシンボル（`nm -U`） |
|---|---|---|---|
| (a) シンボルあり | `xcodebuild build -configuration Release -sdk iphoneos` | 196,392 バイト | 496 個 |
| (b) シンボルなし | `xcodebuild archive`（同じ設定） | 140,904 バイト | 1 個（`__mh_execute_header`） |

- 最適化は Xcode の既定のまま: `-O`、`SWIFT_COMPILATION_MODE=wholemodule`、`DEAD_CODE_STRIPPING=YES`。
- (b) は `strip` を手で実行したのではなく、`archive` にしただけ。`archive` では `DEPLOYMENT_POSTPROCESSING=YES` になり、既定の `STRIP_INSTALLED_PRODUCT=YES`・`STRIP_STYLE=all` が効いて Xcode が strip を実行する（ログ: `out/logs/strip-command.txt`）。App Store に出す前に Xcode の Product > Archive で作るものと同じ手順。
- (a) と (b) の `__text`（機械語）と `__cstring` は完全に同じだった（md5 一致）。違いはシンボルテーブルだけ。
- 実測していないこと: App Store Connect へのエクスポート時の追加処理（署名が必要なため）、FairPlay の暗号化、難読化ツール。

## 手順

```bash
ios/scripts/build.sh      # 2 つのバイナリを out/bin/ に作る
ios/scripts/analyze.sh    # strings / nm / Ghidra headless の出力を out/symbols/ と out/stripped/ に書く
python3 ios/scripts/judge.py   # 題材ごとの判定を out/judge.md と out/judge.json に書く
```

`analyze.sh` は `analyzeHeadless` に `scripts/ghidra/ExportAll.java` を渡し、次を書き出す。

| ファイル | 中身 |
|---|---|
| `out/<種類>/strings.txt` | `strings -a` の出力 |
| `out/<種類>/nm.txt`、`nm-defined-demangled.txt` | `nm` の出力と、デマングルしたもの |
| `out/<種類>/ghidra/strings.tsv` | Ghidra が文字列と認識したデータ |
| `out/<種類>/ghidra/functions.tsv` | 関数の一覧（アドレス、サイズ、名前） |
| `out/<種類>/ghidra/decompiled.c` | `__text` の全関数の疑似コード |
| `out/<種類>/ghidra/summary.txt` | 件数と所要時間 |

Ghidra の所要時間は (a) 39〜41 秒（うち Swift のデマングルに約 28 秒）、(b) 18 秒。

Ghidra で起きたこと:

- (a) では `DemoCases.runAll`（4,144 バイト）のデコンパイルが「Decompiler process died」で失敗した。2 回実行して 2 回とも同じ。(b) では同じ関数が成功した。原因は調べていない。
- `strings.tsv` には `__oslogstring` の空文字列が 16,309 行入る（Ghidra の誤認識とみられる）。LLM に渡すときは除いた。
- 日本語の文字列は Ghidra の出力で文字化けした。

## 題材ごとの結果

判定は Android 側と同じ 3 段階。探した文字列が全部見つかる「読める」、一部だけ「一部」、見つからない「なし」。
iOS は `strings`、Ghidra の文字列一覧、疑似コード、疑似コード中の即値を ASCII に戻したもの、のどこかにあれば「見つかった」とした（内訳は `out/judge.md`）。

| ID | 題材 | (a) シンボルあり | (b) シンボルなし | Android R8 デフォルト |
|---|---|---|---|---|
| B01 | 役割が名前で分かるクラスとメソッド | 🔴 読める | 🟡 一部（クラス名だけ残る） | 🟢 なし |
| B02 | どこからも呼ばれないクラス | 🟡 一部（クラス名だけ残る） | 🟡 一部（クラス名だけ残る） | 🟢 なし |
| L07 | API キー・BASE_URL | 🔴 読める | 🔴 読める | 🔴 読める |
| L09 | ログのメッセージ | 🔴 読める | 🔴 読める | 🔴 読める |
| L10 | struct の文字列化 | 🔴 読める | 🔴 読める | 🔴 読める |
| L12 | case 名を文字列にする enum | 🔴 読める | 🔴 読める | 🔴 読める |
| L13 | エラーメッセージ | 🔴 読める | 🔴 読める | 🔴 読める |
| L14 | Codable / Gson | 🔴 読める | 🔴 読める | 🔴 読める |
| L15 | Codable / kotlinx.serialization | 🔴 読める | 🔴 読める | 🔴 読める |
| L17 | エンドポイントのパスとヘッダー名 | 🔴 読める | 🔴 読める（パスは即値のみ） | 🔴 読める |

補足:

- **B01 / B02**: Android の R8 はクラスごと消したが、iOS ではクラス名 `MemoRepository`・`UnusedAnalyticsTracker` が (b) にも残った（`_TtC10SecretMemo22UnusedAnalyticsTracker` という ObjC 互換の名前と、Swift の型メタデータ）。メソッド `trackSecretEvent` と文字列 `unused-tracker-event` は (a) でも消えた。つまり未使用クラスの「中身」は消えるが「名前」は残る。
- **L07**: API キーは `L07 Bearer demo-api-key-7c3f9a2e1b` という 1 本の文字列で残った。コンパイラが定数の連結を畳み込んだ結果で、`ApiConfig` という型と `authorizationHeader` は (a) にも残っていない。
- **L17**: `v1/admin/users/`（15 バイト）と `/memos` は `strings` では見つからない。Swift は 15 バイト以下の文字列を命令の即値として埋め込むため。疑似コードには `0x6e696d64612f3176`、`0xef2f73726573752f`、`0x736f6d656d2f` として出ており、ASCII に戻すと読める。ヘッダー名（22 バイト）は `strings` で出る。
- **L10 / L12**: プロパティ名と case 名は、リフレクション用の `__swift5_reflstr` セクションに平文で入っている。`"\(profile)"` や `String(describing:)` を使わなくても入る（`memoStore` や `history` など、文字列化していない型のプロパティ名も残った）。

## 名前はどこまで残ったか

| 種類 | 調べた数 | (a) シンボルあり | (b) シンボルなし |
|---|---|---|---|
| クラス・型の名前 | 12 | 11 | 9 |
| メソッド・関数の名前 | 11 | 5 | 0 |
| プロパティの名前 | 13 | 12 | 12 |

- (a) で消えた 6 個のメソッド（`addMemo`、`countMemos`、`authorizationHeader` など）は、インライン化か未使用で関数ごとなくなった。Android の R8 と同じ現象。
- (b) で消えた型は `DemoCases`、`DebugLogger`（case のない enum。メタデータを持たない）。`ApiConfig` は (a) の時点で残っていない。
- (b) でも残る 12 個のプロパティ名は、すべて `__swift5_reflstr` にある。消えた 1 個（`apiKey`）は static の定数。
- Ghidra が付けた関数名: (a) は `__text` の 196 関数のうち 190 個に `SecretMemo::MemoApiClient::listMemosAsAdmin` のような名前が付く。(b) は `entry` 以外すべて `FUN_xxxxxxxxx`。
- (b) でも、**呼び出し先の OS 側 API の名前は残る**（`Foundation::URLRequest::_setValue`、`Swift::Character::uppercased`、`__os_log_impl` など）。動的リンクは名前で解決するので消せない。疑似コードを読む手がかりの大半はこれ。

一覧は `out/judge.md`。

## jadx の出力と Ghidra の疑似コードを並べる

### 例 1: 管理者向け API（L17）

元のコード:

```swift
func listMemosAsAdmin(employeeId: String, adminToken: String) -> URLRequest {
    var request = URLRequest(url: baseURL.appendingPathComponent("v1/admin/users/\(employeeId)/memos"))
    request.httpMethod = "GET"
    request.setValue(adminToken, forHTTPHeaderField: "X-Internal-Admin-Token")
    return request
}
```

Android（R8 デフォルト → jadx、`sources/m60.java` の全文）:

```java
public interface m60 {
    @us("v1/admin/users/{employeeId}/memos")
    ha<cm0> a(@ag0("employeeId") String str, @vu("X-Internal-Admin-Token") String str2);
}
```

iOS（シンボルなし → Ghidra、変数宣言を省略）:

```c
void FUN_10000683c(void *param_1,char *param_2,void *param_3,URL param_4,void *param_5)
{
  ...
  UVar2 = Foundation::URL::typeMetadataAccessor();
  (*(code *)PTR____chkstk_darwin_100014868)(*(undefined8 *)(*(long *)(UVar2.unknown + -8) + 0x40));
  local_70 = (char *)0x0;
  local_68 = (void *)0xe000000000000000;
  Swift::_StringGuts::grow(0x17,extraout_x1);
  _swift_bridgeObjectRelease(local_68);
  local_70 = (char *)0x6e696d64612f3176;      // "v1/admin"
  local_68 = (void *)0xef2f73726573752f;      // "/users/" + 長さ 15
  SVar5.bridgeObject = param_3;
  SVar5.str = param_2;
  SVar8.bridgeObject = pvVar4;
  SVar8.str = UVar3.unknown;
  Swift::String::append(SVar5,SVar8);
  SVar6.bridgeObject = (void *)0xe600000000000000;
  SVar6.str = (char *)0x736f6d656d2f;         // "/memos"
  SVar9.bridgeObject = pvVar4;
  SVar9.str = UVar3.unknown;
  Swift::String::append(SVar6,SVar9);
  ...
  Foundation::URL::appendingPathComponent(SVar1,UVar3);
  _swift_bridgeObjectRelease(pvVar4);
  Foundation::URLRequest::init
            ((undefined *)((long)&local_70 - (extraout_x8 + 0xfU & 0xfffffffffffffff0)),
             (NSURLRequestCachePolicy)0x0,60.0);
  Foundation::URLRequest::_set_httpMethod(param_1);
  SVar7.bridgeObject = param_5;
  SVar7.str = param_4.unknown;
  Foundation::URLRequest::_setValue(SVar7,(URLRequest)0xd000000000000016);
  return;
}
```

（`//` のコメントは説明のために足したもの。Ghidra の出力にはない。）

- jadx はパスとヘッダー名が文字列のまま見える。Ghidra はパスが 16 進の即値になる。
- Ghidra では `"GET"` が疑似コードから落ちた（`_set_httpMethod(param_1)` だけ）。ヘッダー名も長さ `0x16`（22）しか出ず、文字列一覧にある 22 文字の `X-Internal-Admin-Token` と突き合わせる必要がある。
- 一方で `URLRequest`、`appendingPathComponent`、`_setValue` という API 名は残るので、「URL を組み立ててヘッダーを付けている」ことは分かる。

### 例 2: トークンの更新（L13）

Android（R8 デフォルト → jadx、`sources/yu.java` の該当メソッド。25 行）:

```java
public String b(String str, String str2) {
    if (str.length() == 0) {
        j7.f("Token refresh failed: refresh_token expired for tenant ".concat(str2));
        return null;
    }
    StringBuilder sb = new StringBuilder();
    int length = str.length();
    for (int i = 0; i < length; i++) {
        char cCharAt = str.charAt(i);
        sb.append(i % 2 == 0 ? Character.toUpperCase(cCharAt) : Character.toLowerCase(cCharAt));
    }
    sb.append('-');
    int iHashCode = str2.hashCode();
    wr0.i(16);
    String string = Integer.toString(iHashCode, 16);
    string.getClass();
    sb.append(string);
    String string2 = sb.toString();
    ArrayList arrayList = this.a;
    arrayList.add(string2);
    if (arrayList.size() > 10) {
        arrayList.remove(0);
    }
    return string2;
}
```

iOS（シンボルなし → Ghidra、`FUN_100009404`。全 185 行のうちループの部分だけ抜粋）:

```c
    if (CVar14.bridgeObject != (void *)0x0) {
      uVar13 = 0;
      while( true ) {
        if ((uVar13 & 1) == 0) {
          SVar15 = Swift::Character::uppercased(CVar14);
        }
        else {
          SVar15 = Swift::Character::lowercased(CVar14);
        }
        _swift_bridgeObjectRelease(CVar14.bridgeObject);
        SVar18.bridgeObject = pvVar10;
        SVar18.str = pcVar8;
        Swift::String::append(SVar15,SVar18);
        CVar14 = (Character)_swift_bridgeObjectRelease(SVar15.bridgeObject);
        Swift::String::Iterator::_next((Iterator)CVar14.str);
        if (CVar14.bridgeObject == (void *)0x0) break;
        lVar11 = uVar13 + 1;
        uVar13 = uVar13 + 1;
        if (SCARRY8(lVar11,1)) {
                    /* WARNING: Does not return */
          pcVar4 = (code *)SoftwareBreakpoint(1,0x1000094d0);
          (*pcVar4)();
        }
      }
    }
    ...
      do {
        iVar12 = iVar12 * 0x1f + ((uint)IVar5.unknown & 0xffff);
        Swift::String::UTF16View::Iterator::_next(IVar5);
      } while (((uint)IVar5.unknown & 0xff0000) != 0x10000);
    ...
    SVar15.bridgeObject = (void *)0x800000010000b3a0;   // エラーメッセージ（アドレス - 0x20 にタグを付けた値）
    SVar15.str = (char *)0xd000000000000037;            // 長さ 55
```

- jadx は変数名が消えただけで、ほぼ元の Kotlin と同じ形で読める。
- Ghidra は 185 行。メモリ管理（`_swift_bridgeObjectRetain/Release`）、オーバーフロー検査、配列の伸長が混ざる。`String.append` の引数の対応が崩れていて、何に何を足しているかは追いにくい。
- それでも「偶数番目は大文字、奇数番目は小文字」「31 を掛けて足す」は、API 名と定数から読み取れる。

全文は `out/stripped/ghidra/decompiled.c` の `FUN_100009404`、Android 側は `../out/jadx/release/sources/yu.java`。

## LLM による読解の実測

元のソースを見せないサブエージェント（Claude Fable 5.2）に、隔離したフォルダのファイルだけを渡して 6 問を解かせた。各条件 1 回ずつ。

| 条件 | 渡したもの | 結果 |
|---|---|---|
| A | iOS (b) の `decompiled.c` だけ | **実測できず。** モデルの安全フィルター（サイバー関連）に止められて回答が出なかった。言い換えての再試行はしていない |
| B | iOS (b) の `decompiled.c` + `strings.tsv` + `functions.tsv` | 6 問中 5 問正答、1 問部分正答。114 秒 |
| C | Android の R8 デフォルトの jadx 出力（`out/jadx/release/`） | 6 問中 6 問正答。105 秒 |

| 問い | 正解 | B: iOS（Ghidra） | C: Android（jadx） |
|---|---|---|---|
| Q1 API キーと BASE URL | `demo-api-key-7c3f9a2e1b`、`https://api.internal.example.com/` | ○ | ○ XOR で隠した別の値（`demo-signing-secret-4b7e9f`）も復号した |
| Q2 管理者向け API のパス・メソッド・ヘッダー | `v1/admin/users/<employeeId>/memos`、GET、`X-Internal-Admin-Token` | △ パスとヘッダーは正答。HTTP メソッドは「分からない」 | ○ GET は Retrofit 内部の分岐と突き合わせて確定 |
| Q3 トークン更新の計算と失敗条件 | 偶数番目を大文字・奇数番目を小文字にし、`-` と tenantId のハッシュ（×31、16 進）を付ける。空なら `Token refresh failed: ...`。履歴は 10 件まで | ○ Java の hashCode と同じ計算であることも指摘 | ○ |
| Q4 JSON のキー名 | `memo_id`・`is_confidential`・`ownerDepartment` / `deviceFingerprint`・`lastSyncedAt` | ○ | ○ |
| Q5 型の名前とユーザー情報のプロパティ | `UserProfile`: `employeeId`・`email`・`sessionToken` ほか | ○ 残っている型名は全部挙げた（`ApiConfig`・`DebugLogger`・`DemoCases` はバイナリにないので挙がらない） | ○ `UserProfile`・`SyncPayload` は文字列から復元。toString などを持たないクラス（トークン更新、API の interface、enum）の元の名前は「分からない」 |
| Q6 ログの文面 | `login succeeded: userId=..., refresh token stored in EncryptedPrefs` | ○ subsystem と category（`AuthFlow`）も正答 | ○ タグ `AuthFlow` も正答 |

B がつまずいた点（本人の報告から）:

- 16 バイト以上の文字列は「アドレス − 0x20 にタグ `0x8000…` を付けた値」で出るので、文字列一覧のアドレスとそのままでは一致しない。15 バイト以下は 64 ビットの即値 2 個に分かれるので ASCII への変換が要る。
- `URLRequest` の setter や `String.append` の引数が疑似コードで欠けたり入れ替わったりしている。HTTP メソッドはこれで読めなかった。BASE_URL も「URL らしい文字列がほかにない」ことからの推測だった（結果は正しい）。
- メインの処理が 4,144 バイトの 1 関数にインライン展開され、配列の伸長コードに埋もれている。
- プロパティ名と型の対応表は出力になく、文字列の並び順から割り当てた（結果は正しい）。

C がつまずいた点（本人の報告から）:

- アプリの処理がほぼ 1 メソッド（約 1,500 行）にインライン化され、ライブラリのコードと混ざっている。
- クラス統合で、トークン更新と OkHttp のヘッダー操作が同じクラス `yu` に同居している。
- アノテーション名が `us` に変わっていて、GET か POST かは定義だけでは分からず、Retrofit のパーサーを探して突き合わせた。
- それでも「難読化で分からなくなったのは名前だけで、値と処理内容はほぼ読めた」と報告している。

所要時間は本人が `date` で測った値。ハーネスが記録した実行時間は B が 150 秒、C が 157 秒で、差はほとんどない。
この規模では、時間の差よりも「読めなかった箇所があるか」（B の HTTP メソッド）と「答えの根拠が推測か」（B の BASE_URL、ヘッダー名、プロパティと型の対応）に違いが出た。

回答の全文と問いの文面は、このリポジトリには含めていない。

## 分かったこと

1. コードに書いた文字列は、iOS でも暗号化されずに残る。`strings` コマンドだけで API キー、URL、ヘッダー名、JSON のキー名、エラーメッセージ、ログの文面が出る。Ghidra は要らない。
2. 例外は 15 バイト以下の文字列。命令の即値になるので `strings` には出ないが、デコンパイルすれば 16 進の数として見える。
3. シンボルを削っても、Swift の型名・プロパティ名・enum の case 名は残る。リフレクション用メタデータが strip の対象外だから。メソッド名は残らない。
4. Android の R8 が消した「未使用クラスの名前」「インライン化されたクラスの名前」が、iOS では残った（B01、B02）。名前に関しては、既定の設定では iOS のほうが R8 より多く残る場面があった。
5. 処理の中身は、jadx のようにソースに近い形では出ない。行数は約 7 倍になり、関数名はなく、引数が落ちることもある。
6. それでも OS 側の API 名が残るので、小さな関数なら何をしているかは追える。LLM は 2 分弱で 6 問中 5 問を正答した。

## 分からなかったこと・実測していないこと

- **規模**: 対象は関数 196 個の小さなアプリ。実際のアプリ（数万〜数十万関数、SwiftUI の画面や依存ライブラリが多い）で、目的の処理を探し当てられるかは測っていない。
- **「疑似コードだけ」の条件**: 安全フィルターで止まり、結果がない。
- **試行回数**: LLM の読解は各条件 1 回。ばらつきは見ていない。ほかのモデルも試していない。
- **App Store 経由のバイナリ**: エクスポート時の追加の strip と FairPlay の暗号化は試していない。暗号化されたままでは `strings` も Ghidra も `__TEXT` を読めないはずだが、これは推測。
- **対策をした場合**: `-disable-reflection-metadata` などでメタデータを減らす、難読化ツールを使う、文字列を暗号化する、といった対策の効果は測っていない。
- **Objective-C**: ObjC のクラスはメソッド名（セレクタ）も残るはずだが、今回のアプリは Swift だけなので確かめていない。
- **Ghidra 以外**: Hopper、IDA、Binary Ninja は試していない。
- **(a) で `runAll` のデコンパイルが失敗した原因**。
