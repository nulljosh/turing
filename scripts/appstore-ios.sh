#!/bin/bash
# Signs the iPhone app that GitHub built (artifact "ios-store" of store.yml) and makes the .ipa to upload:
#   scripts/appstore-ios.sh <Samantha-iPhone-unsigned.zip> [out folder]
# GitHub builds it because the store wants the newest Xcode; the certificates never leave this Mac. It doesn't upload or submit.
set -euo pipefail
KEYS=${KEYS:-$HOME/.appstoreconnect}; ZIP=$1; OUT=$(mkdir -p "${2:-build/appstore}" && cd "${2:-build/appstore}" && pwd)
PROFILE=$KEYS/samantha/IOS.mobileprovision; PASS="$KEYS/ios/dist.p12.pass"
MINI=$KEYS/profiles-mini/com.nulljosh.samantha.IOS.profile   # the Mac Mini has its certificate in the login keychain and a profile to match
WORK=$(mktemp -d); KC="$WORK/sign.keychain-db"; KP=$(uuidgen)
BEFORE=$(security list-keychains -d user | tr -d '" ')
cleanup() { security list-keychains -d user -s $BEFORE; security delete-keychain "$KC" 2>/dev/null || true; rm -rf "${WORK:?}"; }
trap cleanup EXIT

mkdir "$WORK/Payload"; ditto -x -k "$ZIP" "$WORK/Payload"; APP="$WORK/Payload/Samantha.app"
[ "$(defaults read "$APP/Info.plist" CFBundleIdentifier)" = com.nulljosh.samantha ] || { echo "not Samantha"; exit 1; }
VERSION=$(defaults read "$APP/Info.plist" CFBundleShortVersionString)
# ponytail: the watch app stays out of the store until it has its own bundle id, profile and watch pictures there (90034); then sign it here, before the iPhone app
[ ! -d "$APP/Watch" ] || { rm -rf "${APP:?}/Watch"; echo "left out: the watch app"; }
# On macOS 13 a new keychain sometimes can't find Apple's chain, however long you wait, so each one is tried on a small file first
keys() {
  security list-keychains -d user -s $BEFORE; security delete-keychain "$KC" 2>/dev/null || true
  KC="$WORK/sign$(uuidgen).keychain-db"   # a new name each time: a bad one is remembered by its path
  security create-keychain -p "$KP" "$KC"; security unlock-keychain -p "$KP" "$KC"; security set-keychain-settings "$KC"   # stays open during the build
  security import "$KEYS/ios/dist.p12" -k "$KC" -P "$(cat "$PASS")" -T /usr/bin/codesign > /dev/null
  security import "$KEYS/wwdr-g3.cer" -k "$KC" > /dev/null   # Apple's own, which the certificates hang from
  security set-key-partition-list -S apple-tool:,apple: -s -k "$KP" "$KC" > /dev/null
  security list-keychains -d user -s "$KC" $BEFORE
  WHO=$(security find-identity -v -p codesigning "$KC" | awk '/Apple Distribution/ {print $2; exit}')
  [ -n "$WHO" ] || { echo "a signing certificate is missing"; exit 1; }
  cp /bin/ls "$WORK/try"; codesign --force -s "$WHO" "$WORK/try" 2> /dev/null && echo "keychain ready after $n"
}
if [ ! -f "$KEYS/ios/dist.p12" ] && [ -f "$MINI" ]; then
  PROFILE=$MINI; WHO=$(security find-identity -v -p codesigning | awk '/(iPhone|Apple) Distribution/ {print $2; exit}')
  [ -n "$WHO" ] || { echo "a signing certificate is missing"; exit 1; }
else for n in 1 2 3 4 5 6 7 8 9 10; do keys && break; [ $n = 10 ] && { echo "codesign can't use the certificate"; exit 1; }; sleep 15; done; fi   # macOS 13 needs a pause between tries
# Apple wants its own signed copies of the Swift libraries beside the app too, taken before ours replace the signature (90426)
mkdir -p "$WORK/SwiftSupport/iphoneos"; find "$APP/Frameworks" -name "libswift*.dylib" -exec cp {} "$WORK/SwiftSupport/iphoneos/" \; 2> /dev/null || true
SUPPORT=SwiftSupport; [ -n "$(ls "$WORK/SwiftSupport/iphoneos")" ] || SUPPORT=
cp "$PROFILE" "$APP/embedded.mobileprovision"; xattr -cr "$APP"; chmod -R a+rX "$APP"   # the store refuses files only we can read
security cms -D -i "$PROFILE" > "$WORK/p.plist"; plutil -extract Entitlements xml1 -o "$WORK/e.plist" "$WORK/p.plist"
find "$APP" \( -name "*.framework" -o -name "*.dylib" \) -prune -exec codesign --force --timestamp -s "$WHO" {} \;
codesign --force --timestamp --entitlements "$WORK/e.plist" -s "$WHO" "$APP"
codesign --verify --strict "$APP"
(cd "$WORK" && rm -f "$OUT/Samantha-$VERSION.ipa" && zip -qry "$OUT/Samantha-$VERSION.ipa" Payload $SUPPORT)
echo "ready: $OUT/Samantha-$VERSION.ipa"
