package com.example.secretmemo.basics

/**
 * B05: name() を使わない enum。
 * クラス名は変わるが、AGP のデフォルトルールが values() / valueOf() を keep するため、
 * 定数名（LOW_PRIORITY など）は文字列として残る。
 */
enum class MemoPriority { LOW_PRIORITY, NORMAL_PRIORITY, URGENT_PRIORITY }

fun priorityWeight(priority: MemoPriority): Int = when (priority) {
    MemoPriority.LOW_PRIORITY -> 1
    MemoPriority.NORMAL_PRIORITY -> 5
    MemoPriority.URGENT_PRIORITY -> 10
}
