#!/bin/sh
# The app's first-run setup, then hand over to app/chat_pipe.py on stdin/stdout. Everything goes in Application Support, never
# in the .app (a new file there breaks its signature).
#
# She brings her own Python. macOS's /usr/bin/python3 is only there once Apple's developer tools are installed, which most
# Macs don't have, and it is 3.9, too old for today's mlx. uv (one pinned, checked file) fetches Python and her packages.
# --exclude-newer freezes the packages by date, so a stranger gets the set that was tested, not whatever came out today.
#
# Model weights are not fetched here: mlx-lm and mlx-whisper get them from Hugging Face the first time one is needed.
#
# Lines for the app: {"working": "Setting up..."} is progress; {"answer": ...} says in the chat why setup failed.
# --check prints what it would run her with and exits: no network, nothing written (tests/test_launcher.py).
set -e

: "${HOME:?HOME must be set}"
RESOURCES="$(cd "$(dirname "$0")" && pwd)"
APPSUP="$HOME/Library/Application Support/Samantha"
ENV="$APPSUP/env"
NEEDS="$RESOURCES/app/requirements.txt"
PYTHON=3.12
FROZEN=2026-12-20
UV=0.14.0
case "$(uname -m)" in
    arm64) ARCH=aarch64; SUM=9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1 ;;
    *) ARCH=x86_64; SUM=07fdb9ee2c47f75a690aa112499a47795d16f4d4c6003e1fb039d129a7f75f45 ;;
esac
export PYTHONPYCACHEPREFIX="$APPSUP/pycache"
export UV_CACHE_DIR="$APPSUP/uv-cache" UV_PYTHON_INSTALL_DIR="$APPSUP/python" UV_NO_CONFIG=1 UV_HTTP_TIMEOUT=60
LOG="$APPSUP/setup.log"

want() { echo "python $PYTHON, uv $UV, packages up to $FROZEN"; cat "$NEEDS"; }
say() { echo "{\"working\": \"Setting up Samantha: $1\"}"; }
# .ready is what the env was made from, written only once all of it worked: one cut short is made again, and so is an old one
current() { [ -x "$ENV/bin/python3" ] && [ -f "$ENV/.ready" ] && [ "$(want)" = "$(cat "$ENV/.ready")" ]; }

if [ "$1" = "--check" ]; then
    if current; then echo "ready"; else echo "needs setup"; fi
    exit 0
fi

get_uv() {
    [ ! -x "$APPSUP/uv-$UV" ] || return 0
    T="$APPSUP/uv.part.$$"; mkdir -p "$T"
    # gives up on a dead or crawling network instead of waiting for ever
    curl -fsSL --retry 2 --connect-timeout 20 --speed-limit 1000 --speed-time 60 -o "$T/uv.tgz" "${SAMANTHA_UV_URL:-https://github.com/astral-sh/uv/releases/download/$UV/uv-$ARCH-apple-darwin.tar.gz}" || return 1
    echo "$SUM  $T/uv.tgz" | shasum -a 256 -c - || return 1
    tar -xzf "$T/uv.tgz" -C "$T" && mv "$T/uv-$ARCH-apple-darwin/uv" "$APPSUP/uv-$UV" && rm -rf "$T"
}

setup() {
    rm -rf "$APPSUP"/env.new.* "$APPSUP"/uv.part.*  # left by a setup that was quit; each makes its own, so two never share one
    say "getting Python (1 of 2)"
    get_uv || return 1
    NEW="$APPSUP/env.new.$$"
    "$APPSUP/uv-$UV" venv --quiet --relocatable --managed-python --python "$PYTHON" "$NEW" || return 1
    say "getting her packages (2 of 2). This can take a few minutes"
    "$APPSUP/uv-$UV" pip install --quiet --only-binary :all: --exclude-newer "$FROZEN" --python "$NEW/bin/python3" -r "$NEEDS" || return 1
    want > "$NEW/.ready"
    rm -rf "$ENV"; mv "$NEW" "$ENV"
    rm -rf "$UV_CACHE_DIR" "$APPSUP/venv"  # venv: what versions before 10.34.2 made, on macOS's Python
}

if ! current; then
    mkdir -p "$APPSUP"
    if setup >&3 2>"$LOG" </dev/null; then :
    elif [ ! -f "$ENV/.ready" ]; then
        WHY="Check the internet connection, then ask me again."
        [ "$(df -k "$APPSUP" | awk 'NR==2 {print $4}')" -gt 3000000 ] || WHY="This Mac is almost full: I need about 3 GB free."
        echo "{\"answer\": \"I couldn't finish setting up. $WHY\"}"
        exit 75  # the app waits for the next question instead of starting over by itself
    fi
    echo '{"working": "Setting up: done"}'
fi 3>&1

# Her weights live next to her env, never in a shared cache that may sit on an external drive
# (a removable volume makes macOS stop the app with a permission prompt mid-answer).
export HF_HUB_CACHE="${HF_HUB_CACHE:-$APPSUP/models}"
# The packaged app never reads the developer's own folders (~/Documents/Code): no brain token, no fieldbook.
export SAMANTHA_PACKAGED=1
exec "$ENV/bin/python3" -u "$RESOURCES/app/app/chat_pipe.py"
