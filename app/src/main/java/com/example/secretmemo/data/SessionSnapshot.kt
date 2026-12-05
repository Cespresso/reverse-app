package com.example.secretmemo.data

import java.io.Serializable

/**
 * L20: Serializable のクラス。読まれないフィールドは R8 に消されるので、DemoCases で読み戻している。
 */
class SessionSnapshot(
    val lastOpenedMemoId: Long,
    val draftBody: String,
) : Serializable {
    companion object {
        private const val serialVersionUID = 1L
    }
}
