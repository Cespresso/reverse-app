package com.example.secretmemo.leaks

/**
 * L07: コードに直接書いた文字列は暗号化されない。
 * クラス名が変わっても、URL やキーはそのまま読める。
 */
object ApiConfig {
    const val BASE_URL = "https://api.internal.example.com/"
    val apiKey: String = "demo-api-key-7c3f9a2e1b"

    fun authorizationHeader(): String = "Bearer $apiKey"
}
