package com.example.secretmemo.plugin

/**
 * L22: Class.forName に定数文字列を渡すと、R8 はそれを解析して
 * 直接のクラス参照に置き換える。クラス名の文字列は残らない。
 */
class ExperimentalFeature {
    fun describe(): String = "experimental-ai-summary"
}
