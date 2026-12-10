import os

/// L09: ログのメッセージ。
enum DebugLogger {
    private static let logger = Logger(subsystem: "com.example.secretmemo", category: "AuthFlow")

    static func logLogin(userId: String) {
        logger.debug("login succeeded: userId=\(userId, privacy: .public), refresh token stored in EncryptedPrefs")
    }
}
