package com.example.secretmemo.leaks

/**
 * L11: Kotlin は public 関数の引数に null チェックを自動で入れる。
 *      そのとき引数名が文字列として埋め込まれる（refreshToken, tenantId）。
 * L13: 例外メッセージの文字列も残る。
 *
 * 実際のアプリに近づけるため、インライン化されない程度の大きさにしてある。
 */
class TokenRefresher {
    private val history = mutableListOf<String>()

    fun refresh(refreshToken: String, tenantId: String): String {
        if (refreshToken.isEmpty()) {
            throw IllegalStateException("Token refresh failed: refresh_token expired for tenant $tenantId")
        }
        val rotated = buildString {
            for ((index, c) in refreshToken.withIndex()) {
                append(if (index % 2 == 0) c.uppercaseChar() else c.lowercaseChar())
            }
            append('-').append(tenantId.hashCode().toString(16))
        }
        history += rotated
        if (history.size > 10) history.removeAt(0)
        return rotated
    }

    fun historySize(): Int = history.size
}
