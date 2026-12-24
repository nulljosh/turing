#!/bin/sh
# Refresh her two Hugging Face pages: the 0.5B GGUF (Windows, Linux) from scripts/hf_card.md and the 1.5B MLX picker (Mac)
# from scripts/hf_card_mac.md. With --model it sends the GGUF too; it only changes when the shipped picker does.
# Run after every release. Needs `hf auth login` once (it opens the browser).
set -e
cd "$(dirname "$0")/.."
V="$(cat VERSION)"
GGUF=""; [ "$1" != "--model" ] || GGUF=models/samantha-hands.gguf
send() {   # send CARD REPO [FILE]
  T="$(mktemp -d)"
  sed "s/__VERSION__/$V/" "$1" > "$T/README.md"
  [ -z "$3" ] || cp "$3" "$T/"
  env -u HF_TOKEN uvx --from huggingface_hub hf upload "$2" "$T" . --commit-message "Turing v$V"
  rm -r "$T"
}
send scripts/hf_card.md trommatic/samantha-hands-gguf "$GGUF"
send scripts/hf_card_mac.md trommatic/samantha-hands-1.5b-mlx
