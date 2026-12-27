// The old screen look from the top of the landing page: flat gray, dots that swell toward the bottom, and scanlines. Drawn,
// never a picture, and one file for the Mac app and the iPhone app. It sits behind her icon and never behind words, so nothing
// gets harder to read.
import SwiftUI

struct OldScreen: View {
    static let field = Color(light: 0xF1F1F4, dark: 0x141416)
    static let ink = Color(light: 0x000000, dark: 0xFFFFFF)

    // Shapes, never a Canvas: that one draws with the graphics chip, and on a Mac without one (a virtual machine) the app ended as it opened
    var body: some View {
        ZStack {
            Self.field
            Dots().fill(Self.ink.opacity(0.1))
            Lines().fill(Self.ink.opacity(0.04))
        }
        .clipped()
        .accessibilityHidden(true)
    }

    /// Every 6 points, small at the top and big at the bottom.
    private struct Dots: Shape {
        func path(in box: CGRect) -> Path {
            var dots = Path()
            for y in stride(from: CGFloat(3), to: box.height + 3, by: 6) {
                let r = 0.6 + 1.8 * min(1, y / max(1, box.height))
                for x in stride(from: CGFloat(3), to: box.width + 3, by: 6) { dots.addEllipse(in: CGRect(x: x - r, y: y - r, width: r * 2, height: r * 2)) }
            }
            return dots
        }
    }

    /// A line in every fourth row.
    private struct Lines: Shape {
        func path(in box: CGRect) -> Path {
            var lines = Path()
            for y in stride(from: CGFloat(0), to: box.height, by: 4) { lines.addRect(CGRect(x: 0, y: y, width: box.width, height: 1)) }
            return lines
        }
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
