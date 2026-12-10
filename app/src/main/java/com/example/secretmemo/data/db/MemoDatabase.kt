package com.example.secretmemo.data.db

import androidx.room.Dao
import androidx.room.Database
import androidx.room.Entity
import androidx.room.PrimaryKey
import androidx.room.Query
import androidx.room.RoomDatabase

/**
 * L18: Room は生成コードに SQL を文字列で埋め込む。テーブル名・カラム名がそのまま残る。
 */
@Entity(tableName = "confidential_memos")
data class MemoEntity(
    @PrimaryKey val id: Long,
    val title: String,
    val approverEmployeeId: String,
)

@Dao
interface MemoDao {
    @Query("SELECT * FROM confidential_memos WHERE approverEmployeeId = :employeeId")
    fun findByApprover(employeeId: String): List<MemoEntity>
}

@Database(entities = [MemoEntity::class], version = 1, exportSchema = false)
abstract class MemoDatabase : RoomDatabase() {
    abstract fun memoDao(): MemoDao
}
