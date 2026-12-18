// Her replies as blocks, shared by the Mac app and the phone app: headings, bullet and numbered lists, quotes and
// paragraphs out of plain Markdown, drawn with room between them. Code fences are split off first (gui/Highlight.swift).
import SwiftUI

enum ProseBlock: Equatable {
    case heading(Int, String)
    case item(mark: String, depth: Int, text: String)   // mark is "•" or "3."
    case quote(String)
    case rule
    case text(String)
}

/// Prose cut into blocks. Lines that belong to no list, heading or quote stay together as one paragraph, her line breaks kept.
func proseBlocks(_ s: String) -> [ProseBlock] {
    var out: [ProseBlock] = [], para: [String] = []
    func flush() { if !para.isEmpty { out.append(.text(para.joined(separator: "\n"))); para = [] } }
    for raw in s.components(separatedBy: "\n") {
        let depth = raw.prefix { $0 == " " || $0 == "\t" }.reduce(0) { $0 + ($1 == "\t" ? 4 : 1) } / 2
        let line = raw.trimmingCharacters(in: .whitespaces)
        let hashes = line.prefix { $0 == "#" }.count
        if line.isEmpty { flush(); continue }
        if (1...6).contains(hashes), line.dropFirst(hashes).hasPrefix(" ") {
            flush(); out.append(.heading(hashes, String(line.dropFirst(hashes)).trimmingCharacters(in: .whitespaces)))
        } else if ["- ", "* ", "• "].contains(where: line.hasPrefix) {
            flush(); out.append(.item(mark: "•", depth: min(depth, 3), text: String(line.dropFirst(2)).trimmingCharacters(in: .whitespaces)))
        } else if let m = line.range(of: #"^\d{1,3}[.)] "#, options: .regularExpression) {
            flush(); out.append(.item(mark: line[m].dropLast(2) + ".", depth: min(depth, 3), text: String(line[m.upperBound...])))
        } else if line.hasPrefix("> ") {
            flush(); out.append(.quote(String(line.dropFirst(2))))
        } else if line == "---" || line == "***" {
            flush(); out.append(.rule)
        } else { para.append(raw) }
    }
    flush()
    return out
}

/// One prose stretch of a reply.
struct Prose: View {
    let text: String
    var size: CGFloat = 17
    var line: CGFloat = 5

    var body: some View {
        let blocks = proseBlocks(text)
        VStack(alignment: .leading, spacing: 0) {
            ForEach(Array(blocks.enumerated()), id: \.offset) { i, block in
                row(block).padding(.top, i == 0 ? 0 : gap(blocks[i - 1], block))
            }
        }
        .textSelection(.enabled)
        .frame(maxWidth: .infinity, alignment: .leading)
    }

    /// List items sit close together; a heading gets air above it.
    private func gap(_ a: ProseBlock, _ b: ProseBlock) -> CGFloat {
        if case .heading = b { return size * 1.2 }
        if case .item = a, case .item = b { return size * 0.4 }
        if case .heading = a { return size * 0.45 }
        return size * 0.75
    }

    @ViewBuilder private func row(_ block: ProseBlock) -> some View {
        switch block {
        case .heading(let level, let s):
            Text(inlineMarkdown(s)).font(Typeface.sized(size + (level == 1 ? 5 : level == 2 ? 3 : 1), weight: .semibold)).accessibilityAddTraits(.isHeader)
        case .item(let mark, let depth, let s):
            HStack(alignment: .firstTextBaseline, spacing: 8) {
                Text(mark).font(Typeface.sized(size)).foregroundStyle(.secondary).monospacedDigit()
                    .frame(minWidth: size * 1.1, alignment: mark == "•" ? .center : .trailing)
                Text(inlineMarkdown(s)).font(Typeface.sized(size)).lineSpacing(line)
            }
            .padding(.leading, CGFloat(depth) * size)
        case .quote(let s):
            Text(inlineMarkdown(s)).font(Typeface.sized(size)).lineSpacing(line).foregroundStyle(.secondary)
                .padding(.leading, 14).overlay(alignment: .leading) { Capsule().fill(.quaternary).frame(width: 3) }
        case .rule: Divider()
        case .text(let s): Text(inlineMarkdown(s)).font(Typeface.sized(size)).lineSpacing(line)
        }
    }
}

/// What she can do right now with one tap, on an empty screen: a symbol, the few words you see, and the line she is sent.
struct Starter: Identifiable {
    let symbol: String, title: String, ask: String
    var id: String { title }
}

/// The heading a past chat sits under: Today, Yesterday, Last 7 days, then its month.
func daySection(_ date: Date, now: Date = Date(), calendar: Calendar = .current) -> String {
    let days = calendar.dateComponents([.day], from: calendar.startOfDay(for: date), to: calendar.startOfDay(for: now)).day ?? 0
    return days <= 0 ? "Today" : days == 1 ? "Yesterday" : days <= 7 ? "Last 7 days" : date.formatted(.dateTime.month(.wide).year())
}

/// Asserts for `SamanthaGUI --check`.
func proseSelfTest() -> Bool {
    let now = Date(timeIntervalSince1970: 1_766_000_000), day = 86_400.0
    let days = [0, 1, 5, 7].map { daySection(now.addingTimeInterval(-day * $0), now: now) } == ["Today", "Yesterday", "Last 7 days", "Last 7 days"]
    return days && proseBlocks("# Hi\nOne\ntwo\n\n- a\n  - b\n2. c\n> q\n---") == [.heading(1, "Hi"), .text("One\ntwo"), .item(mark: "•", depth: 0, text: "a"),
        .item(mark: "•", depth: 1, text: "b"), .item(mark: "2.", depth: 0, text: "c"), .quote("q"), .rule]
        && proseBlocks("2026 was #1 - really") == [.text("2026 was #1 - really")] && proseBlocks("").isEmpty
}
