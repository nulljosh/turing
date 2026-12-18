#!/bin/bash
# Pictures of the Mac app's screens, light and dark, with a scripted stand-in for her models: scripts/mac-shots.sh <out folder>
# Only for a Mac nobody is using (GitHub's runner): it opens the app in front, changes the system theme and clears ~/.samantha/chat.json.
set -u
[ -n "${CI:-}" ] || { echo "this takes over the screen; it only runs on GitHub"; exit 1; }
cd "$(dirname "$0")/.." && mkdir -p "$1" && OUT=$(cd "$1" && pwd)
APP=gui/build/Samantha.app; PLIST=$APP/Contents/Info.plist; FAIL=0
plutil -replace PythonPath -string "$(command -v python3)" "$PLIST"
plutil -replace ChatPipePath -string "$PWD/tests/mock_pipe.py" "$PLIST"
codesign --force --sign - "$APP" 2>/dev/null
cat > "$RUNNER_TEMP/win.swift" <<'S'
import CoreGraphics
let all = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
for w in all where w["kCGWindowOwnerName"] as? String == "Samantha" && w["kCGWindowLayer"] as? Int == 0 { print(w["kCGWindowNumber"] as? Int ?? 0) }
S
swiftc -O "$RUNNER_TEMP/win.swift" -o "$RUNNER_TEMP/win" || exit 1
shot() {
  local name=$1 wait=$2; shift 2
  rm -rf ~/.samantha/chat.json
  "$APP/Contents/MacOS/SamanthaGUI" "$@" > "$OUT/$name.log" 2>&1 & local pid=$!
  sleep 3; osascript -e 'tell application "System Events" to set frontmost of (first process whose unix id is '$pid') to true' 2>/dev/null
  sleep "$wait"; local id; id=$("$RUNNER_TEMP/win" | head -1)
  if [ -n "$id" ] && screencapture -x -l"$id" "$OUT/mac-$name-$T.png"; then echo "QA PASS $name $T"; else echo "QA FAIL $name $T: no window"; FAIL=1; fi
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
}
for T in light dark; do
  [ $T = dark ] && defaults write -g AppleInterfaceStyle Dark || defaults delete -g AppleInterfaceStyle 2>/dev/null
  DAY="$(date +%Y)-$(date +%-m)-$(date +%-d)"; defaults write com.heyitsmejosh.samantha.gui briefDay "$DAY"
  shot home 2
  shot chat 11 --demo "what time is it in tokyo|find my lease|how many days until christmas"
  shot code 5 --demo "write a python function that checks for a palindrome"
  shot confirm 5 --demo "remind me to call dad at 5pm"
  shot working 4 --demo "take it slow"
done
exit $FAIL
