package com.example.secretmemo.data.gson

import com.google.gson.annotations.SerializedName

/**
 * L14: Gson はリフレクションでフィールド名を JSON のキーに使う。
 * そのため proguard-rules.pro でパッケージごと keep しており、クラス名もフィールド名も残る。
 */
class MemoResponse(
    @SerializedName("memo_id") val memoId: Long,
    @SerializedName("is_confidential") val isConfidential: Boolean,
    val ownerDepartment: String,
)
