package com.example.secretmemo

import android.content.Context
import android.webkit.WebView
import androidx.room.Room
import com.example.secretmemo.basics.MemoPriority
import com.example.secretmemo.basics.MemoRepository
import com.example.secretmemo.basics.priorityWeight
import com.example.secretmemo.data.SessionSnapshot
import com.example.secretmemo.data.UserProfile
import com.example.secretmemo.data.api.MemoApi
import com.example.secretmemo.data.db.MemoDatabase
import com.example.secretmemo.data.gson.MemoResponse
import com.example.secretmemo.data.serialization.SyncPayload
import com.example.secretmemo.leaks.ApiConfig
import com.example.secretmemo.leaks.DebugLogger
import com.example.secretmemo.leaks.ObfuscatedSecret
import com.example.secretmemo.leaks.TokenRefresher
import com.example.secretmemo.leaks.categoryLabel
import com.example.secretmemo.plugin.ExperimentalFeature
import com.example.secretmemo.sync.MemoSyncer
import com.example.secretmemo.web.MemoJsBridge
import com.google.gson.Gson
import kotlinx.serialization.json.Json
import retrofit2.Retrofit
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.ObjectInputStream
import java.io.ObjectOutputStream

/**
 * すべての検査ケースをここから呼ぶ。
 * どこからも呼ばれないコードは R8 に削除されて比較にならないため、
 * 各ケースを実際に到達可能にしておくのが目的。通信は行わない。
 */
object DemoCases {

    fun runAll(context: Context): List<String> = buildList {
        // B01 / B03
        val repository = MemoRepository()
        repository.addMemo("定例", "議事録の本文")
        add("B01 memos=${repository.countMemos()} hit=${repository.searchMemosByKeyword("議事録").size}")

        // B05
        val priority = if (repository.countMemos() > 0) MemoPriority.URGENT_PRIORITY else MemoPriority.LOW_PRIORITY
        add("B05 weight=${priorityWeight(priority)}")

        // L01
        add("L01 ${context.getString(R.string.admin_menu_unlock_hint)}")

        // L05
        add("L05 config bytes=${context.assets.open("config.json").use { it.readBytes().size }}")

        // L07 / L07b
        add("L07 ${ApiConfig.authorizationHeader()}")
        add("L07b ${ObfuscatedSecret.signingSecret()}")

        // L08
        add("L08 ${BuildConfig.ANALYTICS_ENDPOINT}")

        // L09
        DebugLogger.logLogin("emp-0001")

        // L10
        // 実際のアプリと同じく、実行時に決まる値で作る（定数だと R8 が値を toString に畳み込んで、フィールドごと消す）
        val pkg = context.packageName
        add("L10 ${UserProfile("emp-${pkg.length}", "$pkg@example.com", "token-${pkg.hashCode()}")}")

        // L11 / L13
        // 実際のアプリと同じく、実行時に決まる値を渡す（定数だと R8 が null チェックを不要と判断して消す）
        add("L11 ${runCatching { TokenRefresher().refresh(context.packageName, context.packageName) }.getOrElse { it.message }}")

        // L12
        add("L12 ${categoryLabel("SALARY_REVIEW")}")

        // L14
        val memo = Gson().fromJson("""{"memo_id":1,"is_confidential":true,"ownerDepartment":"HR"}""", MemoResponse::class.java)
        add("L14 ${memo.memoId} ${memo.isConfidential} ${memo.ownerDepartment}")

        // L15
        add("L15 ${Json.encodeToString(SyncPayload.serializer(), SyncPayload("fp-123", 0L))}")

        // L17
        val api = Retrofit.Builder().baseUrl(ApiConfig.BASE_URL).build().create(MemoApi::class.java)
        add("L17 ${api.listMemosAsAdmin("emp-0001", "admin-token").request().url()}")

        // L18
        val db = Room.inMemoryDatabaseBuilder(context, MemoDatabase::class.java).allowMainThreadQueries().build()
        add("L18 ${db.memoDao().findByApprover("emp-0001").size}")
        db.close()

        // L20
        val bytes = ByteArrayOutputStream().also { ObjectOutputStream(it).writeObject(SessionSnapshot(1L, "下書き")) }
        val restored = ObjectInputStream(ByteArrayInputStream(bytes.toByteArray())).readObject() as SessionSnapshot
        add("L20 ${restored.lastOpenedMemoId} ${restored.draftBody}")

        // L21
        WebView(context).addJavascriptInterface(MemoJsBridge(), "MemoBridge")

        // L22
        val feature = Class.forName("com.example.secretmemo.plugin.ExperimentalFeature").getDeclaredConstructor().newInstance()
        add("L22 ${(feature as ExperimentalFeature).describe()}")
    }

    // L25
    suspend fun runSync(): Int = MemoSyncer().syncConfidentialMemos()

    /**
     * R01: R8 で壊れる例。メソッド名を文字列で指定するリフレクションは、
     * R8 がメソッド名を変えるため release ビルドだけ NoSuchMethodException で落ちる。
     * 6 章（retrace）では、このクラッシュログを元の名前に戻して見せる。
     */
    fun callByReflection(): String {
        val feature = ExperimentalFeature()
        return feature.javaClass.getMethod("describe").invoke(feature) as String
    }
}
