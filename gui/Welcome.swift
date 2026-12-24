import SwiftUI

/// The cloud model's address and key, in ~/.samantha/cloud.json: the same file `samantha code` reads (app/code_cloud.py).
enum Cloud {
    static var file: URL { chatDir.appendingPathComponent("cloud.json") }
    static var isOn: Bool { FileManager.default.fileExists(atPath: file.path) }
    /// Where the file waits while the cloud is off. Nothing reads it there, and turning the cloud on again needs no typing.
    static var kept: URL { chatDir.appendingPathComponent("cloud-off.json") }
    static var isKept: Bool { FileManager.default.fileExists(atPath: kept.path) }

    /// Moves the file aside or back. Turning off always works: a file set aside earlier gives way to the one in use now.
    static func turn(on: Bool) {
        if !on { try? FileManager.default.removeItem(at: kept) }
        try? FileManager.default.moveItem(at: on ? kept : file, to: on ? file : kept)
    }

    /// The file's contents, or nil when they would not be used: it takes an https address and a key.
    static func contents(_ address: String, _ key: String) -> Data? {
        var url = address.trimmingCharacters(in: .whitespacesAndNewlines)
        while url.hasSuffix("/") { url.removeLast() }
        let key = key.trimmingCharacters(in: .whitespacesAndNewlines)
        guard url.hasPrefix("https://"), URL(string: url)?.host != nil, !key.isEmpty else { return nil }
        return try? JSONSerialization.data(withJSONObject: ["url": url, "key": key])
    }

    /// Keeps them readable by you alone. The file is made private before anything is written in it.
    static func save(_ address: String, _ key: String, to file: URL = Cloud.file) -> Bool {
        guard let data = contents(address, key) else { return false }
        let files = FileManager.default
        try? files.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
        try? files.removeItem(at: file)
        guard files.createFile(atPath: file.path, contents: nil, attributes: [.posixPermissions: 0o600]), let handle = try? FileHandle(forWritingTo: file) else { return false }
        defer { try? handle.close() }
        return (try? handle.write(contentsOf: data)) != nil
    }
}

/// The first time she opens: what she does, what she will ask for, and where her code gets written. Help > Welcome shows it again.
struct WelcomeSheet: View {
    @AppStorage("welcomed") private var welcomed = false
    @State private var cloud = Cloud.isOn
    @State private var address = ""
    @State private var key = ""
    @State private var wrong = false
    @Environment(\.dismiss) private var dismiss

    /// Not in pictures, films or checks, which start her with an argument.
    static var due: Bool { !UserDefaults.standard.bool(forKey: "welcomed") && !CommandLine.arguments.contains { $0.hasPrefix("--") } }

    var body: some View {
        VStack(alignment: .leading, spacing: 18) {
            HStack(spacing: 14) {
                Image(nsImage: NSApp.applicationIconImage).resizable().interpolation(.high).frame(width: 56, height: 56).accessibilityHidden(true)
                Text("Hi. I'm Samantha.").font(Typeface.sized(26, weight: .semibold, relativeTo: .largeTitle)).accessibilityAddTraits(.isHeader)
            }
            point("hand.tap", "I do things", "Open apps, find files, read pages, set reminders, write code.")
            point("checkmark.circle", "I ask first", "Before I write, send or delete anything, you say yes or no.")
            point("lock", "macOS will ask you too", "Accessibility lets me click and type. Screen Recording lets me read the screen. Each comes up the first time I need it, and you can say no.")
            Divider()
            Text("Where should I write code?").font(Typeface.sized(14, weight: .semibold))
            Picker("Where should I write code?", selection: $cloud) {
                Text("On this Mac").tag(false)
                Text("In the cloud").tag(true)
            }.pickerStyle(.segmented).labelsHidden()
            Text(cloud ? "A bigger model writes it. Only your question is sent, and the answer says which model wrote it. Everything else stays on this Mac."
                       : "Nothing leaves this Mac. My coding model needs Apple silicon.")
                .font(Typeface.sized(13)).foregroundStyle(Look.muted).fixedSize(horizontal: false, vertical: true)
            if cloud && !Cloud.isOn && !Cloud.isKept {
                TextField("Address, like https://...", text: $address).textFieldStyle(.roundedBorder)
                SecureField("Key", text: $key).textFieldStyle(.roundedBorder)
                if wrong { Text("That needs an https address and a key.").font(Typeface.sized(12)).foregroundStyle(Look.muted) }
            }
            HStack {
                if cloud && !Cloud.isOn && !Cloud.isKept { Button("Set up later") { finish() } }
                Spacer()
                Button("Start", action: start).keyboardShortcut(.defaultAction)
            }
        }
        .padding(24).frame(width: 460)
    }

    private func point(_ symbol: String, _ title: String, _ text: String) -> some View {
        HStack(alignment: .top, spacing: 14) {
            Image(systemName: symbol).font(.system(size: 17, weight: .medium)).frame(width: 24).accessibilityHidden(true)
            VStack(alignment: .leading, spacing: 2) {
                Text(title).font(Typeface.sized(14, weight: .semibold))
                Text(text).font(Typeface.sized(13)).foregroundStyle(Look.muted).fixedSize(horizontal: false, vertical: true)
            }
        }.accessibilityElement(children: .combine)
    }

    /// Choosing this Mac sets the cloud file aside, so nothing can be sent.
    private func start() {
        if !cloud { if Cloud.isOn { Cloud.turn(on: false) } }
        else if !Cloud.isOn {
            if Cloud.isKept { Cloud.turn(on: true) } else if !Cloud.save(address, key) { wrong = true; return }
        }
        finish()
    }

    private func finish() { welcomed = true; dismiss() }
}

/// The address and key are only kept when they would be used, and only for you.
func welcomeSelfTest() -> Bool {
    let file = FileManager.default.temporaryDirectory.appendingPathComponent("samantha-welcome-check/cloud.json")
    guard Cloud.contents("http://a.example", "k") == nil, Cloud.contents("https://a.example", " ") == nil, Cloud.contents("https://", "k") == nil,
          Cloud.save("https://a.example/ ", " k ", to: file), let data = try? Data(contentsOf: file),
          let got = try? JSONSerialization.jsonObject(with: data) as? [String: String] else { return false }
    let mode = (try? FileManager.default.attributesOfItem(atPath: file.path))?[.posixPermissions] as? Int
    return got == ["url": "https://a.example", "key": "k"] && mode == 0o600
}
