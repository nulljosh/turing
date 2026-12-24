#!/bin/sh
# Points `brew install nulljosh/tap/turing` at the version in VERSION. Run after GitHub has cut that release, like
# scripts/hf_publish.sh. The tap then installs it on a clean Mac and a clean Linux and tests it; this waits for the answer.
set -e
cd "$(dirname "$0")/.."
V="$(cat VERSION)"; TAP=nulljosh/homebrew-tap
URL="https://github.com/nulljosh/turing/archive/refs/tags/v$V.tar.gz"
T="$(mktemp -d)"; trap 'rm -rf "${T:?}"' EXIT
curl -fsSL -o "$T/src.tar.gz" "$URL" || { echo "v$V is not released yet"; exit 1; }
SHA="$(shasum -a 256 "$T/src.tar.gz" | cut -d' ' -f1)"
git clone -q --depth 1 "https://github.com/$TAP" "$T/tap"
sed -i.old -e "s|^  url \"https://github.com/nulljosh/turing/archive.*|  url \"$URL\"|" -e "1,/^  sha256/s|^  sha256 .*|  sha256 \"$SHA\"|" "$T/tap/Formula/turing.rb"
rm "$T/tap/Formula/turing.rb.old"
grep -q "v$V.tar.gz" "$T/tap/Formula/turing.rb" && grep -q "$SHA" "$T/tap/Formula/turing.rb"
git -C "$T/tap" -c user.name="$(git config user.name)" -c user.email="$(git config user.email)" commit -qam "turing $V" || { echo "Homebrew already has v$V"; exit 0; }
git -C "$T/tap" push -q origin HEAD:main
HEAD="$(git -C "$T/tap" rev-parse HEAD)"; RUN=""
for _ in 1 2 3 4 5 6 7 8 9 10 11 12; do   # GitHub takes a few seconds to start the run
  RUN="$(gh run list -R "$TAP" --workflow turing.yml --commit "$HEAD" --json databaseId --jq '.[0].databaseId // empty')"
  [ -z "$RUN" ] || break
  sleep 5
done
[ -n "$RUN" ] || { echo "pushed v$V, but its test did not start"; exit 1; }
gh run watch "$RUN" -R "$TAP" --interval 60 --exit-status >/dev/null || { echo "Homebrew v$V failed its test: gh run view $RUN -R $TAP --log-failed"; exit 1; }
echo "Homebrew has v$V, installed and tested on a Mac and Linux"
