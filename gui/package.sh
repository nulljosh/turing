#!/bin/sh
# Packages the distributable Samantha.app: builds the app, bundles a self-contained copy of her
# code plus a first-run launcher (launcher.sh) that creates her own Python env in Application
# Support on first open, signs it, has Apple notarize it, staples the ticket and zips it.
#
# Unlike gui/build.sh (a dev build wired straight to this checkout's own .venv, for fast local
# iteration), this is what a stranger downloads: no path on their Mac points back at your repo.
#
# Usage: ./gui/package.sh, or GUI_APP=<path to the Samantha.app GitHub built> ./gui/package.sh
# Output: gui/dist/Samantha.app and gui/dist/SamanthaGUI.zip, both signed and notarized
set -e
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
DEV_APP=build/Samantha.app
DIST=dist
APP="$DIST/Samantha.app"
ZIP="$DIST/SamanthaGUI.zip"

rm -rf "$DIST"
mkdir -p "$DIST"

# GUI_APP is the app GitHub built (apps.yml, artifact "mac-app": Xcode 26, so it has the Liquid Glass icon and look).
# Without it the binary is built here. Either way --check must pass on this Mac, and it must open on macOS 13.
if [ -n "$GUI_APP" ]; then DEV_APP=$GUI_APP; "$DEV_APP/Contents/MacOS/SamanthaGUI" --check; else ARCHS="arm64 x86_64" ./build.sh; fi
BIN="$DEV_APP/Contents/MacOS/SamanthaGUI"
[ "$(otool -arch all -l "$BIN" | grep -c 'minos 13\.0')" = 2 ] || { echo "error: it must open on macOS 13, on Apple silicon and on Intel"; exit 1; }
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/app"
cp "$DEV_APP/Contents/MacOS/SamanthaGUI" "$APP/Contents/MacOS/SamanthaGUI"

# Bundle app code and its public resources in the same layout as the checkout.
# Private data, training adapters, and caches are never included. The one exception is her coder's LoRA
# (11.0 bar 1): when models/samantha-coder is made for the base the app fetches it ships, and app/coder_fetch.py fetches its base on first need.
mkdir -p "$APP/Contents/Resources/app/app" "$APP/Contents/Resources/app/docs"
cp "$ROOT"/app/*.py "$APP/Contents/Resources/app/app/"
if python3 -c "import sys; sys.path.insert(0, '$ROOT/app'); import coder_fetch; sys.exit(not coder_fetch.have_adapter())"; then
  mkdir -p "$APP/Contents/Resources/app/models/samantha-coder" && cp "$ROOT/models/samantha-coder/"adapter*.* "$APP/Contents/Resources/app/models/samantha-coder/"
else
  echo "no coder in models/samantha-coder for the base app/coder_fetch.py fetches: packaging without one"
fi
for H in ocr ax pdf hands mind; do  # without them she can't read the screen, a button or a PDF, or ask Apple's model; codesign --deep signs this folder
  [ -x "$DEV_APP/Contents/Helpers/$H" ] || { echo "error: $DEV_APP has no Helpers/$H, build it with gui/build.sh" >&2; exit 1; }
done
mkdir -p "$APP/Contents/Helpers" && cp "$DEV_APP"/Contents/Helpers/* "$APP/Contents/Helpers/"
cp "$ROOT/requirements.txt" "$ROOT/VERSION" "$APP/Contents/Resources/app/"
cp "$ROOT/docs/FAQ.md" "$APP/Contents/Resources/app/docs/"
cp launcher.sh "$APP/Contents/Resources/launcher.sh"
mkdir -p "$APP/Contents/Resources/Fonts" && cp "$DEV_APP"/Contents/Resources/Fonts/*.ttf "$APP/Contents/Resources/Fonts/"
# her icon, compiled by build.sh from Samantha.icon (Assets.car for the Liquid Glass icon, the .icns for older macOS)
# Assets.car exists only where actool compiled the .icon (Xcode 26); the .icns is always there
for f in Assets.car Samantha.icns; do [ -f "$DEV_APP/Contents/Resources/$f" ] && cp "$DEV_APP/Contents/Resources/$f" "$APP/Contents/Resources/"; done
[ -f "$APP/Contents/Resources/Samantha.icns" ] || echo "warning: packaging without her icon"
chmod +x "$APP/Contents/Resources/launcher.sh"

cat > "$APP/Contents/Info.plist" <<PLIST
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>com.heyitsmejosh.samantha.gui</string>
<key>CFBundleName</key><string>Samantha</string>
<key>CFBundleIconName</key><string>Samantha</string>
<key>CFBundleIconFile</key><string>Samantha</string>
<key>CFBundleExecutable</key><string>SamanthaGUI</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>$(cat "$ROOT/VERSION" 2>/dev/null || echo 1.0)</string>
<key>LSMinimumSystemVersion</key><string>13.0</string>
<key>LauncherScript</key><string>launcher.sh</string>
</dict></plist>
PLIST

# Developer ID is the only signature Gatekeeper runs for a stranger. The certificate is in the login keychain, or a file
# (devid.p12 and devid.p12.pass in ~/.appstoreconnect/devid) used from a throwaway keychain that is gone when this ends.
find_id() { security find-identity -v -p codesigning "$@" | awk '/Developer ID Application/ {print $2; exit}'; }
ID=$(find_id)
CERT=$HOME/.appstoreconnect/devid
if [ -z "$ID" ] && [ -f "$CERT/devid.p12" ]; then
  WORK=$(mktemp -d); KC=""; KP=$(uuidgen)
  BEFORE=$(security list-keychains -d user | tr -d '" ')
  # shellcheck disable=SC2086 # one path per word
  cleanup() { security list-keychains -d user -s $BEFORE; [ -z "$KC" ] || security delete-keychain "$KC" 2>/dev/null || true; rm -rf "${WORK:?}"; }
  trap cleanup EXIT; trap 'exit 130' INT TERM
  # On macOS 13 more than half of new keychains can't find Apple's chain, and a bad one stays bad. So check the
  # certificate, try each keychain on a small file, and give macOS a moment before making another (jmux's recipe).
  n=0
  until [ -n "$ID" ] && cp /bin/ls "$WORK/try" && codesign --force -s "$ID" "$WORK/try" 2>/dev/null; do
    n=$((n + 1)); [ $n -le 15 ] || { echo "error: codesign can't use the certificate in $CERT" >&2; exit 1; }
    [ $n = 1 ] || sleep 15
    security list-keychains -d user -s $BEFORE; [ -z "$KC" ] || security delete-keychain "$KC" 2>/dev/null || true
    KC="$WORK/sign$n.keychain-db"
    security create-keychain -p "$KP" "$KC"; security unlock-keychain -p "$KP" "$KC"; security set-keychain-settings "$KC"
    security import "$CERT/devid.p12" -k "$KC" -P "$(cat "$CERT/devid.p12.pass")" -T /usr/bin/codesign >/dev/null
    security set-key-partition-list -S apple-tool:,apple: -s -k "$KP" "$KC" >/dev/null
    security list-keychains -d user -s "$KC" $BEFORE
    [ ! -f "$CERT/g2.pem" ] || security verify-cert -c "$CERT/devid.pem" -c "$CERT/g2.pem" -p codeSign >/dev/null 2>&1 || true
    ID=$(find_id "$KC")
  done
fi
[ -n "$ID" ] || { echo "error: no Developer ID Application certificate" >&2; exit 1; }

codesign --force --deep --options runtime --timestamp --sign "$ID" "$APP"
codesign --verify --deep --strict "$APP"
ditto -c -k --keepParent "$APP" "$ZIP"
# Apple checks it: with a stored notarytool profile, or the App Store Connect key `asc` is signed in with
if xcrun notarytool history --keychain-profile samantha-notary >/dev/null 2>&1; then
  xcrun notarytool submit "$ZIP" --keychain-profile samantha-notary --wait
else
  asc notarization submit --file "$ZIP" --wait
fi
xcrun stapler staple "$APP"
rm -f "$ZIP"; ditto -c -k --keepParent "$APP" "$ZIP"
spctl -a -vv -t exec "$APP"
cp "$ROOT/VERSION" "$DIST/version.txt"
echo "ready: $ZIP"
echo "publish, the zip first (an app that sees the new version fetches it at once; gui/Update.swift):"
echo "  gh release upload mac-app gui/dist/SamanthaGUI.zip --clobber && gh release upload mac-app gui/dist/version.txt --clobber"
