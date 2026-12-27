#!/bin/sh
# Builds the programs of hers that the landing page runs live and can't read as source: her Go, for the browser.
#   scripts/build_live.sh        # writes web/live/*.wasm and web/live/wasm_exec.js, which git ignores
# The deploy workflow runs it before shipping the site. Run it once to see the page's live programs on your own machine.
set -e
cd "$(dirname "$0")/.."
GOOS=js GOARCH=wasm go build -trimpath -ldflags="-s -w" -o web/live/fireworks.wasm web/built/fireworks.go
cp "$(go env GOROOT)/lib/wasm/wasm_exec.js" web/live/wasm_exec.js
ls -l web/live
