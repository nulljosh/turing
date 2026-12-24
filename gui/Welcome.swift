// The welcome, shown the first time the Mac app opens and again from File > Welcome: what she does, what macOS will ask you to
// allow, and whether code may come from a cloud of your own. It needs no account, and "On this Mac" is already chosen.
import SwiftUI

/// The file app/code_cloud.py reads. While it is there, the hosted model is on.
let cloudFile = chatDir.appendingPathComponent("cloud.json")

/// First run: never welcomed, and no chats from before the welcome existed. `-welcomed NO` shows it again, for screenshots.
func welcomeDue(welcomed: Bool?, hasChats: Bool) -> Bool {
    welcomed.map { !$0 } ?? !hasChats
}

/// Keep the address and key the way code_cloud.setup() does, readable by you alone. False when they would not be used
/// (it wants https, or this computer) or when a cloud is already set up, which is never written over.
func keepCloud(_ address: String, _ key: String, to file: URL) -> Bool {
    var url = address.trimmingCharacters(in: .whitespacesAndNewlines)
    while url.hasSuffix("/") { url.removeLast() }
    let key = key.trimmingCharacters(in: .whitespacesAndNewlines)
    let local = url.hasPrefix("http://127.0.0.1:") || url.hasPrefix("http://localhost:")
    guard !key.isEmpty, local || (url.hasPrefix("https://") && URL(string: url)?.host != nil),
          !FileManager.default.fileExists(atPath: file.path),
          let data = try? JSONSerialization.data(withJSONObject: ["url": url, "key": key]) else { return false }
    try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
    return FileManager.default.createFile(atPath: file.path, contents: data, attributes: [.posixPermissions: 0o600])
}

struct WelcomeSheet: View {
    @Environment(\.dismiss) private var dismiss
    @State private var cloud = false
    @State private var address = ""
    @State private var key = ""
    @State private var why = ""
    private let hasCloud = FileManager.default.fileExists(atPath: cloudFile.path)

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            Text("Welcome to Samantha").font(Typeface.sized(20, weight: .semibold)).accessibilityAddTraits(.isHeader)
            Text("Ask her a question, or tell her to do something on this Mac: find a file, set a reminder, use an app, write some code. She asks before she changes, sends or deletes anything.")
                .font(Typeface.sized(14)).lineSpacing(2).padding(.top, 8)
            heading("What she may need")
            need("folder", "Your files", "To find and read what you ask for.")
            need("cursorarrow.click", "Accessibility", "To press buttons and type in other apps.")
            need("rectangle.dashed", "Screen Recording", "To read what is on the screen when you ask.")
            Text("There is nothing to turn on now. The first time she needs one, macOS asks or she tells you where to allow it.").font(Typeface.sized(12)).foregroundStyle(Look.muted).padding(.top, 8)
            heading("Where she runs")
            if hasCloud {
                Text("She runs on this Mac. A cloud is already set up, for code this Mac can't write itself.").font(Typeface.sized(13))
            } else {
                choices
            }
            HStack {
                Spacer()
                Button(action: start) {
                    Text("Start").font(Typeface.sized(13, weight: .semibold)).foregroundStyle(Look.onAccent)
                        .padding(.horizontal, 18).frame(height: 32).background(Look.accent, in: Capsule())
                }
                .buttonStyle(Press()).keyboardShortcut(.defaultAction)
            }
            .padding(.top, 20)
        }
        .fixedSize(horizontal: false, vertical: true)
        .padding(24).frame(width: 460).background(Look.paper)
    }

    @ViewBuilder private var choices: some View {
        choice("On this Mac", "Her own models answer, right here. No account.", picked: !cloud) { cloud = false; why = "" }
        choice("On this Mac, with a cloud for code", "When this Mac can't run her coding model, your coding question goes to a cloud you set up.", picked: cloud) { cloud = true }
            .padding(.top, 8)
        if cloud {
            VStack(alignment: .leading, spacing: 8) {
                TextField("Address, starting with https://", text: $address)
                SecureField("Key", text: $key)
                Text(why.isEmpty ? "Both come from the cloud you run yourself. The terminal's samantha code uses it too, and sends the files it reads there." : why)
                    .font(Typeface.sized(12)).foregroundStyle(Look.muted)
            }
            .textFieldStyle(.roundedBorder).padding(.top, 10)
        }
    }

    private func heading(_ title: String) -> some View {
        Text(title).font(Typeface.sized(14, weight: .semibold)).accessibilityAddTraits(.isHeader).padding(.top, 20).padding(.bottom, 8)
    }

    private func need(_ symbol: String, _ title: String, _ reason: String) -> some View {
        HStack(spacing: 10) {
            Image(systemName: symbol).font(.system(size: 14, weight: .medium)).frame(width: 22).accessibilityHidden(true)
            Text(title).font(Typeface.sized(13, weight: .medium))
            Text(reason).font(Typeface.sized(13)).foregroundStyle(Look.muted)
        }
        .padding(.vertical, 3).accessibilityElement(children: .combine)
    }

    private func choice(_ title: String, _ detail: String, picked: Bool, _ action: @escaping () -> Void) -> some View {
        Button(action: action) {
            HStack(spacing: 12) {
                Image(systemName: picked ? "largecircle.fill.circle" : "circle").font(.system(size: 15))
                VStack(alignment: .leading, spacing: 2) {
                    Text(title).font(Typeface.sized(13, weight: .medium))
                    Text(detail).font(Typeface.sized(12)).foregroundStyle(Look.muted).multilineTextAlignment(.leading)
                }
                Spacer(minLength: 0)
            }
            .padding(12).background(Look.card, in: RoundedRectangle(cornerRadius: 12, style: .continuous)).contentShape(Rectangle())
        }
        .buttonStyle(Press()).accessibilityAddTraits(picked ? .isSelected : [])
    }

    private func start() {
        if cloud && !hasCloud && !keepCloud(address, key, to: cloudFile) {
            why = "That needs an address starting with https:// and a key. Or choose On this Mac, and set it up later from File, Welcome."
            return
        }
        dismiss()
    }
}

/// When the welcome shows, and the cloud file written and read back, in a folder of its own.
func welcomeSelfTest() -> Bool {
    let dir = FileManager.default.temporaryDirectory.appendingPathComponent("samantha-welcome-\(UUID().uuidString)")
    defer { try? FileManager.default.removeItem(at: dir) }
    let file = dir.appendingPathComponent("cloud.json")
    guard welcomeDue(welcomed: nil, hasChats: false), !welcomeDue(welcomed: nil, hasChats: true),
          !welcomeDue(welcomed: true, hasChats: false), welcomeDue(welcomed: false, hasChats: true) else { return false }
    guard !keepCloud("http://x.example", "k", to: file), !keepCloud("https://", "k", to: file), !keepCloud("https://x.example", " ", to: file),
          !FileManager.default.fileExists(atPath: file.path) else { return false }
    guard keepCloud(" https://x.example/ ", " k1\n", to: file), !keepCloud("https://y.example", "k2", to: file),
          let data = try? Data(contentsOf: file), let got = try? JSONDecoder().decode([String: String].self, from: data) else { return false }
    let mode = (try? FileManager.default.attributesOfItem(atPath: file.path))?[.posixPermissions] as? Int
    return got == ["url": "https://x.example", "key": "k1"] && mode == 0o600
}
