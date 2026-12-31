// Samantha for iPhone. Her models run on the phone; the Mac is optional and lends its bigger model and its own tools.
import SwiftUI

/// What she is running on. The Mac App Store build is the same app, so it must not call itself an iPhone.
#if os(macOS)
let device = "Mac"
#else
let device = "iPhone"
#endif
/// True on a Mac, where there is a pointer, a wide window and a list of chats that stays open.
let desk = device == "Mac"

@main
struct SamanthaApp: App {
    @State private var store = Store()

    init() { Typeface.register() }

    #if os(macOS)
    // One window: every window would show the same chat. Closing it quits, so it can always be opened again from the Dock.
    var body: some Scene {
        Window("Samantha", id: "main") {
            RootView().font(Theme.body).environment(store).frame(minWidth: 720, minHeight: 600)
                .task { await store.wakeModels(); await store.rehearse() }
        }
        .defaultSize(width: 1000, height: 700)
        .commands {
            CommandGroup(replacing: .newItem) {
                Button("New Chat") { store.newChat() }.keyboardShortcut("n").disabled(store.busy || store.current.messages.isEmpty)
            }
        }
        Settings { SettingsView().font(Theme.body).environment(store).frame(width: 460) }
    }
    #else
    var body: some Scene {
        WindowGroup {
            RootView()
                .font(Theme.body)
                .environment(store)
                .task { await store.wakeModels() }
                .onOpenURL { url in
                    store.pairOffer = Pairing.from(url: url)  // any page can open such a link, so it is a question
                }
        }
    }
    #endif
}

/// Everything the screens share: the open chat, the past ones, the pairing, the models, and the turn in flight.
@Observable
final class Store {
    var chats: [Chat] = ChatStore.load()
    var current = Chat()
    var pairing = Pairing.load()
    var pairOffer: Pairing? = nil        // a scanned code, waiting for your yes
    let model = LocalModel()
    var working: String? = nil           // "time_in(tokyo)" while she runs a tool
    var pendingConfirm: (name: String, args: [String], note: String?)? = nil
    var busy = false
    var waiting: [Waiting] = []          // sent while she was busy: each goes when the one before it is done
    var voiceOpen = false                // the full voice screen
    var voiceTurn = false                // asked by voice, so the answer is spoken
    var error: String? = nil
    #if DEBUG
    var useMock = ProcessInfo.processInfo.arguments.contains("--mock")
    #else
    var useMock = false  // the scripted stand-in never ships
    #endif

    struct Waiting: Identifiable { let id = UUID(); let text: String; let byVoice: Bool }

    private var turn: Task<Void, Never>?

    /// The small line under her name: what answers when you ask.
    var whereSheRuns: String {
        macPaired ? "With your Mac" : "On this \(device)"
    }

    private var bridge: BridgeClient { useMock ? MockClient() : RealClient(pairing: pairing) }
    var macPaired: Bool { !desk && (useMock || pairing.isSet) }   // on a Mac there is no other Mac to ask

    /// Your yes to a scanned code: kept, then tried. The first try also brings up iOS's local network question, so it
    /// gets a few goes while you answer that.
    func pair(_ offer: Pairing) {
        pairing = offer
        offer.save()
        Task {
            for left in (0..<5).reversed() {
                do { _ = try await RealClient(pairing: offer).ping(); return } catch {
                    if left == 0, pairing == offer { self.error = error.localizedDescription }
                    try? await Task.sleep(for: .seconds(2))
                }
            }
        }
    }

    // Her answer goes into the chat that is open, so the open one stays put until she is done.
    func newChat() {
        guard !busy else { return }
        if !current.messages.isEmpty { ChatStore.save(current); reloadChats() }
        current = Chat()
    }

    func open(_ chat: Chat) {
        guard !busy else { return }
        if !current.messages.isEmpty && current.id != chat.id { ChatStore.save(current) }
        current = chat
    }

    func delete(_ chat: Chat) {
        guard !busy || current.id != chat.id else { return }
        ChatStore.delete(chat)
        if current.id == chat.id { current = Chat() }
        reloadChats()
    }

    private func reloadChats() { chats = ChatStore.load() }

    /// One turn: your line goes in, her answer lands as a message.
    func send(_ text: String, byVoice: Bool = false) {
        // The iOS keyboard curls quotes ("what’s 15% of 240"); her router and the Mac expect straight ones.
        let line = text.trimmingCharacters(in: .whitespacesAndNewlines)
            .replacingOccurrences(of: "[‘’]", with: "'", options: .regularExpression)
            .replacingOccurrences(of: "[“”]", with: "\"", options: .regularExpression)
        guard !line.isEmpty else { return }
        guard !busy, pendingConfirm == nil else { waiting.append(Waiting(text: line, byVoice: byVoice)); return }
        current.messages.append(Message(role: .user, text: line))
        if current.messages.count == 1 { current.retitle() }
        busy = true; error = nil; voiceTurn = byVoice
        turn = Task { await run(line); next() }
    }

    /// The next one that waited, once she is free and no question of hers is open.
    private func next() {
        guard !busy, pendingConfirm == nil, !waiting.isEmpty else { return }
        let first = waiting.removeFirst()
        send(first.text, byVoice: first.byVoice)
    }

    /// Once downloaded, her models load again on every launch without being asked.
    func wakeModels() async { if !useMock, UserDefaults.standard.bool(forKey: "modelsHere") { await model.load() } }

    /// For pictures only, and only in a debug build: --ask "one|two" sends each, and a + in front starts a new chat first.
    func rehearse() async {
        #if DEBUG
        let args = ProcessInfo.processInfo.arguments
        guard let i = args.firstIndex(of: "--ask"), args.count > i + 1 else { return }
        for line in args[i + 1].split(separator: "|") {
            while busy { try? await Task.sleep(for: .milliseconds(200)) }   // a slow Mac: a new chat is refused while she answers
            if line.hasPrefix("+") { newChat() }
            send(String(line.drop { $0 == "+" }))
            try? await Task.sleep(for: .seconds(1))
        }
        #endif
    }

    /// The stop button: whatever she has written stays, and what waits goes next.
    func stop() { turn?.cancel(); pendingConfirm = nil }

    /// Exact tools first (instant, offline), then her models on the phone, then the Mac when it is paired.
    @MainActor
    private func run(_ line: String) async {
        defer {
            busy = false; working = nil; ChatStore.save(current); reloadChats()
            if voiceTurn, !Task.isCancelled, let last = current.messages.last, last.role == .assistant { Voice.shared.say(last.text, id: last.id) }
            voiceTurn = false
        }
        let twins = Twins.shared
        switch twins.route(line) {
        case .tool(let tool, let arg) where twins.runsHere(tool):
            working = "\(tool)(\(arg))"
            try? await Task.sleep(for: .milliseconds(150))
            reply(twins.run(tool, arg) ?? "That did not work.", model: nil, tool: working)
            return
        case .tool, .agent:
            if macPaired { await askMac(line) } else { reply(device == "Mac" ? "I can't do that one from here." : "That one needs your Mac. Pair it in Settings and ask again.", model: nil) }
            return
        case .none:
            if let quick = twins.exact(line) { reply(quick, model: nil); return }
        }
        if model.isReady {
            await askPhone(line)
        } else if macPaired {
            await askMac(line)
        } else {
            reply(device == "Mac" ? "I can answer that once my models are on this Mac. Open Settings and click Download." : "I can answer that once my models are on this iPhone. Start a new chat and tap Download, or pair your Mac in Settings.", model: nil)
        }
    }

    /// Her picker on the phone chooses a tool; an exact twin runs it, anything else goes to the instruct model.
    @MainActor
    private func askPhone(_ line: String) async {
        do {
            working = "thinking"
            if let (tool, arg) = try await model.pick(line) {
                if Twins.shared.runsHere(tool) {
                    working = "\(tool)(\(arg))"
                    reply(Twins.shared.run(tool, arg) ?? "That did not work.", model: nil, tool: working)
                    return
                }
                if macPaired { await askMac(line); return }
            }
            working = nil
            var text = ""
            let message = Message(role: .assistant, text: "")
            current.messages.append(message)
            for try await piece in model.answer(line, memory: Twins.shared.memoryContext(line)) {
                text += piece
                if let i = current.messages.firstIndex(where: { $0.id == message.id }) { current.messages[i].text = text }
            }
            if let i = current.messages.firstIndex(where: { $0.id == message.id }) { current.messages[i].model = "Qwen2.5 1.5B on this \(device)" }
        } catch {
            if !Task.isCancelled { self.error = error.localizedDescription }
        }
    }

    /// The paired Mac answers: its own tools, its bigger model, and its ask-before-writing rule carried over.
    @MainActor
    private func askMac(_ line: String) async {
        do {
            var tool: String?
            for try await event in bridge.ask(line) {
                switch event {
                case .working(let w): working = w; tool = w.contains("(") ? w : tool
                case .confirm(let name, let args, let note): hideKeyboard(); pendingConfirm = (name, args, note); working = nil
                case .mode: break
                case .answer(let a):
                    working = nil
                    let (text, model) = split(a)
                    reply(text, model: model.map { "\($0) on your Mac" }, tool: tool)
                }
            }
        } catch {
            if !Task.isCancelled { self.error = error.localizedDescription }
        }
    }

    private func reply(_ text: String, model: String?, tool: String? = nil) {
        current.messages.append(Message(role: .assistant, text: text, model: model, tool: tool))
    }

    /// The last user line, asked again.
    func retry() {
        guard let last = current.messages.last(where: { $0.role == .user })?.text else { return }
        if current.messages.last?.role == .assistant { current.messages.removeLast() }
        if current.messages.last?.role == .user { current.messages.removeLast() }
        send(last)
    }

    func answerConfirm(_ yes: Bool) {
        pendingConfirm = nil
        Task { try? await bridge.confirm(yes); next() }
    }

    /// "(Answered by Qwen3.5-9B on this Mac, not by me.)" becomes a label under the reply instead of a sentence inside it.
    private func split(_ answer: String) -> (String, String?) {
        let pattern = #"\s*\(Answered by (.+?) on this Mac(?:, not by me)?\.\)\s*$"#
        guard let re = try? NSRegularExpression(pattern: pattern), let m = re.firstMatch(in: answer, range: NSRange(answer.startIndex..., in: answer)),
              let modelRange = Range(m.range(at: 1), in: answer), let whole = Range(m.range, in: answer) else { return (answer, nil) }
        return (String(answer[..<whole.lowerBound]), String(answer[modelRange]))
    }
}
