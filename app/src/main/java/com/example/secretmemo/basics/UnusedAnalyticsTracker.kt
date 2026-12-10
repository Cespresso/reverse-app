package com.example.secretmemo.basics

/**
 * B02: 未使用コードの削除。
 * どこからも参照されないので、R8 をかけると APK から丸ごと消える。
 */
class UnusedAnalyticsTracker {
    fun trackSecretEvent(name: String) {
        println("unused-tracker-event: $name")
    }
}
