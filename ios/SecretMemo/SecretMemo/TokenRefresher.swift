/// L13: 例外（エラー）メッセージ。LLM 読解の「このメソッドは何を計算しているか」の題材も兼ねる。
struct TokenRefreshError: Error {
    let message: String
}

final class TokenRefresher {
    private var history: [String] = []

    func refresh(refreshToken: String, tenantId: String) throws -> String {
        if refreshToken.isEmpty {
            throw TokenRefreshError(message: "Token refresh failed: refresh_token expired for tenant \(tenantId)")
        }
        var rotated = ""
        for (index, c) in refreshToken.enumerated() {
            rotated += index % 2 == 0 ? c.uppercased() : c.lowercased()
        }
        // Java の String.hashCode と同じ計算（Android 側の tenantId.hashCode() に合わせる）
        var hash: Int32 = 0
        for unit in tenantId.utf16 {
            hash = hash &* 31 &+ Int32(truncatingIfNeeded: unit)
        }
        rotated += "-" + String(hash, radix: 16)
        history.append(rotated)
        if history.count > 10 { history.removeFirst() }
        return rotated
    }

    func historySize() -> Int { history.count }
}
