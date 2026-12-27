// "Check for Updates": the download at the mac-app release, fetched, checked and put in this app's place, then she opens again.
// Only a copy Apple's certificate says is Joshua's is ever put in place, and never without a click. gui/package.sh writes the version file it reads.
import AppKit
import SwiftUI

/// "10.35.0" is newer than "10.34.2", and "10.9" is not newer than "10.34". Anything that is not numbers and dots is never newer.
func newer(_ a: String, than b: String) -> Bool {
    func parts(_ s: String) -> [Int]? {
        let p = s.trimmingCharacters(in: .whitespacesAndNewlines).split(separator: ".", omittingEmptySubsequences: false).map { Int($0) }
        return p.isEmpty || p.contains(nil) ? nil : p.compactMap { $0 }
    }
    guard let x = parts(a), let y = parts(b) else { return false }
    for i in 0..<max(x.count, y.count) {
        let l = i < x.count ? x[i] : 0, r = i < y.count ? y[i] : 0
        if l != r { return l > r }
    }
    return false
}

func updateSelfTest() -> Bool {
    newer("10.35.0", than: "10.34.2") && newer("11.0", than: "10.99.9") && !newer("10.9.0", than: "10.34.0") && !newer("10.34.2", than: "10.34.2\n")
        && !newer("Not Found", than: "1.0") && !newer("", than: "1.0")
}

struct UpdateError: LocalizedError { let errorDescription: String? }

/// One program, its output thrown away: true when it exits 0.
private func ran(_ tool: String, _ args: [String]) -> Bool {
    let p = Process()
    p.executableURL = URL(fileURLWithPath: tool); p.arguments = args
    p.standardOutput = FileHandle.nullDevice; p.standardError = FileHandle.nullDevice
    guard (try? p.run()) != nil else { return false }
    p.waitUntilExit()
    return p.terminationStatus == 0
}

@MainActor
final class Updater: ObservableObject {
    enum State: Equatable { case idle, checking, current, found(String), installing(String), failed(String) }
    @Published var state = State.idle
    /// Where the download and its version file are. A test points it at a folder of its own (-updateFrom file:///...).
    private let base = URL(string: UserDefaults.standard.string(forKey: "updateFrom") ?? "https://github.com/nulljosh/turing/releases/download/mac-app")!
    static let here = (Bundle.main.object(forInfoDictionaryKey: "CFBundleShortVersionString") as? String) ?? "0"
    /// Only the download updates itself. A build from the code (gui/build.sh) has no launcher and is updated with git.
    static let can = Bundle.main.object(forInfoDictionaryKey: "LauncherScript") != nil

    /// Ask what the newest version is. By itself once a day, and then it speaks only when there is one; from the menu it always answers.
    func check(asked: Bool) async {
        guard Self.can else { if asked { state = .failed("This copy is built from the code, so git updates it.") }; return }
        if case .installing = state { return }
        let day = 86_400.0, last = UserDefaults.standard.double(forKey: "updateChecked")
        guard asked || Date().timeIntervalSince1970 - last > day else { return }
        if asked { state = .checking }
        do {
            var ask = URLRequest(url: base.appendingPathComponent("version.txt"), cachePolicy: .reloadIgnoringLocalCacheData, timeoutInterval: 20)
            ask.setValue("Samantha", forHTTPHeaderField: "User-Agent")
            let (data, reply) = try await URLSession.shared.data(for: ask)
            if let http = reply as? HTTPURLResponse, http.statusCode != 200 { throw UpdateError(errorDescription: "GitHub said \(http.statusCode).") }
            UserDefaults.standard.set(Date().timeIntervalSince1970, forKey: "updateChecked")
            let there = String(decoding: data.prefix(40), as: UTF8.self).trimmingCharacters(in: .whitespacesAndNewlines)
            if newer(there, than: Self.here) { state = .found(there) } else { state = asked ? .current : .idle }
        } catch {
            state = asked ? .failed("I couldn't check for updates. \(error.localizedDescription)") : .idle
        }
    }

    /// Fetch it, check it, swap it in and open it. Until the swap nothing here has changed, so a failure leaves this version as it was.
    func install(_ version: String) async {
        state = .installing(version)
        let app = Bundle.main.bundleURL, zip = base.appendingPathComponent("SamanthaGUI.zip")
        do {
            if app.path.contains("/AppTranslocation/") { throw UpdateError(errorDescription: "Move Samantha to your Applications folder first, then open her from there.") }
            guard FileManager.default.isWritableFile(atPath: app.deletingLastPathComponent().path), FileManager.default.isWritableFile(atPath: app.path) else {
                throw UpdateError(errorDescription: "This account can't change apps in \(app.deletingLastPathComponent().path).")
            }
            let (got, reply) = try await URLSession.shared.download(from: zip)
            if let http = reply as? HTTPURLResponse, http.statusCode != 200 { throw UpdateError(errorDescription: "GitHub said \(http.statusCode).") }
            try await Task.detached { try Self.place(got, over: app, version: version) }.value
            // a small shell waits for this one to end, then opens the new one
            let p = Process()
            p.executableURL = URL(fileURLWithPath: "/bin/sh")
            p.arguments = ["-c", "while kill -0 \"$1\" 2>/dev/null; do sleep 0.2; done; exec /usr/bin/open \"$2\"", "sh", String(ProcessInfo.processInfo.processIdentifier), app.path]
            try p.run()
            NSApp.terminate(nil)
        } catch {
            state = .failed("The update didn't go in. \(error.localizedDescription)")
        }
    }

    /// Unpack next to nothing of yours, prove whose it is and which version, then swap. FileManager keeps the old one until the new one is in.
    nonisolated static func place(_ zip: URL, over app: URL, version: String) throws {
        let fm = FileManager.default
        let work = try fm.url(for: .itemReplacementDirectory, in: .userDomainMask, appropriateFor: app, create: true)
        defer { try? fm.removeItem(at: work); try? fm.removeItem(at: zip) }
        guard ran("/usr/bin/ditto", ["-x", "-k", zip.path, work.path]) else { throw UpdateError(errorDescription: "The download was damaged.") }
        let new = work.appendingPathComponent("Samantha.app")
        let mine = "=anchor apple generic and identifier \"com.heyitsmejosh.samantha.gui\" and certificate leaf[subject.OU] = \"QMM486NPYC\""
        guard ran("/usr/bin/codesign", ["--verify", "--deep", "--strict", "-R", mine, new.path]) else { throw UpdateError(errorDescription: "The download isn't signed by Joshua, so it was thrown away.") }
        let info = NSDictionary(contentsOf: new.appendingPathComponent("Contents/Info.plist"))
        guard let v = info?["CFBundleShortVersionString"] as? String, newer(v, than: here) else { throw UpdateError(errorDescription: "The download isn't newer than this one. Try again in a few minutes.") }
        _ = try fm.replaceItemAt(app, withItemAt: new)
    }
}

/// One line above the message field: a new version and its button, or how the check went.
struct UpdateBar: View {
    @ObservedObject var updater: Updater
    let busy: Bool

    var body: some View {
        if let line {
            HStack(spacing: 10) {
                Text(line).font(Typeface.sized(13)).foregroundStyle(Look.muted).fixedSize(horizontal: false, vertical: true)
                Spacer(minLength: 0)
                if case .found(let v) = updater.state {
                    Button("Update") { Task { await updater.install(v) } }.disabled(busy).help(busy ? "When she is done" : "Download it and open it")
                }
                if case .installing = updater.state { ProgressView().controlSize(.small) } else if updater.state != .checking {
                    Button("Close") { updater.state = .idle }
                }
            }
            .padding(.horizontal, 16).padding(.vertical, 9)
            .background(Look.card, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
            .frame(maxWidth: Look.column).padding(.horizontal, 20).padding(.top, 8)
        }
    }

    private var line: String? {
        switch updater.state {
        case .idle: return nil
        case .checking: return "Checking for updates..."
        case .current: return "You have the newest version, \(Updater.here)."
        case .found(let v): return "Samantha \(v) is out. You have \(Updater.here)."
        case .installing(let v): return "Getting \(v). She opens again by herself."
        case .failed(let why): return why
        }
    }
}
