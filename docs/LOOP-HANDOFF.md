# Turing loop handoff (2026-12-09 13:00 MST, after v10.12.3 and the app bench)

## What the loop is

A self-paced `/loop` in a Claude Code session that works down "Next, in order" one small slice per wake and goes quiet when there is nothing safe to do. A slice is done when it is tagged, released, deployed and checked live. The loop runs to the end of the work list, never to a version number, and a bar never moves after a measurement.

## This Mac (read first)

8 GB of RAM and a Fusion disk. A local model froze it twice on 2026-12-08, once started by a test run. Never train here and never start llama.cpp, Ollama or MLX here: training runs on Kaggle through GitHub Actions. `app/ram_guard.py` refuses any model load in tests, beside another model, under 16 GB without `SAMANTHA_ALLOW_LOCAL_MODEL=1`, or without free memory, and law 14 keeps every loader behind it. Local checks: `./gate.sh` (never `--full`), unit tests, `--check` modes. At most two subagents at once, each writing only its own files; the main session wires shared files (workflows, ARCHITECTURE, docs).

## Where things stand

- **Released:** v10.8.2. Tonight: v10.7.5 Kaggle rounds score on a fixed 500-row hard set and keep the best; v10.7.6 one daily budget for the site (Durable Object `Budget`: 2,000 AI units, 15,000 voice characters); v10.8.0 the `samantha` terminal (`samantha code`) and the RAM guard; v10.8.1 his cloned voice reads only his own answers; v10.8.2 the Turing Book at /book/, built from docs/ on every deploy.
- **Training:** Kaggle round 61 (Qwen3.5-2B, seed 137) started 2026-12-09 07:04 UTC on the refreshed dataset (16,260 train rows, 2,432 new teacher rows, hard set `hard-ea5a9c39`). It is the first round scored on the hard set. Read it in `git show origin/train-log:eval/kaggle-nightly.log`.
- **New training tracks (in progress):** `training/kaggle/coder/` (Phi-4-mini QLoRA on OpenCoder and self-oss-instruct, scored on HumanEval+ and MBPP+) and `training/kaggle/agent/` (Qwen3.5-2B on When2Call, ToolACE and NL2SH, scored on When2Call's test split). Not yet wired into a workflow. Data choices and licenses: `docs/TRAINING-DATA.md`.
- **Sealed coder set:** `eval/sealed/coder40/` (40 tasks with tests, written blind). Never read it before the scored run; never commit it until it is complete; `training/coder_data.py` skips `sealed`.
- **Security review of worker.js (2026-12-09):** both high findings fixed (v10.7.6), and the cloned-voice one (v10.8.1). Open, low: the body scan cost per chat (up to about 9 model calls per question, now inside the daily budget), the image word blocklist, `web/demo.js:317` a referrer policy inside a comment, no HSTS and `unsafe-inline` in `web/_headers`.

## Next, in order

A. **Can she code? (Joshua, 2026-12-09 12:30: "loop until it can code a basic app or fix a bug")** `eval/app_bench.py` runs `samantha code` headless on 3 fix-a-bug and 3 build-an-app tasks (`eval/app_tasks.py`, dev set) with the GGUF she ships (Qwen2.5-Coder-3B Q4) served by llama.cpp in `.github/workflows/code.yml`, never on the Mac. Each wake: read the latest `APPBENCH` line (`gh run list --workflow code.yml`, artifact `app-bench` has every transcript), fix the harness (app/code_cli.py) from what the transcripts show, push, re-read. Done when at least 1 fix and 1 app pass; then the same bench with her own coder (Phi-4-mini + the Kaggle coder adapter as a GGUF LoRA), which is the road to 11.0 bar 1. Already fixed: a same-size fix written within a second ran stale bytecode.
B. **Mac download is stale:** the `mac-app` release is the 2026-11-26 build (old icon). This Mac has no codesigning identity, so `./gui/package.sh` stops before the zip: package and upload on the M4 (Developer ID), or with Joshua.

0000000. **iOS app mockup (Joshua, 2026-12-09 02:10):** a quick iPhone mockup of Samantha in the book/landing style (ink outlines, greys, frosted glass like the Mac app), first pass done: brand/ios-mockup.png (source brand/ios-mockup.html); next refine it from what ios/ already has, render offscreen, send the screenshot, then decide what ships.
000000. **Book art from Higgsfield (Joshua, 2026-12-09 01:58):** generate a few glyph-style images for docs/BOOK.md pages (recipe: memory reference-higgsfield-icons, gpt_image_2_6 transparent, max 8 jobs). Brand greys only, ink outlines, no hues, no gods. Wire them into scripts/gen_book.py ART (keep the book under 60 KB: small PNG/WebP or SVG), QA, ship, open in Safari.
00000. **Small fixes from the 2026-12-09 QA:** (DONE: GUI input pill, weather comma, "2 to the power of 10 is 1024.", README screenshot cropped, new dock icon) define_word fails on its first call (dictionary cold start?) then works. Root tidy: architecture.svg to docs/, release.sh to scripts/ (update stats.py, ARCHITECTURE, release.yml comment).
0000. (DONE v10.11.1 by matting, no re-shoot) **Hero video re-shoot (Joshua, 2026-12-09):** web/reel/hero-loop.mp4 + .jpg show the Golden Gate wallpaper and a dock of ~30 icons. Re-record on a Mac with a flat graphite wallpaper (#2a2c31, brand kit) and a stock dock only (Finder, Safari, Mail, Calendar, Notes, Calculator, Chess, TextEdit, Trash), menu bar extras hidden. Needs a real screen: do it on the M4 or with Joshua, never by driving Dad's active screen unasked. Same cut otherwise (no title cards).
000. (DONE v10.10.5, without a subagent) **Book page turns, Disney style (Joshua, 2026-12-09 01:35 MST; asked for a research subagent, held by the 88% usage brake).** After the 03:40 reset: one subagent researches how page-turn and UI animation is done well (Disney's 12 principles, FLIP, real page-curl demos), then apply in scripts/gen_book.py: anticipation (the page lifts a few degrees before it turns), squash and stretch (a slight bend/skew mid-turn), slow in and slow out, follow-through (a small overshoot and settle on landing), secondary action (a shadow sweeping across the page underneath), arcs. Keep prefers-reduced-motion instant and the 90-degree face swap. QA mid-turn frames with bookqa.
00. (FIRST PASS v10.11.0: outlines, shadows, buttons, dither; still to do: keycaps, opening Turing quote, page badges, phone QA) **Landing restyle to match the Turing Book (Joshua, 2026-12-09: "match the landing page to fit this style, it's sweet").** Take the book's look from scripts/gen_book.py onto web/index.html + web/landing.css: 3px ink outlines, hard offset shadows (6px 8px 0 ink), chunky pill/12px buttons that press down, white cards on cool grey, the 2x2 dither + scanline + slow rolling bar over every image and the demo video, page-number style badges, an opening Turing quote. Keep the brand kit greys (one silver accent, no hues), every section's h2, stats.json, eval/a11y.py clean, light and dark. QA with the offscreen bookqa runner (memory: reference-offscreen-page-qa), grade to A+, ship as a minor.
0. **Kaggle rotation (v10.10.1):** `train.yml` runs `training/kaggle/rotate.py` every 6 h; one round a day by UTC weekday (coder Mon/Thu/Sun, picker Tue/Fri, agent Wed/Sat). Logs on train-log: `eval/kaggle-{nightly,coder,agent,rotation}.log`. Check them each wake; first real scores: picker v61 (hard set) and coder v1 (HumanEval+). The agent track's first push waits for a free slot (2 GPU sessions max). Next after scores: the sealed coder40 scorer kernel (11.0 bar 2), then Joshua's public repos into the coder data (bar 3).
1. (DONE) Round 61 (Qwen3.5-2B) on hard set hard-ea5a9c39: SFT 95.6, DPO 95.0, the baseline. Coder round 1 (Phi-4-mini, LR 1e-4): HumanEval+ 67.1 to 59.8 percent, MBPP+ 54.8 to 55.3, a regression; round 2 trains at LR 2e-5, the one change, to see whether the rate was it. Kaggle's 30 h weekly GPU quota ran out 2026-12-09 19:33 UTC: pushes are refused until it resets.
2. Wire the coder and agent kernels into GitHub Actions: a workflow per track (or a track argument for nightly.py) that pushes the kernel, logs its score lines to `train-log`, and shares the 30 GPU hours a week with the picker in a fixed rotation.
3. Commit the sealed coder set once its writer reports 40 of 40 references passing, unread.
4. 11.0 bar 2: a Kaggle kernel that runs the best coder and the untrained Phi-4-mini on the sealed set, each answer in a sandbox, read once. Bar 3 needs the held-out files as a private Kaggle dataset. Bar 1 is the Mac download carrying the adapter.
5. The low security findings, one slice each.
6. Then 12.0 to 15.0 in order. Their bars are in `docs/roadmap.md`, written before any measurement.

## Pace and stops

- Read `~/.claude/usage.json` twice at the top of every wake. Weekly at 85 percent: stop the loop and /save. Five-hour over 90 percent: one light wake an hour.
- A wake with nothing to do says so in one line and sleeps longer. Nothing is invented to look busy.
- Talk to Joshua in TL;DR, as short as possible.

## Restart prompt

```
/loop Turing ladder v11 to v15, in ~/Documents/Josh/Code/turing. Read CLAUDE.md and docs/LOOP-HANDOFF.md first and follow "This Mac" exactly: no models, no local training, ./gate.sh never --full. Each wake: git pull --rebase, gh run list (fix red first), usage twice, then ship one slice from "Next, in order" per CLAUDE.md and update this file. TL;DR to Joshua.
```
