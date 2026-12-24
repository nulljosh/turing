// Her hands in one Mac app, through the accessibility tree and nothing else to install (tools_gui.py still uses cliclick
// for clicks on bare screen text). app/app_hands.py is the only caller. Needs Accessibility allowed for whatever runs it.
// Usage: hands <app> list                 "HANDS", then "n<TAB>kind<TAB>hint<TAB>label" for everything usable, menus included
//        hands <app> press <n> <label>    press number n, only if it still has that label
//        hands <app> focus <n> <label>    put the cursor in a field
//        hands <app> type <text>          type into whatever has focus, never into a password field
//        hands <app> key <name>           return, tab, escape, space, delete, up, down, left, right, pageup, pagedown, home, end
//        hands <app> text                 the words the window shows
// Prints OK, or one line that starts with NO and a reason.
import AppKit
import ApplicationServices

let args = CommandLine.arguments
func no(_ why: String) -> Never { print("NO \(why)"); exit(0) }
func attr(_ e: AXUIElement, _ name: String) -> AnyObject? {
    var v: AnyObject?
    return AXUIElementCopyAttributeValue(e, name as CFString, &v) == .success ? v : nil
}
func flat(_ s: String) -> String { String(s.split(whereSeparator: \.isWhitespace).joined(separator: " ").prefix(160)) }

guard args.count > 2 else { no("usage") }
guard AXIsProcessTrusted() else { no("access") }
let wanted = args[1].lowercased()
guard let app = NSWorkspace.shared.runningApplications.first(where: { $0.activationPolicy == .regular && $0.localizedName?.lowercased() == wanted })
else { no("closed") }
let root = AXUIElementCreateApplication(app.processIdentifier)

struct Item { let e: AXUIElement; let kind: String; let hint: String; let label: String }
var items: [Item] = [], lines: [String] = [], seen = 0

func label(_ e: AXUIElement, _ role: String) -> String {
    for a in [kAXTitleAttribute, kAXDescriptionAttribute, "AXPlaceholderValue", kAXHelpAttribute] {
        if let s = attr(e, a) as? String, !s.isEmpty { return flat(s) }
    }
    if let t = attr(e, kAXTitleUIElementAttribute), CFGetTypeID(t) == AXUIElementGetTypeID() {
        let x = t as! AXUIElement
        if let s = (attr(x, kAXValueAttribute) as? String) ?? (attr(x, kAXTitleAttribute) as? String), !s.isEmpty { return flat(s) }
    }
    if ["AXStaticText", "AXPopUpButton"].contains(role), let s = attr(e, kAXValueAttribute) as? String { return flat(s) }
    if ["AXRow", "AXCell"].contains(role) {  // a row is called by the first words inside it
        var queue = [e], n = 0
        while !queue.isEmpty && n < 40 {
            let x = queue.removeFirst(); n += 1
            if let s = attr(x, kAXValueAttribute) as? String, !s.isEmpty { return flat(s) }
            queue += (attr(x, kAXChildrenAttribute) as? [AXUIElement]) ?? []
        }
    }
    return ""
}
let kinds = ["AXButton": "button", "AXMenuButton": "button", "AXMenuItem": "menu", "AXMenuBarItem": "menu", "AXLink": "link", "AXCheckBox": "tick",
             "AXRadioButton": "tick", "AXPopUpButton": "button", "AXTextField": "field", "AXTextArea": "field", "AXSearchField": "field",
             "AXComboBox": "field", "AXRow": "button", "AXCell": "button", "AXTab": "button", "AXDisclosureTriangle": "button"]

func walk(_ e: AXUIElement, _ depth: Int) {
    if depth > 30 || seen > 4000 { return }
    seen += 1
    let role = attr(e, kAXRoleAttribute) as? String ?? "", sub = attr(e, kAXSubroleAttribute) as? String ?? ""
    if role == "AXMenuBarItem", let t = attr(e, kAXTitleAttribute) as? String, t == "Apple" { return }  // shut down and log out live there
    if ["AXStaticText", "AXTextArea", "AXTextField"].contains(role), sub != "AXSecureTextField", let s = attr(e, kAXValueAttribute) as? String, !s.isEmpty { lines.append(s) }
    if let kind = kinds[role], attr(e, kAXEnabledAttribute) as? Bool ?? true {
        let hint = sub == "AXSecureTextField" ? "password" : sub == "AXSearchField" || role == "AXSearchField" ? "search" : role.lowercased()
        items.append(Item(e: e, kind: kind, hint: hint, label: label(e, role)))
    }
    for child in (attr(e, kAXChildrenAttribute) as? [AXUIElement]) ?? [] { walk(child, depth + 1) }
}

func key(_ code: CGKeyCode) {
    for down in [true, false] { CGEvent(keyboardEventSource: nil, virtualKey: code, keyDown: down)?.post(tap: .cghidEventTap); usleep(12_000) }
}
func inFront() {
    app.activate(options: [.activateIgnoringOtherApps])
    for _ in 0..<40 where NSWorkspace.shared.frontmostApplication?.processIdentifier != app.processIdentifier { usleep(50_000) }
    guard NSWorkspace.shared.frontmostApplication?.processIdentifier == app.processIdentifier else { no("front") }  // never type into someone else's window
}

switch args[2] {
case "list":
    walk(root, 0)
    print("HANDS")
    for (n, i) in items.enumerated() { print("\(n)\t\(i.kind)\t\(i.hint)\t\(i.label)") }
case "text":
    if let w = attr(root, kAXFocusedWindowAttribute) ?? attr(root, kAXMainWindowAttribute) { walk(w as! AXUIElement, 0) }
    print("HANDS"); print(lines.joined(separator: "\n"))
case "press", "focus":
    guard args.count > 4, let n = Int(args[3]) else { no("usage") }
    walk(root, 0)
    // the window may have redrawn since the list: the same label nearby counts, a different one never does
    guard let i = items.indices.contains(n) && items[n].label == args[4] ? items[n] : items.first(where: { $0.label == args[4] }) else { no("gone") }
    inFront()
    if args[2] == "focus" {
        guard AXUIElementSetAttributeValue(i.e, kAXFocusedAttribute as CFString, kCFBooleanTrue) == .success else { no("focus") }
    } else if AXUIElementPerformAction(i.e, kAXPressAction as CFString) != .success {
        // rows and cells have no press: select them, else click the middle
        if i.hint == "axrow", AXUIElementSetAttributeValue(i.e, kAXSelectedAttribute as CFString, kCFBooleanTrue) == .success { break }
        var p = CGPoint.zero, s = CGSize.zero
        guard let pv = attr(i.e, kAXPositionAttribute), let sv = attr(i.e, kAXSizeAttribute), AXValueGetValue(pv as! AXValue, .cgPoint, &p),
              AXValueGetValue(sv as! AXValue, .cgSize, &s), s.width > 0 else { no("press") }
        let at = CGPoint(x: p.x + s.width / 2, y: p.y + s.height / 2)
        for t in [CGEventType.leftMouseDown, .leftMouseUp] { CGEvent(mouseEventSource: nil, mouseType: t, mouseCursorPosition: at, mouseButton: .left)?.post(tap: .cghidEventTap); usleep(20_000) }
    }
    print("OK")
case "type":
    guard args.count > 3 else { no("usage") }
    inFront()
    if let f = attr(root, kAXFocusedUIElementAttribute), attr(f as! AXUIElement, kAXSubroleAttribute) as? String == "AXSecureTextField" { no("password") }
    for ch in args[3] {
        if ch == "\n" { key(36); continue }
        let u = Array(String(ch).utf16)
        for down in [true, false] {
            let ev = CGEvent(keyboardEventSource: nil, virtualKey: 0, keyDown: down)
            ev?.keyboardSetUnicodeString(stringLength: u.count, unicodeString: u); ev?.post(tap: .cghidEventTap)
        }
        usleep(8_000)
    }
    print("OK")
case "key":
    let codes: [String: CGKeyCode] = ["return": 36, "enter": 36, "tab": 48, "escape": 53, "esc": 53, "space": 49, "delete": 51, "backspace": 51, "up": 126, "down": 125,
                                      "left": 123, "right": 124, "pageup": 116, "pagedown": 121, "home": 115, "end": 119]
    guard args.count > 3, let c = codes[args[3]] else { no("usage") }
    inFront(); key(c); print("OK")
default: no("usage")
}
