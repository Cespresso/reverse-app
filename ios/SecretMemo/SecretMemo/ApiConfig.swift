/// L07: コードに直接書いた API キーと BASE_URL。
enum ApiConfig {
    static let baseURL = "https://api.internal.example.com/"
    static let apiKey = "demo-api-key-7c3f9a2e1b"

    static func authorizationHeader() -> String { "Bearer \(apiKey)" }
}
