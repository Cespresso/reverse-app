package com.example.secretmemo.basics

/**
 * B03: インライン化。
 * 呼び出し元が 1 か所しかない小さな関数は、呼び出し元に埋め込まれてクラスごと消える。
 */
object TitleFormatter {
    fun format(title: String): String = "【" + title.trim() + "】"
}
