/// B02: どこからも呼ばれないクラス。
final class UnusedAnalyticsTracker {
    func trackSecretEvent(name: String) {
        print("unused-tracker-event: \(name)")
    }
}
