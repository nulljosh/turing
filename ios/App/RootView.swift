// The one screen: the bar, the home greeting or the conversation, the composer, and the history drawer over it.
import SwiftUI

struct RootView: View {
    @Environment(Store.self) private var store
    @State private var drawer = false
    @State private var settings = false
    @State private var offer: Pairing?  // a scanned code on screen as a question

    var body: some View {
        ZStack(alignment: .leading) {
            #if os(macOS)
            NavigationSplitView {
                Sidebar(onClose: {}, onSettings: {}).navigationSplitViewColumnWidth(min: 200, ideal: 232, max: 320)
            } detail: {
                page.navigationTitle("Samantha").navigationSubtitle(store.whereSheRuns).toolbar { newChat }
            }
            .tint(Theme.ink)
            #else
            NavigationStack {
                page.toolbar { bar }
                    .navigationBarTitleDisplayMode(.inline)
                    .toolbarBackground(Theme.paper, for: .navigationBar).toolbarBackground(.visible, for: .navigationBar)   // a bubble under her name made it unreadable
            }
            .tint(Theme.ink)
            #endif
            if drawer {
                Color.black.opacity(0.35).ignoresSafeArea().onTapGesture { close() }.accessibilityHidden(true).transition(.opacity)
                Sidebar(onClose: close, onSettings: { close(); settings = true }).transition(.move(edge: .leading))
            }
            if store.voiceOpen { VoiceView().zIndex(3).transition(.move(edge: .bottom)) }
        }
        .sheet(isPresented: $settings, onDismiss: { offer = store.pairOffer }) { SettingsView() }
        // Settings is where you read how to pair, so it may be open: it goes first, or the question could not show over it
        .onChange(of: store.pairOffer, initial: true) { _, new in if settings { settings = false } else { offer = new } }
        .alert("Pair with this Mac?", isPresented: Binding(get: { offer != nil }, set: { if !$0 { offer = nil; store.pairOffer = nil } }), presenting: offer) { mac in
            Button("Pair") { store.pair(mac) }
            Button("Cancel", role: .cancel) {}
        } message: { Text("What you ask can go to the Mac at \($0.host). Only pair if the code is on your own Mac's screen.") }
        .sheet(isPresented: Binding(get: { store.pendingConfirm != nil }, set: { if !$0 { store.answerConfirm(false) } })) {
            ConfirmSheet()
        }
        .alert(desk ? "That did not work" : "Could not reach your Mac", isPresented: Binding(get: { store.error != nil }, set: { if !$0 { store.error = nil } })) {
            Button("OK") { store.error = nil }
        } message: { Text(store.error ?? "") }
    }

    private func close() { withAnimation(calm(.snappy(duration: 0.22))) { drawer = false } }

    private var page: some View {
        Group { if store.current.messages.isEmpty { HomeView() } else { ChatView() } }
            .frame(maxWidth: .infinity, maxHeight: .infinity)
            .background(Theme.paper)
            .safeAreaInset(edge: .bottom, spacing: 0) { Composer().column() }
    }

    private var newChat: some ToolbarContent {
        ToolbarItem(placement: .primaryAction) {
            Button { store.newChat() } label: { Image(systemName: "square.and.pencil") }
                .accessibilityLabel("New chat").help("New chat").disabled(store.busy || store.current.messages.isEmpty)
        }
    }

    @ToolbarContentBuilder private var bar: some ToolbarContent {
        ToolbarItem(placement: .navigation) {
            Button { hideKeyboard(); withAnimation(calm(.snappy(duration: 0.25))) { drawer = true } } label: { Image(systemName: "line.3.horizontal") }
                .accessibilityLabel("Chats")
        }
        ToolbarItem(placement: .principal) {
            VStack(spacing: 0) {
                Text("Samantha").font(Typeface.sized(16, weight: .semibold)).foregroundStyle(Theme.ink)
                Text(store.whereSheRuns).font(Typeface.sized(11, relativeTo: .caption2)).foregroundStyle(Theme.muted)
            }
            .accessibilityElement(children: .combine)
        }
        newChat
    }
}

/// Drops the keyboard before a drawer or a sheet covers it.
func hideKeyboard() {
    #if os(iOS)
    UIApplication.shared.sendAction(#selector(UIResponder.resignFirstResponder), to: nil, from: nil, for: nil)
    #endif
}

/// An empty chat: who she is, four things that work with no model and no network, and her download until it is here.
struct HomeView: View {
    @Environment(Store.self) private var store
    private let starters = [
        Starter(symbol: "clock", title: "Time in Tokyo", ask: "What time is it in Tokyo"),
        Starter(symbol: "calendar", title: "Days until Christmas", ask: "How many days until Christmas"),
        Starter(symbol: "arrow.left.arrow.right", title: "5 miles in km", ask: "Convert 5 miles to km"),
        Starter(symbol: "percent", title: "15% of 240", ask: "What's 15% of 240"),
    ]
    private var greeting: String {
        switch Calendar.current.component(.hour, from: Date()) {
        case 5..<12: return "Good morning"
        case 12..<17: return "Good afternoon"
        default: return "Good evening"
        }
    }

    var body: some View {
        GeometryReader { box in
            ScrollView {
                VStack(spacing: 0) {
                    Spacer(minLength: 16)
                    Mark(size: 88).frame(maxWidth: .infinity, minHeight: 168)
                        .background(OldScreen()).clipShape(Theme.shape)
                    Text(greeting).font(Theme.greeting).foregroundStyle(Theme.ink).accessibilityAddTraits(.isHeader).padding(.top, 24)
                    Text(store.macPaired ? "Ask me anything. It stays on your devices." : "Ask me anything. It stays on this \(device).").font(Theme.body).foregroundStyle(Theme.muted).fixedSize(horizontal: false, vertical: true).padding(.top, 8)
                    Spacer(minLength: 24)
                    if !store.model.isReady { ModelCard().padding(.bottom, 12) }
                    LazyVGrid(columns: [GridItem(.flexible(), spacing: 12), GridItem(.flexible())], spacing: 12) {
                        ForEach(Array(starters.enumerated()), id: \.element.id) { n, s in
                            Button { store.send(s.ask) } label: {
                                // the pictures differ in height, so each gets the same box: the cards line up
                                (desk ? AnyLayout(HStackLayout(spacing: 12)) : AnyLayout(VStackLayout(alignment: .leading, spacing: 16))) {
                                    Image(systemName: s.symbol).font(.system(.body, weight: .medium)).frame(width: 24, height: 24, alignment: desk ? .center : .leading).foregroundStyle(Theme.cells[n % Theme.cells.count])
                                    Text(s.title).font(Typeface.sized(15, weight: .medium, relativeTo: .subheadline)).foregroundStyle(Theme.ink).lineLimit(1).minimumScaleFactor(0.8)
                                }
                                .frame(maxWidth: .infinity, alignment: .leading).padding(.horizontal, 16).padding(.vertical, desk ? 12 : 16)
                                .background(Theme.card, in: Theme.shape)
                            }
                            .buttonStyle(Press())
                        }
                    }
                }
                .multilineTextAlignment(.center)
                .padding(.horizontal, 16).padding(.bottom, 8)
                .frame(maxWidth: desk ? 512 : .infinity, minHeight: box.size.height)
                .frame(maxWidth: .infinity)
            }
            .scrollBounceBehavior(.basedOnSize)
            .scrollDismissesKeyboard(.interactively)
        }
    }
}

/// Anything tappable that is not a system button gives a little under the finger.
struct Press: ButtonStyle {
    func makeBody(configuration: Configuration) -> some View {
        configuration.label.scaleEffect(configuration.isPressed ? 0.97 : 1).opacity(configuration.isPressed ? 0.75 : 1)
            .animation(.easeOut(duration: 0.12), value: configuration.isPressed)
    }
}

/// A pill at the bottom that grows with the text: the mic, then send once there is text, then stop while she answers.
struct Composer: View {
    @Environment(Store.self) private var store
    @State private var text = ""
    @FocusState private var focused: Bool

    var body: some View {
        Group {
            HStack(alignment: .bottom, spacing: 8) {
                // No plus button until it does something (attachments come with her eyes); a dead control is worse than none.
                TextField("Ask Samantha", text: $text, axis: .vertical)
                    .font(Theme.body)
                    .textFieldStyle(.plain)
                    .lineLimit(1...6)
                    .focused($focused)
                    .foregroundStyle(Theme.ink)
                    .frame(minHeight: 36)
                    .accessibilityLabel("Ask Samantha")
                    .onSubmit(send)
                let empty = text.trimmingCharacters(in: .whitespacesAndNewlines).isEmpty
                if store.busy { round("stop.fill", "Stop", filled: empty) { store.stop() } }
                // Mic: the voice screen, where she listens, answers out loud and listens again.
                else if empty { round("mic", "Talk", filled: false, action: talk) }
                if !empty { round("arrow.up", "Send", filled: true, action: send) }  // while she is busy it waits its turn
            }
            .padding(.leading, 18).padding(.trailing, 7).padding(.vertical, 7)
            .glass(RoundedRectangle(cornerRadius: 25, style: .continuous))
        }
        .padding(.horizontal, 16).padding(.bottom, desk ? 16 : 8).padding(.top, 8)
        .onAppear { if desk { focused = true } }   // a Mac has a keyboard: just start typing
    }

    private func round(_ symbol: String, _ label: String, filled: Bool, action: @escaping () -> Void) -> some View {
        Button(action: action) {
            Image(systemName: symbol).font(.system(size: symbol == "stop.fill" ? 13 : 16, weight: .semibold))
                .foregroundStyle(filled ? Theme.onAccent : Theme.ink)
                .frame(width: 36, height: 36).background(filled ? Theme.accent : .clear, in: Circle())
                .contentShape(Circle().inset(by: -4))
        }
        .buttonStyle(Press()).accessibilityLabel(label).help(label)
    }

    private func talk() {
        focused = false
        withAnimation(calm(.snappy(duration: 0.3))) { store.voiceOpen = true }
    }

    private func send() {
        let line = text
        text = ""
        store.send(line)
    }
}
