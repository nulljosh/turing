#!/bin/bash
# One trailer take: bash trailer/take.sh [command]. Her test files go in ~/dogfood, which is made here and deleted
# when the command ends (or, with no command, when you press Return), even if the take fails or is stopped with Ctrl-C.
set -eu
DIR="$HOME/dogfood"
# only ever delete a folder this run made
mkdir "$DIR" || { echo "move or delete $DIR first, so nothing of yours is lost"; exit 1; }
trap 'rm -rf "$DIR"' EXIT
echo "test files go in $DIR"
if [ $# -gt 0 ]; then "$@"; else read -r -p "press Return when the trailer is made "; fi
