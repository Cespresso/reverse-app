/// B01: 役割が名前で分かるクラスとメソッド。
final class MemoRepository {
    private var memoStore: [String] = []

    func addMemo(title: String, body: String) {
        memoStore.append(title + "\n" + body)
    }

    func searchMemosByKeyword(_ keyword: String) -> [String] {
        memoStore.filter { $0.contains(keyword) }
    }

    func countMemos() -> Int { memoStore.count }
}
