// Samantha for iPhone: the look, the same tokens as the top of web/landing.css. White or navy, soft cards, one accent:
// yellow with navy on it, for what you press and what you said. The other colours stay as small as the cells of her tape. No purple, no teal fields. Liquid glass on iOS 26, plain outlines before it. No gradients, no shadows, no emojis.
import SwiftUI

enum Theme {
    static let paper = Color(light: 0xFFFFFF, dark: 0x031A3A)
    static let ink = Color(light: 0x03224C, dark: 0xF0F6FC)
    static let muted = Color(light: 0x47607F, dark: 0xA9C1DA)
    static let line = Color(light: 0xD3E0F0, dark: 0x17407A)
    static let bubble = Color(light: 0xE4EEFB, dark: 0x17407A)
    static let card = Color(light: 0xFFFFFF, dark: 0x072349)
    static let accent = Color(light: 0xFFD23F, dark: 0xFFD23F)
    static let onAccent = Color(light: 0x03224C, dark: 0x03224C)
    /// Thin things, where yellow is too pale on white: links, switches, a progress bar.
    static let link = Color(light: 0x0D4287, dark: 0xFFDC66)
    /// Small marks only, in order: blue, teal, orange, coral.
    static let cells = [Color(light: 0x0D4287, dark: 0x56A3E8), Color(light: 0x016E6B, dark: 0x35BFB8), Color(light: 0x9A4A00, dark: 0xFF9A3D), Color(light: 0xB23A2A, dark: 0xF47A6A)]

    static let body = Typeface.sized(17)
    static let bodyLine: CGFloat = 5
    static let title = Typeface.sized(17, weight: .semibold)
    static let greeting = Typeface.sized(30, weight: .semibold, relativeTo: .title)
    static let small = Typeface.sized(13, relativeTo: .footnote)
    static let call = Font.system(.footnote, design: .monospaced)   // "time_in(tokyo)", what she ran
}

extension View {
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
