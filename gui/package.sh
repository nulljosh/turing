#!/bin/sh
# Packages the distributable Samantha.app: builds the app, bundles a self-contained copy of her
# code plus a first-run launcher (launcher.sh) that creates her own Python env in Application
# Support on first open, signs it, then zips and (when a notary keychain profile exists) submits
# it for notarization and staples the ticket.
#
# Unlike gui/build.sh (a dev build wired straight to this checkout's own .venv, for fast local
# iteration), this is what a stranger downloads: no path on their Mac points back at your repo.
#
# Usage: ./gui/package.sh
# Output: gui/dist/Samantha.app (signed) and gui/dist/SamanthaGUI.zip (signed, notarized if possible)
set -e
cd "$(dirname "$0")"
ROOT="$(cd .. && pwd)"
DEV_APP=build/Samantha.app
DIST=dist
APP="$DIST/Samantha.app"
ZIP="$DIST/SamanthaGUI.zip"

rm -rf "$DIST"
mkdir -p "$DIST"

# Build the binary the usual way first (also proves --check still passes), then repackage it with
# its own Info.plist and its own copy of the source, instead of the dev build's checkout paths.
./build.sh
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources/app"
cp "$DEV_APP/Contents/MacOS/SamanthaGUI" "$APP/Contents/MacOS/SamanthaGUI"

# Bundle app code and its public resources in the same layout as the checkout.
# Private data, training adapters, and caches are never included. The one exception is her coder's GGUF LoRA
# (11.0 bar 1): when models/samantha-coder-lora.gguf exists it ships, and app/coder_fetch.py fetches its base on first need.
mkdir -p "$APP/Contents/Resources/app/app" "$APP/Contents/Resources/app/docs"
cp "$ROOT"/app/*.py "$APP/Contents/Resources/app/app/"
if [ -f "$ROOT/models/samantha-coder-lora.gguf" ]; then
  mkdir -p "$APP/Contents/Resources/app/models" && cp "$ROOT/models/samantha-coder-lora.gguf" "$APP/Contents/Resources/app/models/"
fi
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

# Prefer a real Developer ID Application identity (the only one Gatekeeper will run for a stranger
# with no dev tools installed). Fall back to Apple Development only so this script still produces
# something to inspect locally; that build will NOT open on another Mac without Gatekeeper trouble.
IDENTITY=$(security find-identity -v -p codesigning 2>/dev/null | grep '"Developer ID Application' | head -1 | sed -E 's/.*"(.*)"/\1/')
FALLBACK=0
if [ -z "$IDENTITY" ]; then
    IDENTITY=$(security find-identity -v -p codesigning 2>/dev/null | grep '"Apple Development' | head -1 | sed -E 's/.*"(.*)"/\1/')
    FALLBACK=1
fi
[ -n "$IDENTITY" ] || { echo "no codesigning identity found (security find-identity -v -p codesigning)"; exit 1; }
if [ "$FALLBACK" -eq 1 ]; then
    echo "WARNING: no Developer ID Application identity on this Mac, signing with Apple Development instead: $IDENTITY"
    echo "WARNING: this will not pass Gatekeeper for a stranger. Get a Developer ID Application certificate to ship for real."
fi

codesign --force --deep --options runtime --timestamp --sign "$IDENTITY" "$APP"
codesign --verify --deep --strict "$APP"
echo "signed $APP with: $IDENTITY"

ditto -c -k --keepParent "$APP" "$ZIP"
echo "packaged $ZIP"

# A notarytool keychain profile is stored once, by hand, with `xcrun notarytool store-credentials`;
# there is no API to list profile names, so try the one this project uses before giving up.
PROFILE="samantha-notary"
if xcrun notarytool history --keychain-profile "$PROFILE" >/dev/null 2>&1; then
    xcrun notarytool submit "$ZIP" --keychain-profile "$PROFILE" --wait
    xcrun stapler staple "$APP"
    rm -f "$ZIP"
    ditto -c -k --keepParent "$APP" "$ZIP"
    echo "notarized and stapled $ZIP"
else
    cat <<EOF
No notarytool keychain profile named "$PROFILE" found, so notarization did not run.
Stopping at the signed zip: $ZIP

Joshua, run this once on this Mac to store a profile (an app-specific password from
appleid.apple.com, not your regular Apple ID password):

  xcrun notarytool store-credentials $PROFILE --apple-id <your Apple ID email> --team-id <your Team ID> --password <app-specific password>

Then re-run ./gui/package.sh and it will notarize and staple automatically.
EOF
fi
