# release / hardened 共通のルール。
# 「普通のアプリ」を再現するため、ライブラリが同梱する consumer rules 以外はほぼ何も書かない。

# L14: Gson はリフレクションでフィールドを読むため、モデルを keep しないと壊れる。
# 実際のアプリでもよく見かける書き方。
-keep class com.example.secretmemo.data.gson.** { *; }
