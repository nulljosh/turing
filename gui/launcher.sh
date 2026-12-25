#!/bin/sh
# The app's first-run setup: finds or creates Samantha's own Python env in Application Support
# (never inside the .app bundle, so Gatekeeper's read-only mount is never a problem), installs
# requirements.txt into it once, then hands off to app/chat_pipe.py over stdin/stdout.
#
# Model weights (the Qwen base model and Whisper) are not fetched here: mlx-lm and mlx-whisper
# pull and cache them from HuggingFace the same way the terminal's app/chat.py already does, lazily,
# the first time a question or a recording actually needs one.
#
# --check creates/verifies the env and exits without installing requirements or starting her, so
# this logic can be unit tested with no network and no Xcode (tests/test_launcher.py, mocked HOME).
set -e

: "${HOME:?HOME must be set}"
RESOURCES="$(cd "$(dirname "$0")" && pwd)"
APPSUP="$HOME/Library/Application Support/Samantha"
VENV="$APPSUP/venv"
export PYTHONPYCACHEPREFIX="$APPSUP/pycache"  # never __pycache__ inside the app: one new file there breaks its signature
CHECK=0
[ "$1" = "--check" ] && CHECK=1

# .ready is the list everything was last installed from. It is written only once that worked, so a first run cut short tries
# again instead of staying broken, and an update that needs a newer package fetches it. With no network, an env that worked
# before is used as it is, and the next launch tries again.
NEEDS="$RESOURCES/app/requirements.txt"
if [ ! -x "$VENV/bin/python3" ] || { [ "$CHECK" -eq 0 ] && [ ! -f "$VENV/.ready" ]; }; then
    echo '{"working": "Setting up Samantha, about two minutes..."}'
    mkdir -p "$APPSUP"
    python3 -m venv "$VENV"
fi
if [ "$CHECK" -eq 0 ] && ! cmp -s "$NEEDS" "$VENV/.ready"; then
    [ ! -f "$VENV/.ready" ] || echo '{"working": "Setting up the update, about a minute..."}'  # the app shows "Setting up" as progress, anything else as a chat line
    if "$VENV/bin/pip" install --quiet --disable-pip-version-check -r "$NEEDS"; then
        cp "$NEEDS" "$VENV/.ready"
    elif [ ! -f "$VENV/.ready" ]; then
        exit 1
    fi
    echo '{"working": "Setting up: done"}'  # without it the app's first screen would say "Setting up" until she used a tool
fi

if [ "$CHECK" -eq 1 ]; then
    echo "launcher ok"
    exit 0
fi

# Her weights live next to her env, never in a shared cache that may sit on an external drive
# (a removable volume makes macOS stop the app with a permission prompt mid-answer).
export HF_HUB_CACHE="${HF_HUB_CACHE:-$APPSUP/models}"
# The packaged app never reads the developer's own folders (~/Documents/Code): no brain token, no fieldbook.
export SAMANTHA_PACKAGED=1
exec "$VENV/bin/python3" -u "$RESOURCES/app/app/chat_pipe.py"
