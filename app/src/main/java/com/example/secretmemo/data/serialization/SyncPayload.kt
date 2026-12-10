package com.example.secretmemo.data.serialization

import kotlinx.serialization.Serializable

/**
 * L15: kotlinx.serialization はリフレクションを使わないので keep は不要。
 * ただし JSON のキー名は文字列として生成コードに残る。
 */
@Serializable
data class SyncPayload(
    val deviceFingerprint: String,
    val lastSyncedAt: Long,
)
