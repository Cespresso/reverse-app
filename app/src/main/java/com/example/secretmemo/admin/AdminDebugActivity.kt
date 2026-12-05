package com.example.secretmemo.admin

import android.app.Activity
import android.os.Bundle
import android.widget.TextView

/**
 * L03 / L04: Manifest に書いた Activity は、クラス名が自動で keep される。
 * 隠しメニューの存在と、そこへの deep link が丸見えになる。
 */
class AdminDebugActivity : Activity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(TextView(this).apply { text = "Admin debug menu" })
    }
}
