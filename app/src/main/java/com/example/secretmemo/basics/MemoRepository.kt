package com.example.secretmemo.basics

/**
 * B01: 名前の難読化。
 * クラス名・メソッド名・フィールド名が a, b, c のような短い名前に置き換わる。
 */
class MemoRepository {
    private val memoStore = mutableListOf<String>()

    fun addMemo(title: String, body: String) {
        memoStore += TitleFormatter.format(title) + "\n" + body
    }

    fun searchMemosByKeyword(keyword: String): List<String> =
        memoStore.filter { it.contains(keyword) }

    fun countMemos(): Int = memoStore.size
}
