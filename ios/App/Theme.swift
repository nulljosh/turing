// Samantha for iPhone: the look, the same tokens as the top of web/landing.css. Black and white, soft cards:
// black on white or white on black for what you press and what you said. The only colour is the cells of her tape and her icon. Liquid glass on iOS 26, plain outlines before it. No gradients, no shadows, no emojis.
import SwiftUI

enum Theme {
    static let paper = Color(light: 0xFFFFFF, dark: 0x000000)
    static let ink = Color(light: 0x000000, dark: 0xFFFFFF)
    static let muted = Color(light: 0x5C5C64, dark: 0xA1A1A8)
    static let line = Color(light: 0xE2E2E6, dark: 0x2A2A2E)
    static let bubble = Color(light: 0xF1F1F4, dark: 0x232327)
    static let card = Color(light: 0xF4F4F6, dark: 0x161618)
    static let accent = Color(light: 0x000000, dark: 0xFFFFFF)
    static let onAccent = Color(light: 0xFFFFFF, dark: 0x000000)
    /// Thin things: links, switches, a progress bar.
    static let link = Color(light: 0x000000, dark: 0xFFFFFF)
    /// Small marks only, in order: blue, teal, yellow, coral.
    static let cells = [Color(light: 0x1D5FA8, dark: 0x56A3E8), Color(light: 0x016E6B, dark: 0x35BFB8), Color(light: 0x7D5800, dark: 0xF8D03C), Color(light: 0xB23A2A, dark: 0xF47A6A)]

    static let body = Typeface.sized(desk ? 15 : 17)
    static let bodyLine: CGFloat = 5
    static let title = Typeface.sized(desk ? 15 : 17, weight: .semibold)
    static let greeting = Typeface.sized(30, weight: .semibold, relativeTo: .title)
    static let small = Typeface.sized(13, relativeTo: .footnote)
    /// One corner for every card.
    static let shape = RoundedRectangle(cornerRadius: 20, style: .continuous)
    static let call = Font.system(.footnote, design: .monospaced)   // "time_in(tokyo)", what she ran
}

extension View {
    /// A page wide enough to read and no wider, in the middle of a big window.
    func column() -> some View { frame(maxWidth: 752).frame(maxWidth: .infinity) }

    /// Liquid glass on iOS 26, a filled shape with a hairline before it.
    @ViewBuilder func glass<S: InsettableShape>(_ shape: S) -> some View {
        #if compiler(>=6.2)
        if #available(iOS 26, macOS 26, *) { glassEffect(.regular.interactive(), in: shape) }
        else { background(Theme.card, in: shape).overlay(shape.strokeBorder(Theme.line)) }
        #else
        background(Theme.card, in: shape).overlay(shape.strokeBorder(Theme.line))
        #endif
    }
}

/// Puts text on the clipboard, on either platform.
func copyToClipboard(_ text: String) {
    #if os(iOS)
    UIPasteboard.general.string = text
    #else
    NSPasteboard.general.clearContents(); NSPasteboard.general.setString(text, forType: .string)
    #endif
}

/// The icon, a Turing machine reading its tape (scripts/gen_icon.py cuts it to its tile).
struct Mark: View {
    var size: CGFloat = 72

    private var picture: Image {
        guard let path = Bundle.main.path(forResource: "mark", ofType: "png") else { return Image(systemName: "t.square.fill") }
        #if os(iOS)
        return UIImage(contentsOfFile: path).map(Image.init(uiImage:)) ?? Image(systemName: "t.square.fill")
        #else
        return NSImage(contentsOfFile: path).map(Image.init(nsImage:)) ?? Image(systemName: "t.square.fill")
        #endif
    }

    var body: some View {
        picture.resizable().interpolation(.high).scaledToFit().frame(width: size, height: size).accessibilityLabel("Samantha")
    }
}
