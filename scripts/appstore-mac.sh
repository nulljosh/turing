#!/bin/bash
# Signs the Mac App Store app that GitHub built (artifact "mac-store" of store.yml) and makes the .pkg to upload:
#   scripts/appstore-mac.sh <Samantha-Mac-store-unsigned.zip> [out folder]
# GitHub builds it because the store wants the newest Xcode; the certificates never leave this Mac. It doesn't upload or submit.
set -euo pipefail
KEYS=${KEYS:-$HOME/.appstoreconnect}; ZIP=$1; OUT=$(mkdir -p "${2:-build/appstore}" && cd "${2:-build/appstore}" && pwd)
PROFILE=$KEYS/samantha/MAC-distribution.provisionprofile; PASS="$KEYS/ios/dist.p12.pass"
WORK=$(mktemp -d); KC="$WORK/sign.keychain-db"; KP=$(uuidgen)
BEFORE=$(security list-keychains -d user | tr -d '" ')
cleanup() { security list-keychains -d user -s $BEFORE; security delete-keychain "$KC" 2>/dev/null || true; rm -rf "${WORK:?}"; }
trap cleanup EXIT

ditto -x -k "$ZIP" "$WORK"; APP="$WORK/Samantha.app"
[ "$(defaults read "$APP/Contents/Info.plist" CFBundleIdentifier)" = com.nulljosh.samantha ] || { echo "not Samantha"; exit 1; }
VERSION=$(defaults read "$APP/Contents/Info.plist" CFBundleShortVersionString)
# On macOS 13 a new keychain sometimes can't find Apple's chain, however long you wait, so each one is tried on a small file first
keys() {
  security list-keychains -d user -s $BEFORE; security delete-keychain "$KC" 2>/dev/null || true
  KC="$WORK/sign$(uuidgen).keychain-db"   # a new name each time: a bad one is remembered by its path
  security create-keychain -p "$KP" "$KC"; security unlock-keychain -p "$KP" "$KC"; security set-keychain-settings "$KC"   # stays open during the build
  security import "$KEYS/ios/dist.p12" -k "$KC" -P "$(cat "$PASS")" -T /usr/bin/codesign > /dev/null
  security import "$KEYS/temida/installer.p12" -k "$KC" -P "$(cat "$PASS")" -T /usr/bin/productbuild -T /usr/bin/productsign > /dev/null
  security import "$KEYS/wwdr-g3.cer" -k "$KC" > /dev/null   # Apple's own, which the certificates hang from
  security set-key-partition-list -S apple-tool:,apple: -s -k "$KP" "$KC" > /dev/null
  security list-keychains -d user -s "$KC" $BEFORE
  WHO=$(security find-identity -v -p codesigning "$KC" | awk '/Apple Distribution/ {print $2; exit}')
  INST=$(security find-identity -v "$KC" | awk -F'"' '/Mac Developer Installer/ {print $2; exit}')
  [ -n "$WHO" ] && [ -n "$INST" ] || { echo "a signing certificate is missing"; exit 1; }
  cp /bin/ls "$WORK/try"; codesign --force -s "$WHO" "$WORK/try" 2> /dev/null && echo "keychain ready after $n"
}
for n in 1 2 3 4 5 6 7 8 9 10; do keys && break; [ $n = 10 ] && { echo "codesign can't use the certificate"; exit 1; }; sleep 15; done   # macOS 13 needs a pause between tries
cp "$PROFILE" "$APP/Contents/embedded.provisionprofile"; xattr -cr "$APP"; chmod -R a+rX "$APP"   # the store refuses files only we can read
# the store needs the app and team ids in the signature, as the profile has them
security cms -D -i "$PROFILE" > "$WORK/p.plist"; cp "$(dirname "$0")/../ios/App/Samantha.entitlements" "$WORK/e.plist"
TEAM=$(plutil -extract TeamIdentifier.0 raw "$WORK/p.plist")
/usr/libexec/PlistBuddy -c "Add :com.apple.application-identifier string $TEAM.com.nulljosh.samantha" -c "Add :com.apple.developer.team-identifier string $TEAM" "$WORK/e.plist"
find "$APP/Contents" \( -name "*.framework" -o -name "*.dylib" \) -prune -exec codesign --force --timestamp -s "$WHO" {} \;
codesign --force --options runtime --timestamp --entitlements "$WORK/e.plist" -s "$WHO" "$APP"
codesign --verify --strict "$APP"
productbuild --component "$APP" /Applications --sign "$INST" --keychain "$KC" "$OUT/Samantha-$VERSION.pkg" > /dev/null
pkgutil --check-signature "$OUT/Samantha-$VERSION.pkg" | sed -n 2,3p
echo "ready: $OUT/Samantha-$VERSION.pkg"
