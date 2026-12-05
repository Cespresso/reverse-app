package com.example.secretmemo.data.api

import okhttp3.ResponseBody
import retrofit2.Call
import retrofit2.http.GET
import retrofit2.http.Header
import retrofit2.http.Path

/**
 * L17: Retrofit はアノテーションを実行時に読むため、アノテーションとその文字列が残る。
 * API のパス構成がそのままわかる。
 */
interface MemoApi {
    @GET("v1/admin/users/{employeeId}/memos")
    fun listMemosAsAdmin(
        @Path("employeeId") employeeId: String,
        @Header("X-Internal-Admin-Token") adminToken: String,
    ): Call<ResponseBody>
}
