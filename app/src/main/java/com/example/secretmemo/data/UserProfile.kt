package com.example.secretmemo.data

/**
 * L10: data class の toString() は「クラス名(プロパティ名=値, ...)」の文字列を組み立てる。
 * クラス名もプロパティ名も文字列として埋め込まれるので、難読化しても読める。
 */
data class UserProfile(
    val employeeId: String,
    val email: String,
    val sessionToken: String,
)
