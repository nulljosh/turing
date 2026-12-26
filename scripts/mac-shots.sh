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
let box = CommandLine.arguments.contains("--box")  // x,y,w,h of the window, for a recording
let all = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as? [[String: Any]] ?? []
for w in all where w["kCGWindowOwnerName"] as? String == "Samantha" && w["kCGWindowLayer"] as? Int == 0 {
  let b = w["kCGWindowBounds"] as? [String: Double] ?? [:]
  print(box ? ["X", "Y", "Width", "Height"].map { String(Int(b[$0] ?? 0)) }.joined(separator: ",") : String(w["kCGWindowNumber"] as? Int ?? 0))
}
S
swiftc -O "$RUNNER_TEMP/win.swift" -o "$RUNNER_TEMP/win" || exit 1
# past chats for the sidebar, dated by their file names
past() { mkdir -p ~/.samantha/chats; python3 -c 'import json,sys; json.dump(["You: "+sys.argv[1],"Samantha: Done."],open(sys.argv[2],"w"))' "$2" ~/.samantha/chats/"$(date -u -v-"$1"d +%Y-%m-%d)T18-0$1-00Z.json"; }
past 0 "what's 15% of 240"; past 1 "caption talk.mp4"; past 2 "make a logo for a surf school"; past 5 "write a script to today.py"; past 9 "plan a weekend in tofino"
shot() {
  local name=$1 wait=$2; shift 2
  rm -rf ~/.samantha/chat.json
  "$APP/Contents/MacOS/SamanthaGUI" $([ $T = dark ] && echo "-AppleInterfaceStyle Dark") "$@" > "$OUT/$name.log" 2>&1 & local pid=$!
  sleep 3; osascript -e 'tell application "System Events" to set frontmost of (first process whose unix id is '$pid') to true' 2>/dev/null
  sleep "$wait"; local id; id=$("$RUNNER_TEMP/win" | head -1)
  if [ -n "$id" ] && screencapture -x -o -l"$id" "$OUT/mac-$name-$T.png"; then echo "QA PASS $name $T"; else echo "QA FAIL $name $T: no window"; FAIL=1; fi
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
}
# the recording on the landing page: the same window, answering at a pace a person can follow
film() {
  rm -rf ~/.samantha/chat.json
  "$APP/Contents/MacOS/SamanthaGUI" $([ $T = dark ] && echo "-AppleInterfaceStyle Dark") --film --demo "what time is it in tokyo|plan a weekend in tofino|write a python function that checks for a palindrome|remind me to call dad at 5pm" > "$OUT/film-$T.log" 2>&1 & local pid=$!
  for _ in $(seq 20); do [ -n "$("$RUNNER_TEMP/win")" ] && break; sleep 0.25; done
  osascript -e 'tell application "System Events" to set frontmost of (first process whose unix id is '$pid') to true' 2>/dev/null
  screencapture -v -V 20 -x -R"$("$RUNNER_TEMP/win" --box | head -1)" "$OUT/film-$T.mov"
  if [ -s "$OUT/film-$T.mov" ]; then echo "FILM $T $(stat -f %z "$OUT/film-$T.mov") bytes"; else echo "FILM $T: nothing recorded"; fi
  kill $pid 2>/dev/null; wait $pid 2>/dev/null
  # the same recording as a grey GIF, the size the landing page shows it: look at it, then save it as web/reel/on-mac.gif
  [ -s "$OUT/film-$T.mov" ] || return 0
  command -v ffmpeg >/dev/null || HOMEBREW_NO_AUTO_UPDATE=1 brew install ffmpeg >/dev/null 2>&1
  ffmpeg -v error -y -i "$OUT/film-$T.mov" -vf "fps=10,scale=1000:-1:flags=lanczos,format=gray,split[a][b];[a]palettegen[p];[b][p]paletteuse=dither=none" "$OUT/on-mac-$T.gif" || echo "FILM $T: no gif"
}
for T in light dark; do
  osascript -e "tell application \"System Events\" to tell appearance preferences to set dark mode to $([ $T = dark ] && echo true || echo false)"
  DAY="$(date +%Y)-$(date +%-m)-$(date +%-d)"; defaults write com.heyitsmejosh.samantha.gui briefDay "$DAY"
  shot home 2
  shot chat 11 --demo "what time is it in tokyo|find my lease|how many days until christmas"
  shot rich 5 --demo "plan a weekend in tofino"
  shot code 5 --demo "write a python function that checks for a palindrome"
  shot confirm 5 --demo "remind me to call dad at 5pm"
  shot working 4 --demo "take it slow"
  MOCK_SETUP=1 shot setup 6 --demo "what time is it in tokyo|+how many days until christmas|!find my lease"
  shot pair 3 --pair
  shot welcome 3 -welcomed NO
  film
done
# Control-Option-Space from another app brings her to the front, and again puts her away
front() { osascript -e 'tell application "System Events" to get unix id of first process whose frontmost is true'; }
press() { osascript -e 'tell application "System Events" to key code 49 using {control down, option down}'; }
# who is in front once that is ("is") or is not ("not") the app, given ten seconds: a busy runner is slow to switch
# put away is hidden, or behind another app: with nothing else open, System Events can go on naming a hidden app as the front one
gone() { [ "$(front)" != "$PID" ] || [ "$(osascript -e "tell application \"System Events\" to get visible of first process whose unix id is $PID")" = false ]; }
away() { for _ in $(seq 20); do gone && { echo away; return; }; sleep 0.5; done; echo "still in front"; }
settle() { local f; for _ in $(seq 20); do f=$(front); if [ "$f" = "$PID" ]; then [ "$1" = is ] && break; else [ "$1" = not ] && break; fi; sleep 0.5; done; echo "$f"; }
"$APP/Contents/MacOS/SamanthaGUI" --trace > "$OUT/hotkey.log" 2>&1 & PID=$!
sleep 6; osascript -e 'tell application "Finder" to activate'; BEFORE=$(settle not); H=PASS
for N in 1 2 3 4 5; do  # five times over: a press that only sometimes works is a bug
  press; SHOWN=$(settle is); sleep 1; press; AWAY=$(away); sleep 1
  if [ "$BEFORE" = $PID ] || [ "$SHOWN" != $PID ] || [ "$AWAY" != away ]; then H=FAIL; echo "round $N: app $PID, in front before $BEFORE, after $SHOWN, after again $AWAY"; fi
done
echo "QA $H hotkey"; grep '^press' "$OUT/hotkey.log"; [ $H = PASS ] || FAIL=1
kill $PID 2>/dev/null
exit $FAIL
