/// L12: case 名を文字列として使う enum（Android 側の name() に相当）。
enum MemoCategory: CaseIterable {
    case MEETING_NOTES, SALARY_REVIEW, INTERNAL_AUDIT
}

func categoryLabel(index: Int) -> String {
    String(describing: MemoCategory.allCases[index])
}
