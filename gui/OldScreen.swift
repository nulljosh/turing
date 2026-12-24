// The old screen look from the top of the landing page: flat violet, dots that swell toward the bottom, and scanlines. Drawn,
// never a picture, and one file for the Mac app and the iPhone app. It sits behind her icon and never behind words, so nothing
// gets harder to read.
import SwiftUI

struct OldScreen: View {
    static let violet = Color(light: 0x7A3FF2, dark: 0x7A3FF2)
    static let ink = Color(light: 0x070A1C, dark: 0x070A1C)

    var body: some View {
        Canvas { context, size in
            guard size.height > 0 else { return }
            context.fill(Path(CGRect(origin: .zero, size: size)), with: .color(Self.violet))
            var dots = Path(), lines = Path()
            for y in stride(from: CGFloat(3), to: size.height + 3, by: 6) {
                let r = 0.6 + 1.8 * min(1, y / size.height)
                for x in stride(from: CGFloat(3), to: size.width + 3, by: 6) { dots.addEllipse(in: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)) }
            }
            for y in stride(from: CGFloat(0), to: size.height, by: 4) { lines.addRect(CGRect(x: 0, y: y, width: size.width, height: 1)) }
            context.fill(dots, with: .color(Self.ink.opacity(0.22)))
            context.fill(lines, with: .color(Self.ink.opacity(0.16)))
        }
        .accessibilityHidden(true)
    }
}

/// An animation, or none when Reduce Motion is on: things then change in place instead of sliding.
func calm(_ animation: Animation) -> Animation? {
    #if os(iOS)
    return UIAccessibility.isReduceMotionEnabled ? nil : animation
    #else
    return NSWorkspace.shared.accessibilityDisplayShouldReduceMotion ? nil : animation
    #endif
}
