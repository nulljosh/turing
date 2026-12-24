// Samantha for iPhone: the look, the same tokens as the top of web/landing.css. Pale or deep blue, soft cards, one accent:
// raspberry, for what you press and what you said. The other colours stay as small as the cells of her tape. No purple. Liquid glass on iOS 26, plain outlines before it. No gradients, no shadows, no emojis.
import SwiftUI

enum Theme {
    static let paper = Color(light: 0xF6FBFD, dark: 0x001F38)
    static let ink = Color(light: 0x00233D, dark: 0xEEF6FB)
    static let muted = Color(light: 0x3F5D70, dark: 0xA7C4D6)
    static let line = Color(light: 0xC8E2EA, dark: 0x1C4A67)
    static let bubble = Color(light: 0xDDEFF4, dark: 0x1C4A67)
    static let card = Color(light: 0xFFFFFF, dark: 0x052B47)
    static let accent = Color(light: 0xCE325D, dark: 0xCE325D)
    /// Small marks only, in order: blue, teal, yellow, orange.
    static let cells = [Color(light: 0x1F6FB2, dark: 0x56A3E8), Color(light: 0x007779, dark: 0x35BFB8), Color(light: 0x8A6A00, dark: 0xF8D03C), Color(light: 0xB4540A, dark: 0xF99A4B)]
    static let onAccent = Color(light: 0xFFFFFF, dark: 0xFFFFFF)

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
