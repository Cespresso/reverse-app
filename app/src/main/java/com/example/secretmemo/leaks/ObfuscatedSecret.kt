package com.example.secretmemo.leaks

/**
 * L07b: 文字列を自前で XOR して持つ例（対策の一例）。
 * 逆コンパイル結果を grep しても見つからなくなるが、実行時には元の値に戻るので
 * Frida などで戻り値を見れば取り出せる。「見つけにくくする」以上の効果はない。
 */
object ObfuscatedSecret {
    private const val KEY = 0x5A
    private val encoded = byteArrayOf(
        62, 63, 55, 53, 119, 41, 51, 61, 52, 51, 52, 61, 119,
        41, 63, 57, 40, 63, 46, 119, 110, 56, 109, 63, 99, 60,
    )

    fun signingSecret(): String =
        String(ByteArray(encoded.size) { i -> (encoded[i].toInt() xor KEY).toByte() })
}
