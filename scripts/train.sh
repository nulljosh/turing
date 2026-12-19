#!/bin/sh
# train: start or watch Turing's training from any folder. The GPU is Kaggle's, never this Mac's.
#   train                        start a coder round now
#   train coder|picker|agent     start that track now (once a day each, never over a running round)
#   train coder again            a second round today, beside a running one
#   train auto                   start today's track, as the schedule does
#   train status                 the last runs and each track's newest scores
set -e
REPO=nulljosh/turing

status() {
  gh run list -R "$REPO" --workflow train.yml -L 3
  for t in nightly coder practice agent; do
    echo "== $t"
    gh api -H "Accept: application/vnd.github.raw" "repos/$REPO/contents/eval/kaggle-$t.log?ref=train-log" | tail -n 2
  done
}

case "${1:-coder}" in
  status) status ;;
  coder|practice|picker|agent|auto)
    gh workflow run train.yml -R "$REPO" --ref main -f track="${1:-coder}" -f again="$([ "$2" = again ] && echo true || echo false)"
    echo "Asked for a round. It takes about a minute to reach Kaggle: train status" ;;
  *) sed -n '2,7p' "$0"; exit 2 ;;
esac
