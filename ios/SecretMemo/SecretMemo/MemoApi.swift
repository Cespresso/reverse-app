import Foundation

/// L17: API のエンドポイントのパスとヘッダー名（Retrofit の代わりに URLRequest を組み立てる）。
final class MemoApiClient {
    private let baseURL: URL

    init(baseURL: URL) { self.baseURL = baseURL }

    func listMemosAsAdmin(employeeId: String, adminToken: String) -> URLRequest {
        var request = URLRequest(url: baseURL.appendingPathComponent("v1/admin/users/\(employeeId)/memos"))
        request.httpMethod = "GET"
        request.setValue(adminToken, forHTTPHeaderField: "X-Internal-Admin-Token")
        return request
    }
}
