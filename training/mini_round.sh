#!/usr/bin/env bash
# Her coder on the Mac Mini, round after round until you press Ctrl-C:  ./training/mini_round.sh
# Each round: GitHub makes new practice tasks, the Mini answers them, GitHub runs the tests, the Mini trains on every answer
# that has passed so far, the next round is made harder where she passed and easier where she did not, and the adapter goes to the draft release local-round for code.yml -f adapter=local.
# Model-written code only ever runs on GitHub. Refuses anything but Apple silicon with 16 GB, so never the iMac.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=nulljosh/turing
[ "$(uname -m)" = arm64 ] && [ "$(sysctl -n hw.memsize)" -ge 16000000000 ] || { echo "Run this on the Mac Mini (Apple silicon, 16 GB)."; exit 1; }
if [ "${1:-}" != once ]; then
    PYBIN=$(command -v python3.13 || command -v python3.12 || command -v python3)
    [ -x .venv/bin/python ] || "$PYBIN" -m venv .venv
    .venv/bin/pip install -q -U "mlx-lm>=0.32.2"
    while :; do
        git pull -q --rebase --autostash || true
        caffeinate -i ./training/mini_round.sh once || { echo "That round failed. Trying again in 10 minutes."; sleep 600; }
    done
fi
export BASE=mlx-community/Nanbeige4.3-3B-oQ8e BASE_FULL=Nanbeige/Nanbeige4.3-3B LR=5e-5 MAXLEN=4096 LIMIT_GB=9 AT_ONCE=2
export TRIES=3 LONGEST=3500  # she thinks before she answers: 434 of her 1,138 right answers so far fit in 1,536 tokens, 926 in MAXLEN
py() { .venv/bin/python -u training/local_round.py "$@"; }
# Start a step of local-round.yml, wait for it, and leave its run id in RUN.
on_github() {
    local before now
    before=$(gh run list -R $REPO -w local-round.yml -L 1 --json databaseId -q '.[0].databaseId')
    gh workflow run local-round.yml -R $REPO --ref main "$@"
    for _ in $(seq 30); do
        sleep 10
        now=$(gh run list -R $REPO -w local-round.yml -e workflow_dispatch -L 1 --json databaseId -q '.[0].databaseId')
        [ "$now" != "$before" ] && break
    done
    [ "$now" != "$before" ] || return 1
    RUN=$now
    gh run watch "$RUN" -R $REPO --interval 60 --exit-status >/dev/null
}
release() {
    gh release view local-round -R $REPO >/dev/null 2>&1 || gh release create local-round -R $REPO --draft --title local-round --notes "Her adapters and answers"
    gh release upload local-round "$1" --clobber -R $REPO
}
mkdir -p data/pool
[ -f data/pool/kaggle.jsonl ] || { rm -rf data/kaggle-rows; gh run download 52212795497 -R $REPO -n rows -D data/kaggle-rows; cp data/kaggle-rows/rows.jsonl data/pool/kaggle.jsonl; }
seed=$(cat data/pool/seed 2>/dev/null || echo 301)
round=data/round-$seed
if [ ! -f "$round/tasks.json" ]; then
    on_github -f step=tasks -f seed="$seed" -f level="$(cat data/pool/level.json 2>/dev/null || echo "{}")"
    echo "$RUN" > data/pool/tasks-run
    gh run download "$RUN" -R $REPO -n tasks -D "$round"
fi
[ ! -f data/coder-adapter/mlx.safetensors ] || export ADAPTER=data/coder-adapter  # what the rounds before taught her
py answer "$round" "${MINUTES:-240}"
release "$round/answers.jsonl"
on_github -f step=grade -f tasks_run="$(cat data/pool/tasks-run)"
rm -rf "data/graded-$seed"
gh run download "$RUN" -R $REPO -n rows -D "data/graded-$seed"
cp "data/graded-$seed/rows.jsonl" "data/pool/round-$seed.jsonl"
cp "data/graded-$seed/level.json" data/pool/level.json
echo $((seed + 1)) > data/pool/seed
cat data/pool/*.jsonl | awk '!seen[$0]++' > data/pool/all.tmp
mkdir -p data/pool/train && mv data/pool/all.tmp data/pool/train/rows.jsonl
[ -d data/try-adapter ] && [ -f data/pool/tried ] || { TRY=8 py train data/pool/train data/try-adapter; touch data/pool/tried; }
rm -rf data/coder-adapter.new
py train data/pool/train data/coder-adapter.new
rm -rf data/coder-adapter && mv data/coder-adapter.new data/coder-adapter  # a round stopped halfway leaves the last good one
COPYFILE_DISABLE=1 tar -C data/coder-adapter -cf data/adapter.tar adapter_config.json adapter_model.safetensors
release data/adapter.tar
echo "Round $seed done: $(wc -l < data/pool/train/rows.jsonl) rows, adapter uploaded."
