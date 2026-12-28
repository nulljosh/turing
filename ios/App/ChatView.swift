// The conversation: her text plain on the page, yours in a soft bubble on the right, a quiet row while she works.
import SwiftUI

struct ChatView: View {
    @Environment(Store.self) private var store
    @State private var atEnd = true

    var body: some View {
        ScrollViewReader { proxy in
            ScrollView {
                LazyVStack(alignment: .leading, spacing: 24) {
                    ForEach(store.current.messages) { m in
                        MessageRow(message: m, isLast: m.id == store.current.messages.last?.id)
                    }
                    if let w = store.working { WorkingRow(text: w) }
                    ForEach(store.waiting) { w in WaitingRow(text: w.text) { store.waiting.removeAll { $0.id == w.id } } }
                    Color.clear.frame(height: 1).id("end").onAppear { atEnd = true }.onDisappear { atEnd = false }
                }
                .padding(.horizontal, 18).padding(.vertical, 12)
            }
            .scrollDismissesKeyboard(.interactively)
            .overlay(alignment: .bottom) {
                if !atEnd {
                    Button { withAnimation(calm(.default)) { toEnd(proxy) } } label: {
                        Image(systemName: "arrow.down").font(.system(.subheadline, weight: .semibold)).foregroundStyle(Theme.ink).frame(width: 44, height: 44).glass(Circle())
                    }
                    .buttonStyle(Press()).accessibilityLabel("Scroll to the newest message").padding(.bottom, 10).transition(.scale.combined(with: .opacity))
                }
            }
            .animation(calm(.snappy(duration: 0.2)), value: atEnd)
            .onAppear { toEnd(proxy) }
            .onChange(of: store.current.id) { _, _ in toEnd(proxy) }
            .onChange(of: store.current.messages.count) { _, _ in withAnimation(calm(.default)) { toEnd(proxy) } }
            .onChange(of: store.working) { _, _ in withAnimation(calm(.default)) { toEnd(proxy) } }
            .onChange(of: store.waiting.count) { _, _ in withAnimation(calm(.default)) { toEnd(proxy) } }
            // while she streams, keep up only if you have not scrolled away to read
            .onChange(of: store.current.messages.last?.text) { _, _ in if atEnd { toEnd(proxy) } }
            .sensoryFeedback(.impact(weight: .light), trigger: store.busy) { was, now in was && !now }
        }
    }

    /// The marker sits above the 12 points of air at the end, so aim a little past it: her buttons clear the composer.
    private func toEnd(_ proxy: ScrollViewProxy) { proxy.scrollTo("end", anchor: UnitPoint(x: 0.5, y: 0.97)) }
}

/// One you sent while she was busy: your bubble in outline, and a way to take it back.
struct WaitingRow: View {
    let text: String
    let remove: () -> Void

    var body: some View {
        HStack(spacing: 4) {
            Spacer(minLength: 24)
            Button(action: remove) { Image(systemName: "xmark").font(.system(size: 12, weight: .semibold)).foregroundStyle(Theme.muted).frame(width: 44, height: 44).contentShape(Rectangle()) }
                .buttonStyle(Press()).accessibilityLabel("Take back: \(text)")
            Text(text)
                .font(Theme.body).lineSpacing(3).foregroundStyle(Theme.muted)
                .padding(.horizontal, 16).padding(.vertical, 11)
                .overlay(RoundedRectangle(cornerRadius: 22, style: .continuous).strokeBorder(Theme.muted.opacity(0.5), style: StrokeStyle(lineWidth: 1, dash: [4, 4])))
                .accessibilityLabel("Waiting: \(text)")
        }
    }
}

struct MessageRow: View {
    @Environment(Store.self) private var store
    let message: Message
    let isLast: Bool
    private var writing: Bool { isLast && store.busy }

    var body: some View {
        if message.role == .user {
            HStack {
                Spacer(minLength: 56)
                Text(message.text)
                    .font(Theme.body).lineSpacing(3).foregroundStyle(Theme.onAccent)
                    .padding(.horizontal, 16).padding(.vertical, 11)
                    .background(Theme.accent, in: RoundedRectangle(cornerRadius: 22, style: .continuous))
                    .contextMenu { Button("Copy", systemImage: "doc.on.doc") { copyToClipboard(message.text) } }
            }
        } else {
            VStack(alignment: .leading, spacing: 12) {
                if let tool = message.tool { Text(tool).font(Theme.call).foregroundStyle(Theme.muted).lineLimit(1).truncationMode(.middle) }
                // Prose with headings and lists; every ``` fence becomes a code block with its own Copy button.
                ForEach(Array(replySegments(message.text).enumerated()), id: \.offset) { _, seg in
                    if let lang = seg.lang { CodeBlock(code: seg.text, lang: lang) }
                    else { Prose(text: seg.text).foregroundStyle(Theme.ink) }
                }
                if let model = message.model {
                    Text("Answered by \(model)").font(Theme.small).foregroundStyle(Theme.muted)
                }
                // the row holds its place while she writes, so the page never jumps when she finishes
                ReplyActions(message: message, isLast: isLast).opacity(writing ? 0 : 1).disabled(writing).accessibilityHidden(writing)
            }
            .frame(maxWidth: .infinity, alignment: .leading)
        }
    }
}

/// Copy, read aloud, share, and ask again on the newest reply. Each target is 44 points wide, the symbols line up with her text.
struct ReplyActions: View {
    @Environment(Store.self) private var store
    let message: Message
    let isLast: Bool
    @State private var copied = false
    private var voice: Voice { .shared }
    private var reading: Bool { voice.reading == message.id }

    var body: some View {
        HStack(spacing: 0) {
            icon(copied ? "checkmark" : "doc.on.doc", "Copy") {
                copyToClipboard(message.text); copied = true
                Task { try? await Task.sleep(for: .seconds(1.5)); copied = false }
            }
            icon(reading ? "stop.circle" : "speaker.wave.2", reading ? "Stop reading" : "Read aloud") {
                if reading { voice.hush() } else { voice.say(message.text, id: message.id) }
            }
            ShareLink(item: message.text) { face("square.and.arrow.up") }.accessibilityLabel("Share")
            if isLast { icon("arrow.clockwise", "Ask again") { store.retry() } }
        }
        .buttonStyle(Press()).padding(.leading, -12).padding(.vertical, -8)
        .sensoryFeedback(.success, trigger: copied) { _, now in now }
    }

    private func icon(_ symbol: String, _ label: String, action: @escaping () -> Void) -> some View {
        Button(action: action) { face(symbol) }.accessibilityLabel(label)
    }

    private func face(_ symbol: String) -> some View {
        Image(systemName: symbol).font(.system(.subheadline, weight: .medium)).foregroundStyle(Theme.muted)
            .contentTransition(.symbolEffect(.replace)).frame(width: 44, height: 44).contentShape(Rectangle())
    }
}

/// One code block: monospaced, scrolls sideways instead of wrapping, with a Copy button that says Copied.
struct CodeBlock: View {
    let code: String
    let lang: String
    @State private var copied = false

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            HStack {
                Text(lang.isEmpty ? "code" : lang).font(Theme.small).foregroundStyle(Theme.muted)
                Spacer()
                Button {
                    copyToClipboard(code)
                    copied = true
                    Task { try? await Task.sleep(for: .seconds(1.5)); copied = false }
                } label: {
                    Label(copied ? "Copied" : "Copy", systemImage: copied ? "checkmark" : "doc.on.doc").font(Theme.small)
                        .padding(.vertical, 10).padding(.leading, 16).contentShape(Rectangle())
                }
                .buttonStyle(Press()).foregroundStyle(Theme.muted).accessibilityLabel("Copy code")
            }
            .padding(.horizontal, 14)
            Divider().overlay(Theme.line)
            ScrollView(.horizontal, showsIndicators: false) {
                Text(highlight(code, lang: lang)).font(.system(.subheadline, design: .monospaced)).lineSpacing(3).foregroundStyle(Theme.ink)
                    .textSelection(.enabled).fixedSize(horizontal: true, vertical: false).padding(14)
            }
        }
        .background(Theme.card, in: RoundedRectangle(cornerRadius: 16, style: .continuous))
        .clipShape(RoundedRectangle(cornerRadius: 16, style: .continuous))
    }
}

/// What she is doing right now: the tool she is running, or three quiet dots.
struct WorkingRow: View {
    let text: String

    var body: some View {
        HStack(spacing: 10) {
            Image(systemName: "ellipsis").font(.system(.title3, weight: .bold)).symbolEffect(.variableColor.iterative, options: .repeating)
            if text != "thinking" { Text(text).font(Theme.call).lineLimit(1).truncationMode(.middle) }
        }
        .foregroundStyle(Theme.muted).frame(minHeight: 28)
        .accessibilityElement(children: .ignore).accessibilityLabel("Working: \(text)")
    }
}

/// Before anything changes on the Mac: what she is about to do, and your yes or no.
struct ConfirmSheet: View {
    @Environment(Store.self) private var store

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            Text("May I do this on your Mac?").font(Typeface.sized(20, weight: .semibold, relativeTo: .title3)).foregroundStyle(Theme.ink)
            VStack(alignment: .leading, spacing: 8) {
                Text(store.pendingConfirm?.name.replacingOccurrences(of: "_", with: " ").capitalized(with: nil) ?? "").font(Theme.title).foregroundStyle(Theme.ink)
                ForEach(Array((store.pendingConfirm?.args ?? []).enumerated()), id: \.offset) { _, arg in
                    Text(arg).font(.system(.callout, design: .monospaced)).foregroundStyle(Theme.muted).lineLimit(4)
                }
                if let note = store.pendingConfirm?.note, !note.isEmpty { Text(note).font(Theme.small).foregroundStyle(Theme.muted) }
            }
            .frame(maxWidth: .infinity, alignment: .leading).padding(16)
            .background(Theme.card, in: RoundedRectangle(cornerRadius: 16, style: .continuous))
            Spacer(minLength: 0)
            HStack(spacing: 10) {
                choice("No", back: Theme.bubble, front: Theme.ink) { store.answerConfirm(false) }
                choice("Yes, do it", back: Theme.accent, front: Theme.onAccent) { store.answerConfirm(true) }
            }
        }
        .padding(.horizontal, 20).padding(.top, 28).padding(.bottom, 12)
        .frame(maxWidth: .infinity, maxHeight: .infinity, alignment: .leading)
        .presentationDetents([.height(264), .medium])
        .presentationDragIndicator(.visible)
    }

    private func choice(_ label: String, back: Color, front: Color, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Text(label).font(Theme.title).foregroundStyle(front).frame(maxWidth: .infinity, minHeight: 50).background(back, in: Capsule())
        }
        .buttonStyle(Press())
    }
}
