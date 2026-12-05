import SwiftUI

@main
struct SecretMemoApp: App {
    var body: some Scene {
        WindowGroup { ContentView() }
    }
}

struct ContentView: View {
    @State private var lines: [String] = []

    var body: some View {
        List {
            Button("Run all cases") { lines = DemoCases.runAll() }
            ForEach(lines, id: \.self) { Text($0).font(.caption) }
        }
    }
}
