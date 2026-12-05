package com.example.secretmemo.leaks

import android.util.Log

/**
 * L09: ログに渡した文字列は残る。
 * hardened ビルドでは -assumenosideeffects で Log 呼び出しごと消す。
 */
object DebugLogger {
    fun logLogin(userId: String) {
        Log.d("AuthFlow", "login succeeded: userId=$userId, refresh token stored in EncryptedPrefs")
    }
}
