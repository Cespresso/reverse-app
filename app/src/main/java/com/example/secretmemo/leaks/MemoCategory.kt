package com.example.secretmemo.leaks

/**
 * L12: name() や valueOf() を使う enum は、定数名が文字列として残る。
 * （B05 の MemoPriority と比べると違いがわかる）
 */
enum class MemoCategory { MEETING_NOTES, SALARY_REVIEW, INTERNAL_AUDIT }

fun categoryLabel(raw: String): String = MemoCategory.valueOf(raw).name
