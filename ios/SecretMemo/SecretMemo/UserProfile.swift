/// L10: プロパティを持つ struct。"\(profile)" は実行時にリフレクション情報から
/// 「UserProfile(employeeId: ..., ...)」を組み立てる。
struct UserProfile {
    let employeeId: String
    let email: String
    let sessionToken: String
}
