import SwiftUI

@main
struct SamanthaWatchApp: App {
    var body: some Scene {
        WindowGroup {
            GlanceView(title: "Samantha", empty: "Chat with Samantha on your iPhone and read it back here.", tint: .white)
        }
    }
}
