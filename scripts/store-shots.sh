#!/bin/bash
# Pictures of the Mac App Store app, light and dark: scripts/store-shots.sh <Samantha.app> <out folder>
# A debug build, so --mock gives it an empty chat list and --ask sends the questions. Her exact tools answer, as they do in the store build.
# Only for a Mac nobody is using (GitHub's runner): it opens the app in front.
set -u
[ -n "${CI:-}" ] || { echo "this takes over the screen; it only runs on GitHub"; exit 1; }
APP=$1; mkdir -p "$2"; OUT=$(cd "$2" && pwd); FAIL=0
cat > "$RUNNER_TEMP/win.swift" <<'S'
import CoreGraphics
import Foundation
// the biggest window of one process: a menu or a tooltip is a window too
let pid = Int(CommandLine.arguments[1]) ?? 0
let all = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
func area(_ w: [String: Any]) -> Double { let b = w["kCGWindowBounds"] as? [String: Double] ?? [:]; return (b["Width"] ?? 0) * (b["Height"] ?? 0) }
if let w = all.filter({ $0["kCGWindowOwnerPID"] as? Int == pid && $0["kCGWindowLayer"] as? Int == 0 }).max(by: { area($0) < area($1) }) { print(w["kCGWindowNumber"] as? Int ?? 0) }
S
swiftc -O "$RUNNER_TEMP/win.swift" -o "$RUNNER_TEMP/win" || exit 1
shot() {
  local name=$1 wait=$2; shift 2
  # --mock goes last: AppKit pairs every option with the word after it, and a word left over is a file to open, so no window comes
  "$APP/Contents/MacOS/Samantha" -ApplePersistenceIgnoreState YES "$@" $MOCK > "$OUT/$name-$T.log" 2>&1 & local pid=$!
  sleep 4; osascript -e 'tell application "System Events" to set frontmost of (first process whose unix id is '$pid') to true' 2>/dev/null
  sleep "$wait"
  [ -z "${KEYS:-}" ] || { osascript -e "$KEYS"; sleep 3; }
  local id; id=$("$RUNNER_TEMP/win" $pid)
  if [ -n "$id" ] && screencapture -x -o -l"$id" "$OUT/$name-$T.png"; then echo "QA PASS $name $T"; else echo "QA FAIL $name $T: no window"; tail -5 "$OUT/$name-$T.log"; FAIL=1; fi
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
}
MOCK=--mock
CHATS="how many days until christmas|+flip 3 coins|+convert 72 f to c|+what time is it in tokyo|what's 15% of 240|convert 5 miles to km|how many days until christmas"
for T in light dark; do
  osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $([ $T = dark ] && echo true || echo false)"; sleep 1
  MOCK='' shot plain 2   # opened as a person opens it: the first window has to be there
  shot home 2
  shot chat 14 --ask "$CHATS"
  KEYS='tell application "System Events" to keystroke "," using command down' shot settings 1
done
exit $FAIL
