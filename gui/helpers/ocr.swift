// Reads the text in an image with macOS Vision, one line per recognized line, top to bottom.
// Usage: swift ocr.swift image.png     (tools_util.read_screen calls it on a fresh screenshot)
//        swift ocr.swift --boxes image.png   first line "SCREEN<TAB>width<TAB>height" in points (main display),
//        then "x<TAB>y<TAB>w<TAB>h<TAB>text" per line, as fractions of the image with the origin top-left (tools_gui)
import Foundation
import Vision
import AppKit

let boxes = CommandLine.arguments.contains("--boxes")
let paths = CommandLine.arguments.dropFirst().filter { $0 != "--boxes" }
// Without Screen Recording a screenshot still works, but shows only the wallpaper and menu bar. No SCREEN line means
// tools_gui says what to allow, instead of "I do not see that on the screen".
if boxes && !CGPreflightScreenCaptureAccess() {
    FileHandle.standardError.write("no access\n".data(using: .utf8)!)
    exit(1)
}
guard let path = paths.first,
      let image = NSImage(contentsOfFile: path),
      let cg = image.cgImage(forProposedRect: nil, context: nil, hints: nil) else {
    FileHandle.standardError.write("no image\n".data(using: .utf8)!)
    exit(1)
}
/// The lines in one part of the picture, their boxes as fractions of the whole picture (Vision: origin bottom-left).
func read(_ part: CGRect) throws -> [(text: String, box: CGRect)] {
    guard let piece = cg.cropping(to: part) else { return [] }
    let request = VNRecognizeTextRequest()
    request.recognitionLevel = .accurate
    request.usesLanguageCorrection = true
    try VNImageRequestHandler(cgImage: piece, options: [:]).perform([request])
    let w = CGFloat(cg.width), h = CGFloat(cg.height)
    return (request.results ?? []).compactMap { o in
        guard let t = o.topCandidates(1).first else { return nil }
        let b = o.boundingBox
        return (t.string, CGRect(x: (part.minX + b.minX * part.width) / w, y: (h - part.maxY + b.minY * part.height) / h,
                                 width: b.width * part.width / w, height: b.height * part.height / h))
    }
}
// A whole screen at once loses its small text (menus, a line in a document), so a big picture is read again in four
// overlapping quarters. The widest reading of a line wins, so a line cut at a seam does not show up twice.
let whole = CGRect(x: 0, y: 0, width: cg.width, height: cg.height)
var found = try read(whole)
if cg.width >= 1200 {
    let w = whole.width / 2, h = whole.height / 2, lap: CGFloat = 60
    for (x, y) in [(0, 0), (w, 0), (0, h), (w, h)] {
        found += try read(CGRect(x: x, y: y, width: w, height: h).insetBy(dx: -lap, dy: -lap).intersection(whole).integral)
    }
}
var lines: [(text: String, box: CGRect)] = []
for f in found.sorted(by: { $0.box.width > $1.box.width })
where !lines.contains(where: { $0.box.contains(CGPoint(x: f.box.midX, y: f.box.midY)) }) { lines.append(f) }
lines.sort { $0.box.midY > $1.box.midY }
if boxes {
    let size = NSScreen.main?.frame.size ?? .zero
    print("SCREEN\t\(size.width)\t\(size.height)")
}
for l in lines {
    if boxes {
        print("\(l.box.minX)\t\(1 - l.box.maxY)\t\(l.box.width)\t\(l.box.height)\t\(l.text)")
    } else {
        print(l.text)
    }
}
