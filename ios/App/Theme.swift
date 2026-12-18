// Samantha for iPhone: the look, the same tokens as the top of web/landing.css. White or black, cool grays, one accent:
// graphite in light, silver in dark. Her glass on iOS 26, plain outlines before it. No gradients, no shadows, no emojis.
import SwiftUI

enum Theme {
    static let paper = Color(light: 0xFFFFFF, dark: 0x000000)
    static let ink = Color(light: 0x151515, dark: 0xF2F2F2)
    static let muted = Color(light: 0x5F6368, dark: 0x9A9A9A)
    static let line = Color(light: 0xE3E5E8, dark: 0x2A2B2E)
    static let bubble = Color(light: 0xEEEFF1, dark: 0x232427)
    static let card = Color(light: 0xF4F5F6, dark: 0x141517)
    static let accent = Color(light: 0x2A2C31, dark: 0xD3D6DB)
    static let onAccent = Color(light: 0xFFFFFF, dark: 0x111111)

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

/// Her icon, the black glasses on brushed aluminum (brand/icon-1024.png cut to its tile).
struct Mark: View {
    var size: CGFloat = 72

    private var picture: Image {
        guard let path = Bundle.main.path(forResource: "mark", ofType: "png") else { return Image(systemName: "eyeglasses") }
        #if os(iOS)
        return UIImage(contentsOfFile: path).map(Image.init(uiImage:)) ?? Image(systemName: "eyeglasses")
        #else
        return NSImage(contentsOfFile: path).map(Image.init(nsImage:)) ?? Image(systemName: "eyeglasses")
        #endif
    }

    var body: some View {
        picture.resizable().interpolation(.high).scaledToFit().frame(width: size, height: size).accessibilityLabel("Samantha")
    }
}
