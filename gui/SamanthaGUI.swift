// SamanthaGUI: a real window instead of a terminal. Drives chat_pipe.py, her real answer chain, over stdin/stdout.
// One file, no Xcode project, matching menubar/PaintBar.swift's pattern.
// Build: ./build.sh   Self-check: ./build/Samantha.app/Contents/MacOS/SamanthaGUI --check
import SwiftUI
import Carbon.HIToolbox
import CoreImage.CIFilterBuiltins
import Foundation

/// One line she sent back, parsed. Pure, so --check can exercise it with no process, no model.
enum PipeMessage: Equatable {
    case working(String)
    case confirm(name: String, args: [String], note: String)
    case mode(voice: Bool, face: Bool)
    case pair(Pair)
    case answer(String)
}

/// The iPhone's door: open or not, where, the link its QR code holds, and why it would not open.
struct Pair: Equatable {
    var on = false, host = "", link = "", why = ""
}

/// What gui/launcher.sh's setup lines make the status say: the line itself, then "Ready" when it says it is done. nil for any other line.
func setupStatus(_ text: String) -> String? {
    text.hasPrefix("Setting up") ? (text.hasSuffix(" done") ? "Ready" : text) : nil
}

/// Does she start again by herself after her process ended? Not when it ended within ten seconds (it would only do it again), and
/// never when setup gave up (gui/launcher.sh's exit 75): that took longer than ten seconds, so she set up, failed and began again for ever.
func startsAgain(stopped: Bool, exit: Int32, after seconds: TimeInterval) -> Bool { stopped || (exit != 75 && seconds > 10) }

/// What stands beside the moving tape: setup's own progress, else a word once an answer has taken a while. nil: the tape alone.
func waitNote(status: String, waited: TimeInterval) -> String? {
    if status.hasPrefix("Setting up") { return status + (status.hasSuffix(".") ? "" : ".") + " Your question is next." }
    return waited > 15 ? "Still working. A first question can take a few minutes while a model downloads." : nil
}

/// One line of chat_pipe.py's protocol into a PipeMessage, or nil if it is not JSON shaped the way she sends it.
func parseLine(_ line: String) -> PipeMessage? {
    guard let data = line.data(using: .utf8),
          let obj = try? JSONSerialization.jsonObject(with: data) as? [String: Any] else { return nil }
    if let working = obj["working"] as? String { return .working(working) }
    if let answer = obj["answer"] as? String { return .answer(answer) }
    if let confirm = obj["confirm"] as? [String: Any], let name = confirm["name"] as? String {
        return .confirm(name: name, args: (confirm["args"] as? [Any])?.map { "\($0)" } ?? [], note: confirm["note"] as? String ?? "")
    }
    if let p = obj["pair"] as? [String: Any] {
        return .pair(Pair(on: p["on"] as? Bool ?? false, host: p["host"] as? String ?? "", link: p["link"] as? String ?? "", why: p["why"] as? String ?? ""))
    }
    if let mode = obj["mode"] as? [String: Any] {
        return .mode(voice: mode["voice"] as? Bool ?? false, face: mode["face"] as? Bool ?? false)
    }
    return nil
}

/// One line to send her: {"ask": text} or {"yes": bool}, exactly what chat_pipe.py expects. `chat` is what is on screen: your last
/// three questions in it go along with the start of her replies, so "when was she born?" and "shorter" still work after Stop or in a
/// chat you opened, and not after New Chat.
func askLine(_ text: String, after chat: [String]? = nil) -> String {
    var line: [String: Any] = ["ask": text]
    if let chat {
        let asked = chat.indices.filter { chat[$0].hasPrefix("You: ") }.suffix(3)
        line["before"] = asked.map { String(chat[$0].dropFirst(5)) }
        line["said"] = asked.map { i in i + 1 < chat.count && chat[i + 1].hasPrefix("Samantha: ") ? String(chat[i + 1].dropFirst(10).prefix(1500)) : "" }
    }
    let data = try! JSONSerialization.data(withJSONObject: line, options: .sortedKeys)
    return String(data: data, encoding: .utf8)! + "\n"
}

/// "on", "off" or "new" for the iPhone's door; `at` opens it only if this Mac still has that address.
func pairLine(_ want: String, at: String? = nil) -> String {
    let data = try! JSONSerialization.data(withJSONObject: ["pair": want].merging(at.map { ["at": $0] } ?? [:]) { a, _ in a }, options: .sortedKeys)
    return String(data: data, encoding: .utf8)! + "\n"
}

/// `text` as a QR code, black on white, sharp at `side` points on a Retina screen.
func qrCode(_ text: String, side: CGFloat) -> NSImage? {
    let filter = CIFilter.qrCodeGenerator()
    filter.message = Data(text.utf8)
    filter.correctionLevel = "M"
    guard let code = filter.outputImage else { return nil }
    let scale = (side * 2 / code.extent.width).rounded(.up)
    let big = code.transformed(by: CGAffineTransform(scaleX: scale, y: scale))
    guard let cg = CIContext().createCGImage(big, from: big.extent) else { return nil }
    return NSImage(cgImage: cg, size: NSSize(width: side, height: side))
}

/// The sentence a Customize sheet sends: the same words she routes when you type them.
func customizeLine(_ kind: Customize, _ text: String) -> String {
    let text = text.trimmingCharacters(in: .whitespacesAndNewlines)
    return kind == .voice ? "change your voice to \(text)" : "change your look: \(text)"
}

/// Which Customize sheet is open.
enum Customize: String, Identifiable {
    case voice, look
    var id: String { rawValue }
}

func yesLine(_ yes: Bool) -> String {
    let data = try! JSONSerialization.data(withJSONObject: ["yes": yes])
    return String(data: data, encoding: .utf8)! + "\n"
}

/// Where the chat is kept between launches, and where "New Chat" files the old one away.
let chatDir = FileManager.default.homeDirectoryForCurrentUser.appendingPathComponent(".samantha")

/// A scripted run (--demo, for pictures and QA) reads your past chats and never writes one: ten of them once filled the sidebar.
let scripted = CommandLine.arguments.contains("--demo")

/// The transcript as JSON at `file`. Failure is silent: a chat that cannot be saved is still a chat.
func saveChat(_ lines: [String], to file: URL) {
    if scripted { return }
    try? FileManager.default.createDirectory(at: file.deletingLastPathComponent(), withIntermediateDirectories: true)
    if let data = try? JSONEncoder().encode(lines) { try? data.write(to: file, options: .atomic) }
}

/// A chat as one reply: each thing you asked with the first line of her answer, the last 12 of them. Nil when nothing was asked.
/// Made here, with no model, so nothing leaves the Mac. An answer that failed is left out.
func compacted(_ lines: [String]) -> String? {
    func short(_ s: String, _ n: Int) -> String { s.count > n ? s.prefix(n).trimmingCharacters(in: .whitespaces) + "…" : s }
    var pairs: [(ask: String, answer: String)] = []
    for line in lines {
        if line.hasPrefix("You: ") { pairs.append((short(String(line.dropFirst(5)).replacingOccurrences(of: "\n", with: " "), 60), "")) }
        else if line.hasPrefix("Samantha: "), !pairs.isEmpty, pairs[pairs.count - 1].answer.isEmpty {
            pairs[pairs.count - 1].answer = short(String(line.dropFirst(10)).split(separator: "\n").first.map(String.init) ?? "", 90)
        }
    }
    let kept = pairs.filter { !$0.answer.isEmpty && !$0.answer.hasPrefix("Not loading") && !$0.answer.hasPrefix("I couldn't find") }.suffix(12)
    guard !pairs.isEmpty else { return nil }
    return "Samantha: Compacted. The full chat is in the sidebar." + (kept.isEmpty ? "" : "\n\n" + kept.map { "- **\($0.ask)** \($0.answer)" }.joined(separator: "\n"))
}

/// The lines saved at `file`, or none.
func dayKey(_ date: Date) -> String {
    let d = Calendar.current.dateComponents([.year, .month, .day], from: date)
    return "\(d.year!)-\(d.month!)-\(d.day!)"
}
/// A brief is due before noon on a day that has not had one.
func briefDue(now: Date, lastDay: String?) -> Bool {
    Calendar.current.component(.hour, from: now) < 12 && lastDay != dayKey(now)
}

func loadChat(from file: URL) -> [String] {
    guard let data = try? Data(contentsOf: file), let lines = try? JSONDecoder().decode([String].self, from: data) else { return [] }
    return lines
}

/// One past chat on disk: chats/<time>.json, the same list of lines as the open one.
struct SavedChat: Identifiable {
    let file: URL, date: Date, lines: [String]
    var id: URL { file }
    /// The first thing you said.
    var title: String { lines.first { $0.hasPrefix("You: ") }.map { String($0.dropFirst(5)) } ?? "Morning brief" }

    func matches(_ query: String) -> Bool {
        let q = query.trimmingCharacters(in: .whitespaces)
        return q.isEmpty || lines.contains { $0.localizedCaseInsensitiveContains(q) }
    }

    /// Every chat in `folder`, newest first.
    static func all(in folder: URL) -> [SavedChat] {
        let files = (try? FileManager.default.contentsOfDirectory(at: folder, includingPropertiesForKeys: [.creationDateKey])) ?? []
        return files.filter { $0.pathExtension == "json" }.compactMap { f in
            let lines = loadChat(from: f)
            let day = (try? f.resourceValues(forKeys: [.creationDateKey]))?.creationDate ?? .distantPast
            return lines.isEmpty ? nil : SavedChat(file: f, date: stampDate(f) ?? day, lines: lines)
        }.sorted { $0.date > $1.date }
    }

    /// The time in "2026-12-18T09-30-00Z.json", as newChat() writes it.
    static func stampDate(_ file: URL) -> Date? {
        let parts = file.deletingPathExtension().lastPathComponent.split(separator: "T", maxSplits: 1)
        return parts.count == 2 ? ISO8601DateFormatter().date(from: parts[0] + "T" + parts[1].replacingOccurrences(of: "-", with: ":")) : nil
    }
}

@MainActor
final class Samantha: ObservableObject {
    @Published var saved: [SavedChat] = SavedChat.all(in: chatDir.appendingPathComponent("chats"))
    /// The past chat on screen, so it is kept under its own name and day, after a relaunch too.
    @Published var openFile: URL? = UserDefaults.standard.url(forKey: "openFile") { didSet { UserDefaults.standard.set(openFile, forKey: "openFile") } }
    @Published var transcript: [String] = scripted ? [] : loadChat(from: chatDir.appendingPathComponent("chat.json"))
    @Published var busy = false
    /// What you said while she was answering: sent in order, one after each answer.
    @Published var queued: [String] = []
    /// How many at the front of that line you sent with Control-Return: they already stand in the chat (sendNow).
    @Published var said = 0
    @Published var pending: (name: String, args: [String], note: String)?
    @Published var status = "Starting…"
    @Published var voiceOn = false
    @Published var faceOn = false
    @Published var customize: Customize?
    @Published var pair = Pair()
    @Published var pairing = false  // the Pair iPhone sheet
    @Published var welcoming = false  // the welcome (gui/Welcome.swift)
    private var job: Process?
    private var stdin: FileHandle?
    private var buffer = ""
    private var startedAt = Date.distantPast
    private var halted = false  // you pressed Stop

    private let pythonPath = (Bundle.main.object(forInfoDictionaryKey: "PythonPath") as? String) ?? "/usr/bin/python3"
    private let pipePath = (Bundle.main.object(forInfoDictionaryKey: "ChatPipePath") as? String) ?? ""
    // Set only in the packaged, distributed build (gui/package.sh): a bundled script, resolved at
    // launch time relative to Resources/, that finds or creates her env in Application Support and
    // installs requirements.txt on first run. The dev build (gui/build.sh) leaves this unset and
    // execs PythonPath/ChatPipePath directly against this checkout's own .venv, as before.
    private let launcherScript = (Bundle.main.object(forInfoDictionaryKey: "LauncherScript") as? String)

    /// Launch chat_pipe.py once and keep it running for the whole session: her model stays loaded, same as the
    /// terminal's own streaming chat, never reloaded per message. A packaged build's first run has no venv yet,
    /// so the launcher shows a plain "setting up" line (a normal .working message) before she is ready.
    func start() {
        guard job == nil else { return }
        let p = Process()
        if let launcherScript, let resources = Bundle.main.resourceURL {
            p.executableURL = resources.appendingPathComponent(launcherScript)
        } else {
            p.executableURL = URL(fileURLWithPath: pythonPath)
            p.arguments = ["-u", pipePath]
        }
        let out = Pipe(), inp = Pipe()
        p.standardOutput = out
        p.standardInput = inp
        p.standardError = FileHandle.nullDevice  // download progress and the phone's request log; a pipe nobody reads fills up and stops her
        stdin = inp.fileHandleForWriting
        out.fileHandleForReading.readabilityHandler = { [weak self] handle in
            let data = handle.availableData
            if data.isEmpty { handle.readabilityHandler = nil; return }  // she is gone: left in place, this is called forever
            guard let text = String(data: data, encoding: .utf8) else { return }
            let me = self  // a constant, so the Task can capture it under Swift 5.9 too
            Task { @MainActor in me?.feed(text) }
        }
        p.terminationHandler = { [weak self] proc in
            let me = self
            Task { @MainActor in me?.stopped(proc) }
        }
        do {
            try p.run()
            job = p
            startedAt = Date()
            status = "Ready"
            // paired before: the door opens again by itself, only on the network you paired on
            if let at = UserDefaults.standard.string(forKey: "phoneAt") { tell(pairLine("on", at: at)) }
        } catch {
            stdin = nil
            status = "Could not start Python: \(error.localizedDescription)"
        }
    }

    /// One line to her. She may have stopped a moment ago: then the write fails, and stopped() says so.
    private func tell(_ line: String) { try? stdin?.write(contentsOf: Data(line.utf8)) }

    /// Her process ended: a turn it was in the middle of ends too, so the window is never left waiting, and she starts again.
    /// When startsAgain says no, the next thing you say starts her instead.
    private func stopped(_ proc: Process) {
        guard proc === job else { return }
        job = nil; stdin = nil; buffer = ""; pending = nil; pair = Pair(); voiceOn = false; faceOn = false
        let mine = halted
        halted = false
        if startsAgain(stopped: mine, exit: proc.terminationStatus, after: Date().timeIntervalSince(startedAt)) { start() }
        else if proc.terminationStatus == 75 { status = "Not set up yet. Ask again to try once more." }
        else { status = "Samantha stopped (exit \(proc.terminationStatus)). Ask again to start her." }
        if busy { apply(.answer(mine ? "Stopped." : "Something stopped me in the middle of that. Ask me again.")) }
    }

    /// Stop: her process ends in the middle of the answer and a new one starts. Not during setup, which has to finish.
    /// ponytail: a model she had loaded loads again on the next question; a cancel line in chat_pipe.py if that wait gets noticed.
    func halt() {
        guard busy, pending == nil, !status.hasPrefix("Setting up") else { return }
        halted = true
        job?.terminate()
    }

    /// Quitting ends her too, in the middle of an answer or not.
    func quit() { job?.terminationHandler = nil; job?.terminate() }

    /// New bytes off the pipe: buffered until a full line, each parsed and applied in order.
    private func feed(_ text: String) {
        buffer += text
        while let range = buffer.range(of: "\n") {
            let line = String(buffer[..<range.lowerBound])
            buffer.removeSubrange(..<range.upperBound)
            if let msg = parseLine(line) { apply(msg) }
        }
    }

    private func apply(_ msg: PipeMessage) {
        switch msg {
        case .working(let text):
            // first-run setup ("Setting up Samantha, about two minutes...") is the empty screen's progress, not a chat line
            if let setup = setupStatus(text) { status = setup; return }
            transcript.append("  [\(text)]")
            status = "Ready"
        case .confirm(let name, let args, let note): pending = (name, args, note)
        case .mode(let voice, let face):
            voiceOn = voice
            faceOn = face
        case .pair(let state):
            pair = state
            if state.on { UserDefaults.standard.set(state.host, forKey: "phoneAt") }
        case .answer(let text):
            transcript.append("Samantha: \(text)")
            busy = false
            saveChat(transcript, to: chatDir.appendingPathComponent("chat.json"))
            // an answer during setup is setup giving up: what waits stays there until you say something, or each would set up and fail again
            if !status.hasPrefix("Setting up") { next() }
        }
    }

    /// False when it was not taken, so the words stay in the field.
    @discardableResult
    func send(_ text: String) -> Bool {
        let text = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !text.isEmpty else { return false }
        guard !busy, pending == nil else { queued.append(text); return true }
        if text.lowercased() == "/clear" { newChat(); return true }
        if text.lowercased() == "/compact" { compact(); return true }
        start()  // does nothing while she is running
        guard stdin != nil else { return false }
        let line = askLine(text, after: transcript)
        transcript.append("You: \(text)")
        busy = true
        saveChat(transcript, to: chatDir.appendingPathComponent("chat.json"))  // now, so quitting mid-answer keeps the question
        tell(line)
        return true
    }

    /// The next thing you said while she was busy. One that starts no turn (/clear) lets the one after it go too.
    private func next() {
        while !busy, pending == nil, let first = queued.first {
            let was = said
            unqueue(0)
            if !send(first) { queued.insert(first, at: 0); said = was; return }
        }
    }

    /// Control-Return: this is said now. It stands in the chat at once and is answered before anything else that waits, and the answer
    /// she is on (or setup) goes on to its end: only Stop ends one. With an empty field, the first that waits is said.
    /// False when it could not be sent, so the words stay in the field.
    @discardableResult
    func sendNow(_ text: String) -> Bool {
        let text = text.trimmingCharacters(in: .whitespacesAndNewlines)
        guard busy || pending != nil else { return send(text) }
        if !text.isEmpty { queued.insert(text, at: said) }
        if said < queued.count { said += 1 }
        return true
    }

    /// Take one that waits back out of the line.
    func unqueue(_ i: Int) {
        guard queued.indices.contains(i) else { return }
        queued.remove(at: i)
        if i < said { said -= 1 }
    }

    /// Open ("on"), close ("off") or re-key ("new") the iPhone's door. Never in the middle of a turn.
    func door(_ want: String) {
        guard !busy, pending == nil, stdin != nil else { return }
        if want == "off" { UserDefaults.standard.removeObject(forKey: "phoneAt") }
        tell(pairLine(want))
    }

    /// 7.0, she comes to you: the first time she opens each morning she asks herself for the morning brief (the
    /// date, then what needs you), so it is on screen before you type. Her own line, no "You:" above it. Once a
    /// day, mornings only; the day is kept in UserDefaults so a relaunch does not repeat it.
    func morningBrief(now: Date = Date()) {
        guard briefDue(now: now, lastDay: UserDefaults.standard.string(forKey: "briefDay")), !busy, stdin != nil else { return }
        UserDefaults.standard.set(dayKey(now), forKey: "briefDay")
        busy = true
        tell(askLine("morning brief"))
    }

    /// The chat on screen goes to chats/: under its own name when it came from there, under the time now when it is new.
    private func keep() {
        guard !transcript.isEmpty else { return }
        let stamp = ISO8601DateFormatter().string(from: Date()).replacingOccurrences(of: ":", with: "-")
        saveChat(transcript, to: openFile ?? chatDir.appendingPathComponent("chats/\(stamp).json"))
        saved = SavedChat.all(in: chatDir.appendingPathComponent("chats"))
    }

    /// File > New Chat: the current chat is kept, then the window starts empty.
    func newChat() {
        guard !busy, !transcript.isEmpty else { return }
        keep()
        transcript = []; openFile = nil
        if !scripted { try? FileManager.default.removeItem(at: chatDir.appendingPathComponent("chat.json")) }
    }

    /// /compact: the whole chat is kept in the sidebar, and the window goes on with one short list of what was said.
    func compact() {
        guard !busy, let short = compacted(transcript) else { return }
        keep()
        transcript = [short]; openFile = nil
        saveChat(transcript, to: chatDir.appendingPathComponent("chat.json"))
    }

    /// A past chat back on screen, ready to go on with.
    func open(_ file: URL) {
        guard !busy, pending == nil else { return }
        keep()
        transcript = loadChat(from: file); openFile = file
        saveChat(transcript, to: chatDir.appendingPathComponent("chat.json"))
    }

    /// To the Trash, not gone: you can put it back.
    func trash(_ chat: SavedChat) {
        guard !busy, (try? FileManager.default.trashItem(at: chat.file, resultingItemURL: nil)) != nil else { return }
        if openFile == chat.file { transcript = []; openFile = nil; try? FileManager.default.removeItem(at: chatDir.appendingPathComponent("chat.json")) }
        saved.removeAll { $0.file == chat.file }
    }

    /// Your last line, asked once more.
    func again() { if let last = transcript.last(where: { $0.hasPrefix("You: ") }) { send(String(last.dropFirst(5))) } }

    /// The Voice and Face buttons: the same /voice and /face switches the terminal chat understands.
    func toggle(_ which: String) { send("/\(which)") }

    func reply(_ yes: Bool) {
        guard pending != nil else { return }
        pending = nil
        tell(yesLine(yes))
    }
}

/// The window's colors, the same tokens as the top of web/landing.css.
enum Look {
    static let muted = Color(light: 0x5C5C64, dark: 0xA1A1A8)
    static let paper = Color(light: 0xFFFFFF, dark: 0x000000)
    static let accent = Color(light: 0x000000, dark: 0xFFFFFF)
    static let link = Color(light: 0x000000, dark: 0xFFFFFF)   // links and switches
    /// Small marks only: blue, teal, yellow, coral.
    static let cells = [Color(light: 0x1D5FA8, dark: 0x56A3E8), Color(light: 0x016E6B, dark: 0x35BFB8), Color(light: 0x7D5800, dark: 0xF8D03C), Color(light: 0xB23A2A, dark: 0xF47A6A)]
    static let onAccent = Color(light: 0xFFFFFF, dark: 0x000000)
    static let card = Color(light: 0xF4F4F6, dark: 0x161618)
    static let column: CGFloat = 720   // her text never runs wider than you can read
}

/// Anything tappable that is not a system button gives a little under the pointer.
struct Press: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.opacity(configuration.isPressed ? 0.6 : 1).scaleEffect(configuration.isPressed ? 0.98 : 1)
    }
}

/// One line of the chat: a tool step small and monospaced, your words in a bubble on the right, hers plain on the page.
private struct MessageRow: View {
    let line: String
    let isLast: Bool
    let again: () -> Void
    @State private var hover = false
    @State private var copied = false

    private var isWorking: Bool { line.hasPrefix("  [") }
    private var isYou: Bool { line.hasPrefix("You: ") }
    private var words: String {
        isYou ? String(line.dropFirst(5)) : (line.hasPrefix("Samantha: ") ? String(line.dropFirst(10)) : line)
    }

    var body: some View {
        if isWorking {
            // "time_in(tokyo)", quietly, no brackets: what she is doing, not a log line
            Text(line.trimmingCharacters(in: CharacterSet(charactersIn: " []")))
                .font(.system(size: 12, design: .monospaced)).foregroundStyle(Look.muted).lineLimit(1).truncationMode(.middle)
                .frame(maxWidth: .infinity, alignment: .leading)
        } else if isYou {
            HStack {
                Spacer(minLength: 80)
                Text(words).font(Typeface.sized(14)).lineSpacing(2).textSelection(.enabled).padding(.horizontal, 14).padding(.vertical, 9)
                    .foregroundStyle(Look.onAccent).background(Look.accent, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
            }
            .padding(.top, 14)
        } else {
            // Her replies: prose with headings and lists, every fenced block as real code with its own Copy button,
            // and "(Answered by X on this Mac.)" as a small line under the reply instead of a sentence inside it.
            let (text, model) = splitModelLabel(words)
            VStack(alignment: .leading, spacing: 10) {
                ForEach(Array(replySegments(text).enumerated()), id: \.offset) { _, seg in
                    if let lang = seg.lang { CodeBlock(code: seg.text, lang: lang) } else { Prose(text: seg.text, size: 14, line: 4) }
                }
                if isLast || model != nil { tools(text, model) }
            }
            // an older reply keeps its buttons in the gap below it, so nothing holds an empty row open
            .overlay(alignment: .bottomLeading) { if !isLast && model == nil { tools(text, nil).opacity(hover ? 1 : 0).offset(y: 24) } }
            .contentShape(Rectangle()).onHover { hover = $0 }
        }
    }

    private func tools(_ text: String, _ model: String?) -> some View {
        HStack(spacing: 2) {
            tool(copied ? "checkmark" : "doc.on.doc", "Copy") {
                NSPasteboard.general.clearContents(); NSPasteboard.general.setString(text, forType: .string); copied = true
                DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { copied = false }
            }
            if isLast { tool("arrow.clockwise", "Ask again", again) }
            if let model { Text("Answered by \(model) on this Mac").font(Typeface.sized(12)).foregroundStyle(Look.muted).padding(.leading, 6) }
        }
        .padding(.leading, -7)
    }

    private func tool(_ symbol: String, _ label: String, _ action: @escaping () -> Void) -> some View {
        Button(action: action) { Image(systemName: symbol).font(.system(size: 12, weight: .medium)).foregroundStyle(Look.muted).frame(width: 28, height: 24).contentShape(Rectangle()) }
            .buttonStyle(Press()).help(label).accessibilityLabel(label)
    }
}

/// Something you said while she was answering, waiting its turn: your bubble, faded, with a way to take it back.
private struct QueuedRow: View {
    let line: String
    let first: Bool
    let remove: () -> Void

    var body: some View {
        VStack(alignment: .trailing, spacing: 4) {
            HStack(spacing: 6) {
                Spacer(minLength: 80)
                Button(action: remove) { Image(systemName: "xmark").font(.system(size: 11, weight: .medium)).foregroundStyle(Look.muted).frame(width: 24, height: 24).contentShape(Rectangle()) }
                    .buttonStyle(Press()).help("Don't send this").accessibilityLabel("Don't send this")
                Text(line).font(Typeface.sized(14)).lineSpacing(2).padding(.horizontal, 14).padding(.vertical, 9)
                    .foregroundStyle(.primary).background(Look.card, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
            }
            if first { Text("Next, when she is done. \u{2303}\u{21A9} puts it in the chat now.").font(Typeface.sized(12)).foregroundStyle(Look.muted) }
        }
        .padding(.top, 6)
    }
}

/// (reply, model) from a reply that ends in "(Answered by X on this Mac.)" or "(... on this Mac, not by me.)".
func splitModelLabel(_ s: String) -> (String, String?) {
    guard let m = s.range(of: #"\s*\(Answered by (.+?) on this Mac(?:, not by me)?\.\)\s*$"#, options: .regularExpression) else { return (s, nil) }
    let tag = String(s[m]).trimmingCharacters(in: .whitespacesAndNewlines)
    let model = tag.replacingOccurrences(of: #"^\(Answered by |\s+on this Mac.*$"#, with: "", options: .regularExpression)
    return (String(s[..<m.lowerBound]), model)
}

/// One code block: monospaced, selectable, scrolls sideways instead of wrapping, with a Copy button that says Copied.
private struct CodeBlock: View {
    let code: String
    let lang: String
    @State private var copied = false

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text(lang.isEmpty ? "code" : lang).font(Typeface.sized(12)).foregroundStyle(Look.muted)
                Spacer()
                Button {
                    NSPasteboard.general.clearContents()
                    NSPasteboard.general.setString(code, forType: .string)
                    copied = true
                    DispatchQueue.main.asyncAfter(deadline: .now() + 1.5) { copied = false }
                } label: {
                    Label(copied ? "Copied" : "Copy", systemImage: copied ? "checkmark" : "doc.on.doc").font(Typeface.sized(12)).foregroundStyle(Look.muted)
                }
                .buttonStyle(Press()).help("Copy this code")
            }
            .padding(.horizontal, 14).padding(.vertical, 9)
            Divider()
            ScrollView(.horizontal, showsIndicators: false) {
                Text(highlight(code, lang: lang)).font(.system(size: 13, design: .monospaced)).lineSpacing(3).textSelection(.enabled)
                    .fixedSize(horizontal: true, vertical: false).padding(14)
            }
        }
        .background(Look.card, in: RoundedRectangle(cornerRadius: 12, style: .continuous))
    }
}

/// Her tape while she is thinking: coloured cells step under a still frame, one at a time. With Reduce Motion the cell only changes colour.
private struct TypingIndicator: View {
    private static let tape: [Color] = [0xFF9A3D, 0x56A3E8, 0x35BFB8, 0xF8D03C, 0xF47A6A].map { Color(light: $0, dark: $0) }
    @Environment(\.accessibilityReduceMotion) private var still
    let status: String
    @State private var began = Date()

    var body: some View {
        HStack(spacing: 12) {
            tape
            TimelineView(.periodic(from: began, by: 1)) { t in
                if let note = waitNote(status: status, waited: t.date.timeIntervalSince(began)) {
                    Text(note).font(Typeface.sized(13)).foregroundStyle(Look.muted).fixedSize(horizontal: false, vertical: true)
                }
            }
        }
    }

    private var tape: some View {
        TimelineView(.animation(minimumInterval: still ? 0.6 : 1 / 30)) { t in
            let beat: Double = t.date.timeIntervalSinceReferenceDate / 0.6
            ZStack {  // shapes, as in OldScreen.swift
                ForEach(-3...4, id: \.self) { i in cell(i, beat) }
                Square(x: 0, side: 17, corner: 5.5).stroke(Color.primary, lineWidth: 2)
            }
            .frame(width: 92, height: 22)
        }
        .accessibilityLabel("Samantha is working")
    }

    // Outside `body`, with the types spelled out: in one expression the compiler gives up type-checking it.
    private func cell(_ i: Int, _ beat: Double) -> some View {
        let whole: Double = floor(beat), part: Double = beat - whole
        let slide: CGFloat = still ? 0 : CGFloat(part * part * (3 - 2 * part))   // eases into each cell, the way the machine reads
        let x: CGFloat = (CGFloat(i) - slide) * 16, count: Int = Self.tape.count
        let off: CGFloat = min(1, abs(x) / 46)
        let hue: Color = Self.tape[((Int(whole) + i) % count + count) % count]
        return Square(x: x, side: 10, corner: 3).fill(hue.opacity(Double(1 - off * off)))
    }

    /// One square, this far from the middle. Drawn in place, so it slides between pixels where a moved view would jump.
    private struct Square: Shape {
        let x: CGFloat, side: CGFloat, corner: CGFloat
        func path(in box: CGRect) -> Path { Path(roundedRect: CGRect(x: box.midX + x - side / 2, y: box.midY - side / 2, width: side, height: side), cornerRadius: corner) }
    }
}

/// Before anything is written, sent or deleted: what she is about to do, and your yes or no.
private struct ConfirmCard: View {
    let pending: (name: String, args: [String], note: String)
    let reply: (Bool) -> Void

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            VStack(alignment: .leading, spacing: 4) {
                Text("May I do this?").font(Typeface.sized(13)).foregroundStyle(Look.muted)
                Text(pending.name.replacingOccurrences(of: "_", with: " ").capitalized(with: nil)).font(Typeface.sized(16, weight: .semibold))
                ForEach(Array(pending.args.enumerated()), id: \.offset) { _, arg in
                    Text(arg).font(.system(size: 13, design: .monospaced)).foregroundStyle(Look.muted).lineLimit(6).textSelection(.enabled)
                }
                if !pending.note.isEmpty { Text(pending.note).font(Typeface.sized(12)).foregroundStyle(Look.muted) }
            }
            HStack(spacing: 8) {
                Spacer()
                choice("No", back: Color.primary.opacity(0.09), front: .primary) { reply(false) }.keyboardShortcut(.cancelAction)
                choice("Yes, do it", back: Look.accent, front: Look.onAccent) { reply(true) }.keyboardShortcut(.defaultAction)
            }
        }
        .padding(16).frame(maxWidth: Look.column)
        .background(.regularMaterial, in: RoundedRectangle(cornerRadius: 18, style: .continuous))
        .overlay(RoundedRectangle(cornerRadius: 18, style: .continuous).strokeBorder(Color.primary.opacity(0.12)))
        .padding(.horizontal, 20).padding(.bottom, 4)
        .transition(.move(edge: .bottom).combined(with: .opacity))
    }

    private func choice(_ label: String, back: Color, front: Color, _ action: @escaping () -> Void) -> some View {
        Button(action: action) { Text(label).font(Typeface.sized(13, weight: .semibold)).foregroundStyle(front).padding(.horizontal, 18).frame(height: 32).background(back, in: Capsule()) }
            .buttonStyle(Press())
    }
}

/// Past chats by day, with a search that looks inside them.
private struct ChatList: View {
    @ObservedObject var samantha: Samantha
    @State private var query = ""

    private var sections: [(title: String, chats: [SavedChat])] {
        samantha.saved.filter { $0.matches(query) }.reduce(into: []) { out, chat in
            let title = daySection(chat.date)
            if out.last?.title == title { out[out.count - 1].chats.append(chat) } else { out.append((title, [chat])) }
        }
    }

    var body: some View {
        List(selection: Binding(get: { samantha.openFile }, set: { if let f = $0, f != samantha.openFile { samantha.open(f) } })) {
            ForEach(sections, id: \.title) { section in
                Section(section.title) {
                    ForEach(section.chats) { chat in
                        Text(chat.title).font(Typeface.sized(13)).lineLimit(1).padding(.vertical, 2).tag(chat.file)
                            .contextMenu { Button("Move to Trash") { samantha.trash(chat) } }
                    }
                }
            }
        }
        .overlay {
            if sections.isEmpty { Text(query.isEmpty ? "Your chats will be here." : "Nothing about \(query).").font(Typeface.sized(12)).foregroundStyle(Look.muted).multilineTextAlignment(.center).padding() }
        }
        .searchable(text: $query, placement: .sidebar, prompt: "Search chats")
        .safeAreaInset(edge: .bottom) {
            Button { samantha.pairing = true } label: {
                Label(samantha.pair.on ? "iPhone can connect" : "Pair iPhone", systemImage: "iphone").font(Typeface.sized(13)).foregroundStyle(Look.muted)
                    .frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal, 18).frame(height: 44).contentShape(Rectangle())
            }
            .buttonStyle(Press())
        }
        .disabled(samantha.busy)
    }
}

struct ChatView: View {
    @ObservedObject var samantha: Samantha
    @ObservedObject var updater: Updater
    @State private var text = ""
    @FocusState private var fieldFocused: Bool  // a disabled field drops focus; it comes back when she is done (QA 2026-10-11)
    private var inputDisabled: Bool { samantha.busy || samantha.pending != nil }
    private let starters = [
        Starter(symbol: "doc.text.magnifyingglass", title: "Find a file", ask: "find "),
        Starter(symbol: "bell", title: "Set a reminder", ask: "remind me to "),
        Starter(symbol: "chevron.left.forwardslash.chevron.right", title: "Write some code", ask: "write a python function that "),
        Starter(symbol: "sun.max", title: "What's on today", ask: "morning brief"),
    ]

    var body: some View {
        NavigationSplitView {
            ChatList(samantha: samantha).navigationSplitViewColumnWidth(min: 200, ideal: 230, max: 320)
        } detail: { chat }
        .frame(minWidth: 680, minHeight: 480)
        .font(Typeface.font(.body))
        .tint(Look.link)
        .sheet(item: $samantha.customize) { kind in CustomizeSheet(kind: kind, samantha: samantha) }
        .sheet(isPresented: $samantha.pairing) { PairSheet(samantha: samantha) }
        .sheet(isPresented: $samantha.welcoming, onDismiss: { UserDefaults.standard.set(true, forKey: "welcomed"); samantha.morningBrief() }) { WelcomeSheet() }
        .animation(calm(.spring(duration: 0.35)), value: samantha.pending == nil)
        .onAppear {
            samantha.start(); Hotkey.register()
            if CommandLine.arguments.contains("--update") {  // for QA: the menu item and the button, pressed
                Task { await updater.check(asked: true); if case .found(let v) = updater.state { await updater.install(v) }; print(updater.state); fflush(stdout) }
            } else if !scripted { Task { await updater.check(asked: false) } }
            NotificationCenter.default.addObserver(forName: NSApplication.willTerminateNotification, object: nil, queue: .main) { _ in MainActor.assumeIsolated { samantha.quit() } }
            let welcomed: Bool? = UserDefaults.standard.object(forKey: "welcomed") == nil ? nil : UserDefaults.standard.bool(forKey: "welcomed")
            // the brief waits for the welcome to close: it can make macOS ask for things she has not explained yet
            if !scripted, welcomeDue(welcomed: welcomed, hasChats: !samantha.transcript.isEmpty || !samantha.saved.isEmpty) { samantha.welcoming = true } else { samantha.morningBrief() }
            if CommandLine.arguments.contains("--pair") { samantha.pairing = true }  // for screenshots
            // --demo "a|b|c": asks each in turn once she is free, for screenshots and QA without typing. "/stop" presses Stop
            // while she is busy, "+words" is said while she is busy, "!words" is said with Send Now, "/now" presses Control-Return, and the whole chat is printed at the end, so tests/test_mac_app.py can read what a person would see
            if let i = CommandLine.arguments.firstIndex(of: "--demo"), i + 1 < CommandLine.arguments.count {
                let queue = DemoQueue(CommandLine.arguments[i + 1].split(separator: "|").map(String.init))
                Timer.scheduledTimer(withTimeInterval: CommandLine.arguments.contains("--film") ? 3.2 : 1.5, repeats: true) { t in
                    Task { @MainActor in
                        if queue.items.first == "/stop" { queue.items.removeFirst(); samantha.halt(); return }
                        if let q = queue.items.first, q.hasPrefix("+") { queue.items.removeFirst(); samantha.send(String(q.dropFirst())); return }   // typed while she is busy
                        if let q = queue.items.first, q.hasPrefix("!") { queue.items.removeFirst(); samantha.sendNow(String(q.dropFirst())); return }
                        if queue.items.first == "/now" { queue.items.removeFirst(); controlReturn(); return }
                        guard !samantha.busy, samantha.pending == nil else { return }
                        if queue.items.isEmpty { t.invalidate(); print(samantha.transcript); fflush(stdout); return }
                        samantha.send(queue.items.removeFirst())
                    }
                }
            }
        }
    }

    private var chat: some View {
        VStack(spacing: 0) {
            if samantha.transcript.isEmpty && !samantha.busy { emptyState } else { transcriptView }
            if let pending = samantha.pending { ConfirmCard(pending: pending, reply: samantha.reply) }
            UpdateBar(updater: updater, busy: samantha.busy || samantha.pending != nil || samantha.status.hasPrefix("Setting up"))
            inputBar
            // Only while something is worth saying: setup, or a stopped process. "Ready" says nothing, so it shows nothing.
            if samantha.status != "Ready" && !samantha.status.hasPrefix("Setting up") { Text(samantha.status).font(Typeface.sized(12)).foregroundStyle(Look.muted).padding(.bottom, 10) }
        }
        .navigationTitle("Samantha")
        .toolbar {
            ToolbarItemGroup {
                Toggle(isOn: Binding(get: { samantha.voiceOn }, set: { _ in samantha.toggle("voice") })) {
                    Label("Voice", systemImage: "waveform")
                }.help("Say her replies out loud").disabled(inputDisabled)
                Toggle(isOn: Binding(get: { samantha.faceOn }, set: { _ in samantha.toggle("face") })) {
                    Label("Face", systemImage: "person.crop.square")
                }.help("Show her face").disabled(inputDisabled)
                Button { samantha.newChat() } label: { Label("New Chat", systemImage: "square.and.pencil") }
                    .help("New chat").disabled(inputDisabled || samantha.transcript.isEmpty)
            }
        }
        .toolbarBackground(Look.paper, for: .windowToolbar).toolbarBackground(.visible, for: .windowToolbar)  // one sheet from the title down, no gray strip
        .background(Look.paper.ignoresSafeArea())
    }

    /// A fresh chat: her icon, a greeting for the time of day, and four things to start with.
    private var emptyState: some View {
        let hour = Calendar.current.component(.hour, from: Date())
        return VStack(spacing: 0) {
            Spacer()
            Image(nsImage: NSApp.applicationIconImage).resizable().interpolation(.high).frame(width: 96, height: 96).accessibilityHidden(true)
                .frame(maxWidth: 440, minHeight: 160).background(OldScreen()).clipShape(RoundedRectangle(cornerRadius: 20, style: .continuous))
            Text(hour < 12 ? "Good morning" : hour < 17 ? "Good afternoon" : "Good evening").font(Typeface.sized(28, weight: .semibold, relativeTo: .largeTitle)).accessibilityAddTraits(.isHeader).padding(.top, 20)
            if samantha.status.hasPrefix("Setting up") {
                ProgressView().controlSize(.small).padding(.top, 14)
                Text(samantha.status).font(Typeface.sized(14)).foregroundStyle(Look.muted).padding(.top, 8)
            } else {
                Text("Ask me anything, or tell me to do something on this Mac. From any app, press \u{2303}\u{2325}Space.").font(Typeface.sized(14)).foregroundStyle(Look.muted).padding(.top, 6)
                LazyVGrid(columns: [GridItem(.flexible(), spacing: 10), GridItem(.flexible())], spacing: 10) {
                    ForEach(Array(starters.enumerated()), id: \.element.id) { n, s in
                        // a line that ends in a space is yours to finish; a whole one is sent
                        Button { if s.ask.hasSuffix(" ") { text = s.ask; fieldFocused = true } else { samantha.send(s.ask) } } label: {
                            HStack(spacing: 10) {
                                Image(systemName: s.symbol).font(.system(size: 14, weight: .medium)).foregroundStyle(Look.cells[n % Look.cells.count]).frame(width: 22)
                                Text(s.title).font(Typeface.sized(13, weight: .medium))
                                Spacer(minLength: 0)
                            }
                            .padding(.horizontal, 14).frame(height: 46).background(Look.card, in: RoundedRectangle(cornerRadius: 12, style: .continuous)).contentShape(Rectangle())
                        }
                        .buttonStyle(Press())
                    }
                }
                .frame(maxWidth: 440).padding(.top, 28)
            }
            Spacer(); Spacer()
        }
        .padding(.horizontal, 20).frame(maxWidth: .infinity, maxHeight: .infinity)
    }

    private var transcriptView: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 12) {
                    ForEach(Array(samantha.transcript.enumerated()), id: \.offset) { i, line in
                        MessageRow(line: line, isLast: i == samantha.transcript.count - 1 && !samantha.busy, again: samantha.again).id(i)
                            .transition(.opacity.combined(with: .move(edge: .bottom)))
                    }
                    if samantha.busy && samantha.pending == nil { TypingIndicator(status: samantha.status).transition(.opacity) }
                    ForEach(Array(samantha.queued.enumerated()), id: \.offset) { i, line in
                        if i < samantha.said { MessageRow(line: "You: \(line)", isLast: false, again: samantha.again) }
                        else { QueuedRow(line: line, first: i == samantha.said) { samantha.unqueue(i) } }
                    }
                    Color.clear.frame(height: 8).id("end")  // what a scroll aims for, so the last line never sits under the input
                }
                .padding(.horizontal, 20).padding(.top, 16)
                .frame(maxWidth: Look.column + 40).frame(maxWidth: .infinity)
                .animation(calm(.easeOut(duration: 0.2)), value: samantha.transcript.count)
            }
            .onAppear { scrollToEnd(proxy) }
            .onChange(of: samantha.transcript.count) { _ in scrollToEnd(proxy) }  // one-argument form: runs on macOS 13
            .onChange(of: samantha.busy) { _ in scrollToEnd(proxy) }
            .onChange(of: samantha.queued.count) { _ in scrollToEnd(proxy) }
        }
    }

    private func scrollToEnd(_ proxy: ScrollViewProxy) {
        withAnimation(calm(.easeOut(duration: 0.25))) {
            proxy.scrollTo("end", anchor: .bottom)
        }
    }

    /// Return and the Send button both go through this, so the field clears exactly the same way either time.
    private func submit() {
        if samantha.send(text) { text = "" }
    }

    private func round(_ symbol: String, _ label: String, on: Bool, _ action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: symbol).font(.system(size: 13, weight: .bold)).foregroundStyle(on ? Look.onAccent : Look.muted)
                .frame(width: 30, height: 30).background(on ? Look.accent : Color.primary.opacity(0.09), in: Circle())
        }
        .buttonStyle(Press()).help(label).accessibilityLabel(label)
    }

    private var inputBar: some View {
        let empty = text.trimmingCharacters(in: .whitespaces).isEmpty
        return HStack(spacing: 8) {
            TextField("Ask Samantha", text: $text)
                .textFieldStyle(.plain).font(Typeface.sized(14)).disabled(samantha.pending != nil)  // a Return meant for here must never answer her yes or no
                .focused($fieldFocused)
                .onSubmit(submit)
                .onAppear { fieldFocused = true }
                .onReceive(NotificationCenter.default.publisher(for: .summoned)) { _ in fieldFocused = true }
                .onChange(of: inputDisabled) { disabled in if !disabled { fieldFocused = true } }
                .background(Button("Send Now") { if samantha.sendNow(text) { text = "" } }.keyboardShortcut(.return, modifiers: .control).disabled(samantha.pending != nil).opacity(0).accessibilityHidden(true))
            if samantha.busy && samantha.pending == nil {
                round("stop.fill", "Stop", on: empty, samantha.halt).keyboardShortcut(.cancelAction).disabled(samantha.status.hasPrefix("Setting up"))
            }
            if !(samantha.busy && samantha.pending == nil && empty) {
                round("arrow.up", samantha.busy ? "Send after this answer (Control-Return puts it in the chat now)" : "Send", on: !empty, submit).disabled(empty || samantha.pending != nil)
            }
        }
        .padding(.leading, 18).padding(.trailing, 7).frame(height: 44)
        .background(Look.card, in: Capsule())
        .overlay(Capsule().strokeBorder(Color.primary.opacity(fieldFocused ? 0.35 : 0.14)))
        .frame(maxWidth: Look.column).padding(.horizontal, 20).padding(.top, 8).padding(.bottom, 16)
    }
}

/// File > Pair iPhone: the code to point the phone's camera at, and the two ways to take it back.
private struct PairSheet: View {
    @ObservedObject var samantha: Samantha
    @Environment(\.dismiss) private var dismiss
    private var waiting: Bool { samantha.busy || samantha.pending != nil }

    var body: some View {
        VStack(spacing: 0) {
            Text("Pair your iPhone").font(Typeface.sized(20, weight: .semibold))
            Group {
                if samantha.pair.on, let code = qrCode(samantha.pair.link, side: 200) {
                    Image(nsImage: code).interpolation(.none).accessibilityLabel("Pairing code")
                } else if waiting || samantha.pair.why.isEmpty {
                    ProgressView().controlSize(.small)
                } else {
                    Image(systemName: "wifi.slash").font(.system(size: 34, weight: .light)).foregroundStyle(.black.opacity(0.45))
                }
            }
            .frame(width: 224, height: 224).background(.white, in: RoundedRectangle(cornerRadius: 20, style: .continuous))
            .overlay(RoundedRectangle(cornerRadius: 20, style: .continuous).strokeBorder(Color.primary.opacity(0.1)))
            .padding(.vertical, 20)
            Text(!samantha.pair.why.isEmpty ? samantha.pair.why
                 : "Point the iPhone's camera at this code. Samantha needs to be on the iPhone, and both need the same Wi-Fi.")
                .font(Typeface.sized(14)).lineSpacing(2)
            Text("It works while this app is open, and stays on your network. She still asks on the iPhone before she changes anything.")
                .font(Typeface.sized(12)).lineSpacing(2).foregroundStyle(Look.muted).padding(.top, 8)
            HStack {
                if samantha.pair.on {
                    pill("Turn Off") { samantha.door("off"); dismiss() }
                    pill("New Code") { samantha.door("new") }.help("Any iPhone paired before has to scan again")
                } else if !samantha.pair.why.isEmpty {
                    pill("Try Again") { samantha.door("on") }
                }
                Spacer()
                pill("Done", main: true) { dismiss() }.keyboardShortcut(.defaultAction)
            }
            .disabled(waiting).padding(.top, 24)
        }
        .multilineTextAlignment(.center).fixedSize(horizontal: false, vertical: true)
        .padding(24).frame(width: 380)
        .onAppear { open() }
        .onChange(of: waiting) { _ in open() }  // opened mid-answer: the code comes when she is done
    }

    private func open() { if !samantha.pair.on { samantha.door("on") } }

    /// The same capsules as the yes-or-no card, not the system's blue.
    private func pill(_ label: String, main: Bool = false, _ action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(label).font(Typeface.sized(13, weight: .semibold)).foregroundStyle(main ? Look.onAccent : Color.primary)
                .padding(.horizontal, 16).frame(height: 32).background(main ? Look.accent : Color.primary.opacity(0.09), in: Capsule())
        }
        .buttonStyle(Press())
    }
}

/// Change voice... and Change look...: one line of words, sent as the sentence she already routes.
private struct CustomizeSheet: View {
    let kind: Customize
    @ObservedObject var samantha: Samantha
    @State private var text = ""
    @Environment(\.dismiss) private var dismiss

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            Text(kind == .voice ? "Change her voice" : "Change her look").font(Typeface.font(.headline, weight: .semibold))
            Text(kind == .voice ? "A premade ElevenLabs voice by name, like George."
                                : "Describe it, like ginger with glasses. A new portrait costs a few cents; keeping it costs about $1.40.")
                .font(Typeface.font(.caption)).foregroundStyle(.secondary)
            TextField(kind == .voice ? "Voice name" : "Describe the look", text: $text).textFieldStyle(.roundedBorder).onSubmit(go)
            HStack {
                if kind == .voice { Button("What voices?") { samantha.send("what voices do you have"); dismiss() } }
                Spacer()
                Button("Cancel") { dismiss() }.keyboardShortcut(.cancelAction)
                Button("Send", action: go).keyboardShortcut(.defaultAction).disabled(text.trimmingCharacters(in: .whitespaces).isEmpty)
            }
        }
        .padding(16).frame(width: 380)
    }

    private func go() {
        guard !text.trimmingCharacters(in: .whitespaces).isEmpty else { return }
        samantha.send(customizeLine(kind, text))
        dismiss()
    }
}

/// No process, no model: prove the pure parsing and encoding, the exact same way PaintBar's --check works.
func runSelfCheck() -> Never {
    precondition(proseSelfTest(), "headings, lists or day titles (gui/RichText.swift) failed their self-test")
    precondition(SavedChat.stampDate(URL(fileURLWithPath: "/x/2026-12-18T09-30-00Z.json")) == ISO8601DateFormatter().date(from: "2026-12-18T09:30:00Z"))
    precondition(highlightSelfTest(), "code colors (gui/Highlight.swift) failed its self-test")
    precondition(welcomeSelfTest(), "the welcome (gui/Welcome.swift) failed its self-test")
    precondition(Typeface.available, "Samantha Sans did not load: the fonts are missing from the app's Resources/Fonts")
    precondition(parseLine("{\"answer\": \"hi\"}") == .answer("hi"))
    precondition(compacted([]) == nil && compacted(["You: 5 plus 5", "Samantha: 10\nmore"])!.hasSuffix("- **5 plus 5** 10"))
    precondition(parseLine("{\"working\": \"open_app(chrome)\"}") == .working("open_app(chrome)"))
    precondition(setupStatus("Setting up Samantha, about two minutes...") == "Setting up Samantha, about two minutes...")
    precondition(waitNote(status: "Setting up Samantha: getting Python (1 of 2)", waited: 0) == "Setting up Samantha: getting Python (1 of 2). Your question is next.")
    precondition(updateSelfTest(), "version numbers (gui/Update.swift) failed their self-test")
    precondition(waitNote(status: "Ready", waited: 3) == nil && waitNote(status: "Ready", waited: 16) != nil)
    precondition(startsAgain(stopped: true, exit: 15, after: 1) && startsAgain(stopped: false, exit: 3, after: 60))
    precondition(!startsAgain(stopped: false, exit: 3, after: 1) && !startsAgain(stopped: false, exit: 75, after: 60))
    precondition(setupStatus("Setting up: done") == "Ready" && setupStatus("open_app(chrome)") == nil)
    if case .confirm(let name, let args, let note)? = parseLine("{\"confirm\": {\"name\": \"new_note\", \"args\": [\"buy milk\"]}}") {
        precondition(name == "new_note" && args == ["buy milk"] && note.isEmpty)
    } else {
        fatalError("confirm did not parse")
    }
    if case .confirm(_, _, let note)? = parseLine("{\"confirm\": {\"name\": \"keep_look\", \"args\": [], \"note\": \"about $1.40\"}}") {
        precondition(note == "about $1.40")
    } else {
        fatalError("confirm note did not parse")
    }
    precondition(parseLine("{\"mode\": {\"voice\": true, \"face\": false}}") == .mode(voice: true, face: false))
    let link = "samantha://pair?host=192.168.1.20&port=8128&token=" + String(repeating: "a1", count: 32)
    precondition(parseLine("{\"pair\": {\"on\": true, \"host\": \"192.168.1.20\", \"link\": \"\(link)\"}}") == .pair(Pair(on: true, host: "192.168.1.20", link: link)))
    precondition(pairLine("off") == "{\"pair\":\"off\"}\n" && pairLine("on", at: "10.0.0.2") == "{\"at\":\"10.0.0.2\",\"pair\":\"on\"}\n")
    let reader = CIDetector(ofType: CIDetectorTypeQRCode, context: nil)!
    let page = CIImage(cgImage: qrCode(link, side: 200)!.cgImage(forProposedRect: nil, context: nil, hints: nil)!)
        .composited(over: CIImage(color: .white).cropped(to: CGRect(x: -80, y: -80, width: 800, height: 800)))
    precondition((reader.features(in: page).first as? CIQRCodeFeature)?.messageString == link, "the pairing code does not read back")
    precondition(customizeLine(.voice, " George ") == "change your voice to George")
    precondition(customizeLine(.look, "ginger") == "change your look: ginger")
    precondition(parseLine("not json") == nil)
    precondition(askLine("hi") == "{\"ask\":\"hi\"}\n")
    precondition(askLine("b", after: ["You: a", "Samantha: You: no", "You: c"]) == "{\"ask\":\"b\",\"before\":[\"a\",\"c\"],\"said\":[\"You: no\",\"\"]}\n")
    precondition(yesLine(true) == "{\"yes\":true}\n")
    let tmp = FileManager.default.temporaryDirectory.appendingPathComponent("samantha-chat-check/chat.json")
    saveChat(["You: hi", "Samantha: hello"], to: tmp)
    precondition(loadChat(from: tmp) == ["You: hi", "Samantha: hello"])
    precondition(loadChat(from: tmp.deletingLastPathComponent().appendingPathComponent("none.json")).isEmpty)
    let nine = Calendar.current.date(bySettingHour: 9, minute: 0, second: 0, of: Date())!, three = Calendar.current.date(bySettingHour: 15, minute: 0, second: 0, of: Date())!
    precondition(briefDue(now: nine, lastDay: nil) && briefDue(now: nine, lastDay: "2020-1-1") && !briefDue(now: nine, lastDay: dayKey(nine)) && !briefDue(now: three, lastDay: nil))
    print("SamanthaGUI ok")
    exit(0)
}

/// macOS's own window vibrancy (NSVisualEffectView, macOS 10.10+): the frosted glass behind the chat on Ventura.
struct Vibrancy: NSViewRepresentable {
    func makeNSView(context: Context) -> NSVisualEffectView {
        let v = NSVisualEffectView(); v.material = .underWindowBackground; v.blendingMode = .behindWindow; v.state = .followsWindowActiveState; return v
    }
    func updateNSView(_ view: NSVisualEffectView, context: Context) {}
}

/// Control-Option-Space from any app: she comes to the front with the cursor in her field; again, and she is gone.
enum Hotkey {
    private static var ref: EventHotKeyRef?
    private static let trace = CommandLine.arguments.contains("--trace")  // scripts/mac-shots.sh: what each press saw, on stderr

    /// Once only: the window can appear again (hidden and back), and a second handler would hide her and show her in one press.
    static func register() {
        guard ref == nil else { return }
        var kind = EventTypeSpec(eventClass: OSType(kEventClassKeyboard), eventKind: UInt32(kEventHotKeyPressed))
        InstallEventHandler(GetApplicationEventTarget(), { _, _, _ in DispatchQueue.main.async { Hotkey.toggle() }; return noErr }, 1, &kind, nil, nil)
        RegisterEventHotKey(UInt32(kVK_Space), UInt32(controlKey | optionKey), EventHotKeyID(signature: 0x534D5448, id: 1), GetApplicationEventTarget(), 0, &ref)
    }

    static func toggle() {
        // isActive can trail what is on screen, so the system is asked too
        let front = NSWorkspace.shared.frontmostApplication?.processIdentifier == getpid()
        if trace { FileHandle.standardError.write("press: active \(NSApp.isActive), front \(front), hidden \(NSApp.isHidden)\n".data(using: .utf8)!) }
        if !NSApp.isHidden && (NSApp.isActive || front) { NSApp.hide(nil); return }
        NSApp.unhide(nil); NSApp.activate(ignoringOtherApps: true)
        NSApp.windows.first { $0.canBecomeMain }?.makeKeyAndOrderFront(nil)
        NotificationCenter.default.post(name: .summoned, object: nil)
    }
}
extension Notification.Name { static let summoned = Notification.Name("samantha.summoned") }

/// The real key press, so a test finds out if the shortcut stops working. With another app in front this one hands a press to nobody, so the window gets it itself.
func controlReturn() {
    guard let window = NSApp.windows.first(where: { $0.canBecomeMain }) else { return }
    for type in [NSEvent.EventType.keyDown, .keyUp] {
        if let e = NSEvent.keyEvent(with: type, location: .zero, modifierFlags: .control, timestamp: ProcessInfo.processInfo.systemUptime, windowNumber: window.windowNumber,
                                    context: nil, characters: "\r", charactersIgnoringModifiers: "\r", isARepeat: false, keyCode: UInt16(kVK_Return)) {
            if NSApp.isActive { NSApp.sendEvent(e) } else if type == .keyDown { _ = window.performKeyEquivalent(with: e) }
        }
    }
}

/// The --demo questions still to ask; a class so the timer's Task can take one off without a captured var.
final class DemoQueue { var items: [String]; init(_ items: [String]) { self.items = items } }

@main
struct SamanthaGUIApp: App {
    @StateObject private var samantha = Samantha()
    @StateObject private var updater = Updater()

    init() {
        signal(SIGPIPE, SIG_IGN)  // a line written to her after she stopped is an error to handle, not the end of the app
        Typeface.register()
        if CommandLine.arguments.contains("--check") { runSelfCheck() }
    }

    var body: some Scene {
        WindowGroup("Samantha") { ChatView(samantha: samantha, updater: updater) }
            .defaultSize(width: 1000, height: 680)
            .commands {
                CommandGroup(replacing: .newItem) { Button("New Chat") { samantha.newChat() }.keyboardShortcut("n") }
                CommandGroup(after: .appInfo) { Button("Check for Updates...") { Task { await updater.check(asked: true) } } }
                CommandGroup(after: .newItem) {
                    Button("Pair iPhone...") { samantha.pairing = true }
                    Button("Welcome...") { samantha.welcoming = true }
                }
                CommandMenu("Customize") {
                    Button("Change voice...") { samantha.customize = .voice }
                    Button("Change look...") { samantha.customize = .look }
                }
            }
    }
}
