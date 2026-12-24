// Samantha for iPhone: the look, the same tokens as the top of web/landing.css. White or navy, soft cards, one accent:
// orange with navy on it, for what you press and what you said. The other colours stay as small as the cells of her tape. No purple, no teal fields. Liquid glass on iOS 26, plain outlines before it. No gradients, no shadows, no emojis.
import SwiftUI

enum Theme {
    static let paper = Color(light: 0xF7FAFE, dark: 0x001A35)
    static let ink = Color(light: 0x00254A, dark: 0xF0F6FC)
    static let muted = Color(light: 0x46617C, dark: 0xA9C1DA)
    static let line = Color(light: 0xCFE1F0, dark: 0x1D4570)
    static let bubble = Color(light: 0xDCEDFB, dark: 0x1D4570)
    static let card = Color(light: 0xFFFFFF, dark: 0x06264A)
    static let accent = Color(light: 0xFF9A3D, dark: 0xFF9A3D)
    static let onAccent = Color(light: 0x00203F, dark: 0x00203F)
    /// Thin things, where orange is too pale on white: links, switches, a progress bar.
    static let link = Color(light: 0x1D5FA8, dark: 0xFFB878)
    /// Small marks only, in order: blue, teal, yellow, coral.
    static let cells = [Color(light: 0x1D5FA8, dark: 0x56A3E8), Color(light: 0x016E6B, dark: 0x35BFB8), Color(light: 0x7D5800, dark: 0xF8D03C), Color(light: 0xB23A2A, dark: 0xF47A6A)]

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
