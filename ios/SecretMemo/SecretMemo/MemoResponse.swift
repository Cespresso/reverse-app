/// L14: Codable の構造体。JSON のキー名を CodingKeys で指定する（Gson の @SerializedName に相当）。
struct MemoResponse: Codable {
    let memoId: Int64
    let isConfidential: Bool
    let ownerDepartment: String

    enum CodingKeys: String, CodingKey {
        case memoId = "memo_id"
        case isConfidential = "is_confidential"
        case ownerDepartment
    }
}
