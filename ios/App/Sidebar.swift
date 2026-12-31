// The drawer: past chats by day, a search that looks inside them, and the way to Settings.
import SwiftUI

struct Sidebar: View {
    @Environment(Store.self) private var store
    @State private var query = ""
    var onClose: () -> Void
    var onSettings: () -> Void

    private var found: [Chat] {
        let q = query.trimmingCharacters(in: .whitespaces)
        return q.isEmpty ? store.chats : store.chats.filter { c in c.title.localizedCaseInsensitiveContains(q) || c.messages.contains { $0.text.localizedCaseInsensitiveContains(q) } }
    }

    var body: some View {
        VStack(alignment: .leading, spacing: 0) {
            #if os(iOS)
            HStack(spacing: 12) {
                Mark(size: 30)
                Text("Samantha").font(Typeface.sized(20, weight: .semibold, relativeTo: .title3)).foregroundStyle(Theme.ink)
                Spacer()
                Button(action: onClose) { Image(systemName: "xmark").font(.system(.subheadline, weight: .semibold)).foregroundStyle(Theme.muted).frame(width: 44, height: 44) }
                    .buttonStyle(Press()).accessibilityLabel("Close")
            }
            .padding(.leading, 20).padding(.trailing, 8).padding(.top, 8)
            #endif
            HStack(spacing: 8) {
                Image(systemName: "magnifyingglass").foregroundStyle(Theme.muted)
                TextField("Search chats", text: $query).textFieldStyle(.plain).autocorrectionDisabled().foregroundStyle(Theme.ink)
                if !query.isEmpty { Button { query = "" } label: { Image(systemName: "xmark.circle.fill").foregroundStyle(Theme.muted) }.accessibilityLabel("Clear") }
            }
            .font(Typeface.sized(desk ? 13 : 16)).padding(.horizontal, 12).frame(height: desk ? 28 : 44)
            .background(desk ? Theme.ink.opacity(0.06) : Theme.card, in: Capsule()).padding(.horizontal, desk ? 12 : 16).padding(.vertical, 8)
            if found.isEmpty {
                Text(query.isEmpty ? "Your chats will be here." : "Nothing about \(query).").font(Typeface.sized(desk ? 13 : 15)).foregroundStyle(Theme.muted)
                    .frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                List {
                    ForEach(chatSections(found), id: \.title) { section in
                        Section {
                            ForEach(section.chats) { row($0) }
                        } header: { Text(section.title).font(Typeface.sized(13, weight: .semibold, relativeTo: .footnote)).foregroundStyle(Theme.muted).textCase(nil).padding(.leading, 4) }
                        .listSectionSeparator(.hidden)
                    }
                }
                .listStyle(.plain).scrollContentBackground(.hidden).environment(\.defaultMinListRowHeight, desk ? 28 : 44)
            }
            Divider().overlay(Theme.line)
            #if os(macOS)
            SettingsLink { Label("Settings", systemImage: "gearshape").font(Typeface.sized(13)).foregroundStyle(Theme.muted).frame(maxWidth: .infinity, minHeight: 28, alignment: .leading).contentShape(Rectangle()) }
                .buttonStyle(Press()).padding(.horizontal, 20).padding(.vertical, 8)
            #else
            Button(action: onSettings) {
                HStack(spacing: 12) {
                    Image(systemName: "gearshape").font(.system(.body, weight: .medium))
                    VStack(alignment: .leading, spacing: 1) {
                        Text("Settings").font(Typeface.sized(16, weight: .medium)).foregroundStyle(Theme.ink)
                        Text(store.pairing.isSet ? "Paired with \(store.pairing.host)" : "Her models, and your Mac").font(Theme.small).foregroundStyle(Theme.muted).lineLimit(1)
                    }
                    Spacer()
                }
                .foregroundStyle(Theme.muted).padding(.horizontal, 20).padding(.vertical, 12).contentShape(Rectangle())
            }
            .buttonStyle(Press())
            #endif
        }
        .frame(maxHeight: .infinity)
        #if os(iOS)
        .frame(width: 316)
        .background(Theme.paper, ignoresSafeAreaEdges: .all)
        #endif
    }

    private func row(_ chat: Chat) -> some View {
        Button { store.open(chat); onClose() } label: {
            Text(chat.title).font(Typeface.sized(desk ? 13 : 16)).foregroundStyle(Theme.ink).lineLimit(1)
                .frame(maxWidth: .infinity, minHeight: desk ? 28 : 44, alignment: .leading).padding(.horizontal, 12)
                .background(chat.id == store.current.id ? (desk ? Theme.ink.opacity(0.08) : Theme.bubble) : .clear, in: RoundedRectangle(cornerRadius: desk ? 8 : 12, style: .continuous))
                .contentShape(Rectangle())
        }
        .buttonStyle(Press()).disabled(store.busy && chat.id != store.current.id)
        .listRowInsets(EdgeInsets(top: 0, leading: 8, bottom: 0, trailing: 8)).listRowSeparator(.hidden).listRowBackground(Color.clear)
        .swipeActions { Button("Delete", role: .destructive) { store.delete(chat) } }
        .contextMenu { Button("Delete", systemImage: "trash", role: .destructive) { store.delete(chat) } }
    }
}

/// On the home screen until her models are here: what they are for, what they cost you, one button, then the progress.
struct ModelCard: View {
    @Environment(Store.self) private var store

    var body: some View {
        VStack(alignment: .leading, spacing: 12) {
            switch store.model.state {
            case .downloading(let f):
                HStack { Text("Downloading").font(Theme.title); Spacer(); Text("\(Int(f * 100))%").font(Theme.body).monospacedDigit().foregroundStyle(Theme.muted) }
                ProgressView(value: f).tint(Theme.link)
                Text("Keep the app open. My exact tools work while you wait.").font(Typeface.sized(15, relativeTo: .subheadline)).foregroundStyle(Theme.muted).fixedSize(horizontal: false, vertical: true)
            case .failed(let why):
                Text("The download stopped").font(Theme.title)
                Text(why).font(Typeface.sized(15, relativeTo: .subheadline)).foregroundStyle(Theme.muted).lineLimit(3)
                button("Try again")
            default:
                (desk ? AnyLayout(HStackLayout(spacing: 16)) : AnyLayout(VStackLayout(alignment: .leading, spacing: 12))) {
                    VStack(alignment: .leading, spacing: desk ? 4 : 12) {
                        Text("Get my models").font(Theme.title)
                        Text("About 2 GB, once. Then I can chat and write with no network.").font(Typeface.sized(desk ? 13 : 15, relativeTo: .subheadline)).foregroundStyle(Theme.muted).fixedSize(horizontal: false, vertical: true)
                    }
                    .frame(maxWidth: .infinity, alignment: .leading)
                    button("Download")
                }
            }
        }
        .foregroundStyle(Theme.ink).multilineTextAlignment(.leading)
        .frame(maxWidth: .infinity, alignment: .leading).padding(16)
        .background(Theme.card, in: Theme.shape)
    }

    private func button(_ label: String) -> some View {
        Button { Task { await store.model.load() } } label: {
            Text(label).font(Typeface.sized(desk ? 13 : 16, weight: .semibold)).foregroundStyle(Theme.onAccent).frame(maxWidth: desk ? 112 : .infinity, minHeight: desk ? 32 : 48).background(Theme.accent, in: Capsule())
        }
        .buttonStyle(Press())
    }
}

/// Her models on the phone: not here yet, downloading, ready, or what went wrong.
struct ModelRow: View {
    @Environment(Store.self) private var store

    var body: some View {
        switch store.model.state {
        case .idle:
            Button("Download her models (about 2 GB, once)") { Task { await store.model.load() } }.foregroundStyle(Theme.ink)
        case .downloading(let f):
            VStack(alignment: .leading, spacing: 6) {
                Text("Downloading, \(Int(f * 100))%").font(Theme.body)
                ProgressView(value: f).tint(Theme.link)
            }
        case .ready:
            Label("Ready. Her picker and a 1.5B instruct model run on this \(device).", systemImage: "checkmark.circle").foregroundStyle(Theme.ink)
        case .failed(let why):
            VStack(alignment: .leading, spacing: 6) {
                Text(why).font(Theme.small).foregroundStyle(Theme.muted)
                Button("Try again") { Task { await store.model.load() } }.foregroundStyle(Theme.ink)
            }
        }
    }
}

/// Pairing: the Mac's address and the secret from the bridge's terminal line, and a button that pings it.
struct SettingsView: View {
    @Environment(Store.self) private var store
    @Environment(\.dismiss) private var dismiss
    @State private var pairing = Pairing()
    @State private var status = ""

    var body: some View {
        NavigationStack {
            Form {
                Section("On this \(device)") { ModelRow() }
                #if os(iOS)   // a Mac has nothing to pair with
                Section {
                    LabeledContent("Host") {
                        TextField("192.168.1.20", text: $pairing.host)
                            #if os(iOS)
                            .textInputAutocapitalization(.never).keyboardType(.URL)
                            #endif
                            .autocorrectionDisabled().multilineTextAlignment(.trailing)
                    }
                    LabeledContent("Port") {
                        TextField("8128", value: $pairing.port, format: .number.grouping(.never))
                            #if os(iOS)
                            .keyboardType(.numberPad)
                            #endif
                            .multilineTextAlignment(.trailing)
                    }
                    LabeledContent("Token") { SecureField("From your Mac", text: $pairing.token).multilineTextAlignment(.trailing) }
                    Button("Test connection") { test() }.foregroundStyle(Theme.ink).disabled(!pairing.isSet)
                    if !status.isEmpty { Text(status).font(Theme.small).foregroundStyle(Theme.muted) }
                } header: { Text("Your Mac (optional)") } footer: {
                    Text("Adds your Mac's own tools and its bigger model. In Samantha on the Mac, choose File, then Pair iPhone, and point this iPhone's camera at the code. Everything stays on your network.")
                }
                #endif
                #if DEBUG
                // Scripted answers for screenshots and rehearsal only; never in a store build.
                Section { Toggle("Rehearse with a stand-in Mac", isOn: Binding(get: { store.useMock }, set: { store.useMock = $0 })) }
                #endif
            }
            .formStyle(.grouped)
            .font(Theme.body)
            .tint(Theme.link)
            .navigationTitle("Settings")
            #if os(iOS)
            .navigationBarTitleDisplayMode(.inline)
            #endif
            #if os(iOS)
            .toolbar {
                ToolbarItem(placement: .confirmationAction) { Button("Done") { pairing.save(); store.pairing = pairing; dismiss() }.foregroundStyle(Theme.ink) }
            }
            #else
            .fixedSize(horizontal: false, vertical: true)   // the window is as tall as what is in it
            #endif
            .onAppear { pairing = store.pairing }
        }
    }

    private func test() {
        status = "Looking for it"
        Task {
            do {
                let v = try await RealClient(pairing: pairing).ping()
                status = "Connected. Samantha \(v) on \(pairing.host)."
            } catch {
                status = error.localizedDescription
            }
        }
    }
}
