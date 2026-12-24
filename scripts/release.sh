#!/bin/sh
# Cut a release: run the checks, bump the version, tag, push, publish on GitHub, deploy the site.
# Usage: ./scripts/release.sh 0.8.0 "what shipped, one line"
# Patch for a fix, minor for a new ability, major when she changes shape.
set -e
cd "$(dirname "$0")/.."
V="$1"; NOTE="$2"
[ -n "$V" ] && [ -n "$NOTE" ] || { echo 'usage: ./scripts/release.sh X.Y.Z "what shipped"'; exit 2; }
echo "$V" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || { echo "version must look like 1.2.3"; exit 2; }
git rev-parse "v$V" >/dev/null 2>&1 && { echo "v$V already exists"; exit 1; }

# Her mark is no longer redrawn here: that asked the website's image model, and she never calls the website.

# training/scratch/ holds a weights file git always calls changed. Everything else must be committed.
[ -z "$(git status --porcelain | grep -v ' training/scratch/')" ] || { echo "commit your work first"; exit 1; }

# Never release on top of a red build. v0.9.0 shipped over five failing runs because nothing looked.
CI=$(gh run list --workflow test.yml --branch main -L 1 --json status,conclusion -q '.[0] | .status + " " + (.conclusion // "")')
case "$CI" in
  "completed success") ;;
  completed*) echo "CI is red on main ($CI). Fix it first."; exit 1 ;;
  *) echo "CI is still running on main. Wait for it, then release."; exit 1 ;;
esac
# The live site check tests what is deployed, so the site has to go out before it runs:
# quick checks, deploy, give the edge cache half a minute, then the full gate against the live page.
./gate.sh
npx wrangler deploy 2>&1 | tail -1
sleep 35
./gate.sh --full

echo "$V" > VERSION
python3 app/tools_badge.py --version "$V"
python3 scripts/stats.py >/dev/null
git add VERSION web/stats.json web/badge.svg web/badge-preview.png
git commit -qm "Release v$V: $NOTE"
git tag -a "v$V" -m "$NOTE"
git push -q --follow-tags
gh release create "v$V" --title "v$V" --notes "$NOTE" --generate-notes
# Attach the signed, downloadable app if one was built (./gui/package.sh); no zip, no upload, release
# still ships without it, notarization does not run in CI so this only ever fires from the Mac.
[ -f gui/dist/SamanthaGUI.zip ] && gh release upload "v$V" gui/dist/SamanthaGUI.zip
npx wrangler deploy 2>&1 | tail -1
echo "released v$V"
