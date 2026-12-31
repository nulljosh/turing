// Talking to her: the whole screen. She listens, sends when you stop, reads the answer out loud, then listens again.
// Her icon sits in two rings that follow your voice. Everything said is also in the chat behind this screen.
import SwiftUI

struct VoiceView: View {
    @Environment(Store.self) private var store
    @Environment(\.accessibilityReduceMotion) private var still
    private var voice: Voice { .shared }
    private var speaking: Bool { voice.reading != nil }

    private var state: String {
        if let p = voice.problem { return p }
        if voice.listening { return "Listening" }
        if store.busy { return "Thinking" }
        return speaking ? "Tap to interrupt" : "Tap to talk"
    }
    /// Your words while you talk, then hers.
    private var words: String {
        if voice.listening { return voice.heard }
        guard let last = store.current.messages.last else { return "" }
        return last.role == .assistant ? last.text.replacingOccurrences(of: "```[\\s\\S]*?```", with: "", options: .regularExpression) : last.text
    }

    var body: some View {
        VStack(spacing: 0) {
            HStack {
                Spacer()
                Button { close() } label: { Image(systemName: "xmark").font(.system(size: 17, weight: .semibold)).foregroundStyle(Theme.ink).frame(width: 44, height: 44).glass(Circle()) }
                    .buttonStyle(Press()).accessibilityLabel("Close voice").keyboardShortcut(.cancelAction)
            }
            .padding(.horizontal, 16).padding(.top, 8)
            Spacer()
            Button(action: tap) {
                ZStack {
                    ring(scale: 1.75, weight: 1); ring(scale: 1.35, weight: 2)
                    Mark(size: 148)
                }
                .frame(width: 300, height: 300).contentShape(Circle())
            }
            .buttonStyle(Press()).accessibilityLabel(voice.listening ? "Send" : speaking ? "Interrupt" : "Talk")
            Text(state).font(Theme.body).foregroundStyle(Theme.muted).multilineTextAlignment(.center).contentTransition(.opacity).padding(.horizontal, 32)
            ScrollView {
                Text(inlineMarkdown(words)).font(Typeface.sized(22, weight: .medium, relativeTo: .title2)).lineSpacing(5).foregroundStyle(Theme.ink)
                    .multilineTextAlignment(.center).frame(maxWidth: .infinity).padding(.horizontal, 28).padding(.vertical, 20)
            }
            .defaultScrollAnchor(voice.listening ? .bottom : .top).frame(maxHeight: 260).scrollBounceBehavior(.basedOnSize)
            Spacer()
        }
        .frame(maxWidth: .infinity, maxHeight: .infinity).background(Theme.paper)
        .animation(.easeOut(duration: 0.2), value: state)
        .onAppear { hideKeyboard(); voice.start() }
        // a pause of a second and a half means you are done
        .task(id: voice.heard) {
            guard voice.listening, !voice.heard.isEmpty else { return }
            try? await Task.sleep(for: .seconds(1.5))
            if !Task.isCancelled, voice.listening { finish() }
        }
        // she has finished reading: your turn again
        .onChange(of: voice.reading) { was, now in if was != nil, now == nil, store.voiceOpen, !voice.listening, !store.busy { voice.start() } }
        .sensoryFeedback(.impact(weight: .light), trigger: voice.listening)
        .accessibilityAddTraits(.isModal)
    }

    private func ring(scale: CGFloat, weight: CGFloat) -> some View {
        let reach = voice.listening && !still ? 1 + CGFloat(voice.level) * 0.22 * scale : 1
        return RoundedRectangle(cornerRadius: 34 * scale, style: .continuous).strokeBorder(Theme.line, lineWidth: weight)
            .frame(width: 148 * scale * 0.98, height: 148 * scale * 0.98).scaleEffect(reach).animation(.easeOut(duration: 0.12), value: voice.level)
    }

    private func tap() {
        if voice.listening { finish() }
        else if store.busy { store.stop() }
        else { voice.hush(); voice.start() }
    }

    private func finish() { store.send(voice.stop(), byVoice: true) }

    private func close() { voice.stop(); voice.hush(); withAnimation(calm(.snappy(duration: 0.25))) { store.voiceOpen = false } }
}
