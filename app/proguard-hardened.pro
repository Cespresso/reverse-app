# hardened ビルドだけで追加する対策。R8 の設定だけでできる範囲に限る。

# L09: Log の呼び出しを丸ごと削除する（中の文字列も一緒に消える）
-assumenosideeffects class android.util.Log {
    public static int v(...);
    public static int d(...);
    public static int i(...);
}

# L11: Kotlin が生成する引数の null チェックを削除する（引数名の文字列が消える）
-assumenosideeffects class kotlin.jvm.internal.Intrinsics {
    public static void checkNotNullParameter(java.lang.Object, java.lang.String);
    public static void checkNotNull(java.lang.Object, java.lang.String);
    public static void checkNotNullExpressionValue(java.lang.Object, java.lang.String);
    public static void checkParameterIsNotNull(java.lang.Object, java.lang.String);
}

# L29: スタックトレースに出るソースファイル名を隠す（行番号は残すので retrace は使える）
-renamesourcefileattribute SourceFile
-keepattributes SourceFile,LineNumberTable

# B04: すべてのクラスを 1 つのパッケージにまとめる
# （AGP 9.1 以降はデフォルトで同等の挙動。明示しておく）
-repackageclasses ''
