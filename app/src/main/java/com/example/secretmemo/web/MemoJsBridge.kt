package com.example.secretmemo.web

import android.webkit.JavascriptInterface

/**
 * L21: WebView から呼べるメソッドは名前で呼ばれるので、名前が保持される。
 */
class MemoJsBridge {
    @JavascriptInterface
    fun exportAllMemosAsCsv(): String = "id,title"
}
