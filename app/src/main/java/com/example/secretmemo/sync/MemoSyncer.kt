package com.example.secretmemo.sync

import kotlinx.coroutines.delay

/**
 * L25: suspend 関数には @DebugMetadata（ファイル名・関数名・行番号）が付く。
 * R8 をかけると、このメタデータは削除される。
 */
class MemoSyncer {
    suspend fun syncConfidentialMemos(): Int {
        delay(1)
        val first = fetchPage(0)
        delay(1)
        return first + fetchPage(1)
    }

    private suspend fun fetchPage(page: Int): Int {
        delay(1)
        return page + 1
    }
}
