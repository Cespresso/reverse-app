/// L15: Codable の構造体。キー名はプロパティ名から自動生成（kotlinx.serialization に相当）。
struct SyncPayload: Codable {
    let deviceFingerprint: String
    let lastSyncedAt: Int64
}
