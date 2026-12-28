#!/usr/bin/env bash
# Her coder on the Mac Mini, round after round until you press Ctrl-C:  ./training/mini_round.sh
# The first time: a ten minute try finds the longest rows that fit and how fast they go, then she learns from the answers
# Kaggle already has. Then each round: GitHub makes new practice tasks, she answers them with what she knows so far, GitHub runs
# the tests, and the Mini trains her on from the last round, newest right answers first. What she passes gets harder the next round.
# The adapter goes to the draft release local-round for code.yml -f adapter=local. Stopped anywhere, it picks up at that step.
# Model-written code only ever runs on GitHub. Refuses anything but Apple silicon with 16 GB, so never the iMac.
set -euo pipefail
cd "$(dirname "$0")/.."
REPO=nulljosh/turing
[ "$(uname -m)" = arm64 ] && [ "$(sysctl -n hw.memsize)" -ge 16000000000 ] || { echo "Run this on the Mac Mini (Apple silicon, 16 GB)."; exit 1; }
if [ "${1:-}" != once ]; then
    PYBIN=$(command -v python3.13 || command -v python3.12 || command -v python3)
    [ -x .venv/bin/python ] || "$PYBIN" -m venv .venv
    gh auth status >/dev/null || { echo "Sign in to GitHub first: gh auth login"; exit 1; }
    while :; do
        git pull -q --rebase --autostash || true
        .venv/bin/pip install -q -r training/mini-requirements.txt
        caffeinate -i ./training/mini_round.sh once || { echo "That step failed, $(date +%H:%M). Trying it again in 10 minutes."; sleep 600; }
    done
fi
export BASE=mlx-community/Nanbeige4.3-3B-oQ8e BASE_FULL=Nanbeige/Nanbeige4.3-3B BASE_GB=4.5 LR=5e-5 LIMIT_GB=9 AT_ONCE=4
export TRIES=3 LONGEST=3500  # she thinks before she answers: 434 of her 1,138 right answers so far fit in 1,536 tokens, 926 in 4,096
P=data/pool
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
# Train on from the last adapter for HOURS: the newest right answers first, then the older ones in a new order.
learn() {
    local newest
    newest=$(cat $P/untrained)
    echo "Learning, $(date +%H:%M)."
    mkdir -p $P/train
    { sort -R "$newest"; for f in $P/kaggle.jsonl $P/round-*.jsonl; do [ ! -f "$f" ] || [ "$f" = "$newest" ] || cat "$f"; done | sort -R; } | awk '!seen[$0]++' > $P/train/rows.jsonl
    rm -rf data/coder-adapter.new
    [ ! -f data/coder-adapter/mlx.safetensors ] || export START=data/coder-adapter
    SEED=$seed SPEED=$P/speed.json HOURS="${HOURS:-5}" MAXLEN=$(cat $P/maxlen) py train $P/train data/coder-adapter.new
    rm -rf data/coder-adapter && mv data/coder-adapter.new data/coder-adapter  # stopped halfway, the last good one is still there
    COPYFILE_DISABLE=1 tar -C data/coder-adapter -cf data/adapter.tar adapter_config.json adapter_model.safetensors
    release data/adapter.tar
    rm $P/untrained
    echo "Learned from $newest, adapter uploaded, $(date +%H:%M)."
}
mkdir -p $P
if [ ! -f $P/kaggle.jsonl ]; then
    rm -rf data/kaggle-rows
    gh run download 52212795497 -R $REPO -n rows -D data/kaggle-rows
    cp data/kaggle-rows/rows.jsonl $P/kaggle.jsonl
    echo $P/kaggle.jsonl > $P/untrained
fi
seed=$(cat $P/seed 2>/dev/null || echo 301)
if [ ! -f $P/speed.json ]; then
    mkdir -p $P/try && cp $P/kaggle.jsonl $P/try/rows.jsonl
    py room  # not enough free memory is no reason to try shorter rows
    for long in 4096 3072 2048 1536; do
        echo "Trying rows of $long tokens, about ten minutes."
        if TRY=4 MAXLEN=$long py train $P/try data/try-adapter; then
            echo $long > $P/maxlen
            cp data/try-adapter/speed.json $P/speed.json
            break
        fi
    done
    [ -f $P/speed.json ] || { echo "Not even short rows fit."; exit 1; }
fi
[ ! -f $P/untrained ] || learn
round=data/round-$seed
if [ ! -f "$round/tasks.json" ]; then
    on_github -f step=tasks -f seed="$seed" -f level="$(cat $P/level.json 2>/dev/null || echo "{}")"
    echo "$RUN" > $P/tasks-run
    gh run download "$RUN" -R $REPO -n tasks -D "$round"
fi
if [ ! -f "$round/answered" ]; then
    echo "Answering, $(date +%H:%M)."
    [ ! -f data/coder-adapter/mlx.safetensors ] || export ADAPTER=data/coder-adapter  # what the rounds before taught her
    py answer "$round" "${MINUTES:-240}"
    touch "$round/answered"
fi
release "$round/answers.jsonl"
on_github -f step=grade -f tasks_run="$(cat $P/tasks-run)"
rm -rf "data/graded-$seed"
gh run download "$RUN" -R $REPO -n rows -D "data/graded-$seed"
cp "data/graded-$seed/level.json" $P/level.json
if [ -s "data/graded-$seed/rows.jsonl" ]; then
    cp "data/graded-$seed/rows.jsonl" "$P/round-$seed.jsonl"
    echo "$P/round-$seed.jsonl" > $P/untrained
fi
echo $((seed + 1)) > $P/seed
[ ! -f $P/untrained ] || learn
echo "Round $seed done, $(date +%H:%M): $( (cat $P/kaggle.jsonl $P/round-*.jsonl 2>/dev/null || true) | wc -l) right answers so far. Next level: $(cat $P/level.json)"
