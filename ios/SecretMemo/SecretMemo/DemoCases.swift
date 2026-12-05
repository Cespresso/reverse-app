import Foundation

/// すべての題材をここから呼ぶ（Android 側の DemoCases.kt と同じ役割）。
/// どこからも呼ばれないコードは最適化で消えて比較にならないため、B02 以外は到達可能にしておく。通信はしない。
enum DemoCases {
    static func runAll() -> [String] {
        var out: [String] = []
        // 実行時に決まる値（定数だと最適化で畳み込まれるため。Android 側の context.packageName に相当）
        let pkg = Bundle.main.bundleIdentifier ?? "unknown"

        // B01
        let repository = MemoRepository()
        repository.addMemo(title: "定例", body: "議事録の本文")
        out.append("B01 memos=\(repository.countMemos()) hit=\(repository.searchMemosByKeyword("議事録").count)")

        // L07
        out.append("L07 \(ApiConfig.authorizationHeader())")

        // L09
        DebugLogger.logLogin(userId: "emp-\(pkg.count)")

        // L10
        let profile = UserProfile(employeeId: "emp-\(pkg.count)", email: "\(pkg)@example.com", sessionToken: "token-\(pkg.hashValue)")
        out.append("L10 \(profile)")

        // L13
        do {
            out.append("L13 \(try TokenRefresher().refresh(refreshToken: pkg, tenantId: pkg))")
        } catch {
            out.append("L13 \(error)")
        }

        // L12
        out.append("L12 \(categoryLabel(index: pkg.count % 3))")

        // L14
        let json = Data(#"{"memo_id":1,"is_confidential":true,"ownerDepartment":"HR"}"#.utf8)
        if let memo = try? JSONDecoder().decode(MemoResponse.self, from: json) {
            out.append("L14 \(memo.memoId) \(memo.isConfidential) \(memo.ownerDepartment)")
        }

        // L15
        if let data = try? JSONEncoder().encode(SyncPayload(deviceFingerprint: "fp-\(pkg.count)", lastSyncedAt: Int64(pkg.count))) {
            out.append("L15 \(String(decoding: data, as: UTF8.self))")
        }

        // L17
        let api = MemoApiClient(baseURL: URL(string: ApiConfig.baseURL)!)
        let request = api.listMemosAsAdmin(employeeId: "emp-\(pkg.count)", adminToken: "admin-token-\(pkg.count)")
        out.append("L17 \(request.url?.absoluteString ?? "")")

        return out
    }
}
