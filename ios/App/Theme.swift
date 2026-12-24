// Samantha for iPhone: the look, the same tokens as the top of web/landing.css. White or navy, soft cards, one accent:
// cobalt, from the icon, for what you press and what you said. The tape's other colours stay as small as its cells. Liquid glass on iOS 26, plain outlines before it. No gradients, no shadows, no emojis.
import SwiftUI

enum Theme {
    static let paper = Color(light: 0xFFFFFF, dark: 0x070A1C)
    static let ink = Color(light: 0x0D1230, dark: 0xF4F6FF)
    static let muted = Color(light: 0x525A80, dark: 0xA9B1D6)
    static let line = Color(light: 0xD9DFF7, dark: 0x272E5C)
    static let bubble = Color(light: 0xE8EDFF, dark: 0x272E5C)
    static let card = Color(light: 0xF7F9FF, dark: 0x0D1230)
    static let accent = Color(light: 0x3352FF, dark: 0x3352FF)
    /// The cells of the tape in her icon, in order: cobalt, violet, pink, teal.
    static let cells = [Color(light: 0x3352FF, dark: 0x8FA4FF), Color(light: 0x7A3FF2, dark: 0xB99BFF), Color(light: 0xCF1F68, dark: 0xFF7FB2), Color(light: 0x087A6D, dark: 0x3FDCC6)]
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
