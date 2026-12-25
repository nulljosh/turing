#!/bin/sh
# Builds build/Samantha.app. PythonPath and ChatPipePath point at this repo's own venv and app/chat_pipe.py,
# so the app drives the exact same answer chain as the terminal, one process, kept warm for the whole session.
set -e
cd "$(dirname "$0")"
APP=build/Samantha.app
rm -rf "$APP" && mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"
# the Turing machine as an Icon Composer icon (Samantha.icon); actool also writes the .icns older macOS reads
# actool wants absolute output paths: with relative ones it writes nothing and says nothing (the dist app shipped without an icon until 2026-10-11)
xcrun actool "$PWD/Samantha.icon" --compile "$PWD/$APP/Contents/Resources" --app-icon Samantha --platform macosx --target-device mac \
  --minimum-deployment-target 13.0 --output-partial-info-plist "$PWD/$APP/Contents/Resources/icon.plist" >/dev/null 2>&1 || true
# Xcode 15 (macOS 13) can't compile an Icon Composer .icon: build the .icns from the brand kit's 1024 master instead.
# The master is already on Apple's grid (an 824 px tile with its shadow on a clear 1024 canvas), so no padding here.
if [ ! -f "$APP/Contents/Resources/Samantha.icns" ]; then
  TMP=$(mktemp -d) && SET=$TMP/Samantha.iconset && mkdir -p "$SET"
  for s in 16 32 128 256 512; do
    sips -z $s $s ../brand/icon-1024.png --out "$SET/icon_${s}x${s}.png" >/dev/null
    sips -z $((s * 2)) $((s * 2)) ../brand/icon-1024.png --out "$SET/icon_${s}x${s}@2x.png" >/dev/null
  done
  iconutil -c icns "$SET" -o "$APP/Contents/Resources/Samantha.icns" || echo "no icon: iconutil failed"
fi
[ -f "$APP/Contents/Resources/Samantha.icns" ] || echo "warning: her icon did not compile"
rm -f "$APP/Contents/Resources/icon.plist"
mkdir -p "$APP/Contents/Resources/Fonts" && cp ../web/fonts/*.ttf "$APP/Contents/Resources/Fonts/"
# The target is spelled out: without it swiftc stamps the building Mac's own macOS as the oldest it runs on, and the
# download from 2026-11-26 opened on macOS 27.3 only. ARCHS="arm64 x86_64" builds for both kinds of Mac (the download does).
BINS=""
for A in ${ARCHS:-$(uname -m)}; do
  swiftc -O -parse-as-library -target "$A-apple-macos13.0" SamanthaGUI.swift Highlight.swift Typeface.swift RichText.swift OldScreen.swift Welcome.swift Update.swift -o "build/gui-$A"
  BINS="$BINS build/gui-$A"
done
lipo -create $BINS -output "$APP/Contents/MacOS/SamanthaGUI" && rm -f $BINS
# Her screen, button and PDF readers, compiled: the download has no scripts, and most Macs have no swift (app/mac_helper.py)
mkdir -p "$APP/Contents/Helpers"
for H in ocr ax pdf hands mind; do
  BINS=""
  for A in ${ARCHS:-$(uname -m)}; do swiftc -O -target "$A-apple-macos13.0" "helpers/$H.swift" -o "build/$H-$A"; BINS="$BINS build/$H-$A"; done
  lipo -create $BINS -output "$APP/Contents/Helpers/$H" && rm -f $BINS
  codesign --force --sign - "$APP/Contents/Helpers/$H" >/dev/null 2>&1 || true
done
cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.heyitsmejosh.samantha.gui</string>
<key>CFBundleName</key><string>Samantha</string>
<key>CFBundleExecutable</key><string>SamanthaGUI</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleIconFile</key><string>Samantha</string>
<key>CFBundleIconName</key><string>Samantha</string>
<key>CFBundleShortVersionString</key><string>$(cat ../VERSION)</string>
<key>CFBundleVersion</key><string>$(date +%Y%m%d%H%M%S)</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>PythonPath</key><string>$(cd .. && pwd)/.venv/bin/python</string>
<key>ChatPipePath</key><string>$(cd .. && pwd)/app/chat_pipe.py</string>
</dict></plist>
PLIST
# Sign with the Mac's own developer certificate when there is one: an ad hoc signature changes on every build, so macOS
# asks "access files in your Documents folder?" again after each rebuild. A stable identity means one Allow sticks.
IDENTITY=$(security find-identity -v -p codesigning 2>/dev/null | grep -E '"(Developer ID Application|Apple Development)' | head -1 | sed -E 's/.*"(.*)"/\1/')
codesign --force --sign "${IDENTITY:--}" "$APP" >/dev/null 2>&1 || codesign --force --sign - "$APP" >/dev/null 2>&1 || true
"$APP/Contents/MacOS/SamanthaGUI" --check
echo "built $APP"
