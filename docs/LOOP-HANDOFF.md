# Turing loop handoff (2026-12-25, evening, v10.35.0)

The plan and the bars are in [roadmap.md](roadmap.md), everything after 15.0 further down the same page, what shipped in [PROGRESS.md](PROGRESS.md). This file says where things stand, what to do next and what not to do. Older loop notes (the coding harness run by run, the book, the landing restyle, the week of 2026-12-18) are in this file's git history: `git show bebba59:docs/LOOP-HANDOFF.md` and `git show 9af697a:docs/LOOP-HANDOFF.md`.

## What the loop is

One session works through "Next, in order" until the three bars of 11.0 are met, then those of 12.0, and releases as it goes. Joshua stopped it at 13:31 on 2026-12-25 and turned it back on at 17:00. If the session that runs it is gone, the prompt at the end of this file starts it again.

## This Mac (read first)

The iMac has 8 GB of RAM and a Fusion disk. A local model froze it twice on 2026-12-08. Never train here and never start llama.cpp, Ollama or MLX here: training runs on Kaggle, the benches on GitHub. `app/ram_guard.py` refuses model loads and law 14 keeps every loader behind it. Local checks: `./gate.sh` (never `--full`), unit tests, `--check` modes. One subagent at a time, and only when Joshua asks.

That is the shared iMac. The Mac Mini (`/Users/joshua`, 16 GB) may answer and train with `training/local_round.py`; Joshua called a local round ideal on 2026-12-25. Code that a model or a dataset wrote still runs only on Kaggle or GitHub. On either Mac: one background task at a time, one script watching every job (Joshua, that day, after counting seven).

## Where things stand

- **v10.35.0 is the newest release**: the Mac app updates itself (Check for Updates, `gui/Update.swift`). Every Mac download now needs two uploads to the `mac-app` release, the zip first and then `version.txt`; `gui/package.sh` prints both. Before one goes out, put it and an older signed one in the prerelease `update-test` and run `update.yml`. Copies older than 10.35.0 have no updater and are replaced by hand once. 10.34.2 went to GitHub, the site, the Mac download, Hugging Face and Homebrew. In `apps` (51842165993) the Mac app passes on an Intel Mac with no graphics chip, where 10.34.0 crashed as it opened. The iPhone job found no Apple silicon Mac to run on and was asked for again; the drawing it shares with the Mac app type-checks for the iPhone.
- **Her coder starts from Nanbeige4.3-3B since 2026-12-25, 17:00.** Joshua said yes to that base, and only that one: another needs a new yes. He also said "our model is samantha", so the talk is about her and her scores, never about a new model. The base before it was Qwen3-4B-Instruct-2507. The Mac app is unchanged until a trained coder passes.
- **Practice on the new base is running** (2026-12-25, Kaggle `samantha-coder-practice` version 5, seed 204, pushed from the Mac with `push_probe.py` because GitHub started no jobs for half an hour; the line is in the train-log). Version 4 stopped at once: llama.cpp saw no GPU, because its library path hid Kaggle's driver (fixed in `training/llama_gpu.py`). A ten minute try on the real cards then answered, tested and wrote rows: 41 right of 62, 14 out of thinking time (8 of those right anyway). It is slow: about 120 tokens a second over both cards, so seven hours gives roughly 1,000 answers and 300 rows. A second round, `samantha-coder-practice-b` (seed 205, 345 minutes so both end together), runs beside it in the other GPU session; the coder reads every round it mounts (`practice_chats`, and both are in its `kernel_sources`). Practice ends about 01:00 to 01:30; then the coder round: `gh workflow run train.yml --ref main -f track=coder -f again=true`, or `push_probe.py push samantha-coder-train` with `track.bundle("coder", seed)` and both sources if GitHub queues nothing.
- **Long rows fit now.** A try of the coder on real cards skipped every row over about 3,500 tokens: on a T4 only SDPA's math kernel does GQA, and it holds a whole row's attention. `no_gqa_sdpa()` in `training/looped.py` repeats the keys first, so the memory-efficient kernel takes the row: 6,400 tokens in 7.5 GB and 31 seconds a card, where 4,000 ran out of 15 (Kaggle `samantha-try-memory` version 2). 40% of the try's practice rows were over that length. With rows this fast the round uses 3,000 chunks of our code (`OWN_ROWS`), because this base starts further from it: in the try, 16 chunks already took the held-out loss from 0.615 to 0.576 a byte, against a bar of 0.548 on those 24 chunks.
- **Planning first does not win** (2026-12-25): neither sentence beat asking plainly with p under 0.05 (50 of 149 against 46, p = 0.56; 26 of 76 against 20, p = 0.21). Practice stays as it is. The branch `plan-words` can be deleted.
- **The base's EvoEval and app bench on GitHub** (runs 51868274903 and 51868289440) were cancelled from Joshua's account at 17:35, as the first pair was that morning. They are not started again; the trained coder's bars compare it with the base on the problems both answer.
- **Kaggle's 30 GPU hours a week** came back on 2026-12-25 at 17:00 on Joshua's Mac (Saturday 00:00 UTC) and come back next on 2027-01-01 at 17:00. One full try on this base takes about 20, so there is one a week. Nothing starts by itself before 2026-12-29 (`HOLD` in `training/kaggle/rotate.py`).
- **Local round 1** stopped at 492 of its 922 tasks, in `data/local-round-1` on the Mac Mini (tasks run 51754853046, seed 300). `python3 training/local_round.py answer data/local-round-1 MINUTES` goes on from there.
- **Open pull requests.** 253 (`click-by-sight`): she clicks what she sees on a real Mac, then uses a real browser there. Read the Mac job's log and pictures, since a missing permission prints SKIP and still passes, then merge; issue 114 is then down to voice with a microphone. Trippy's 280 is open too.
- **Two old branches** hold work that never reached main: `apps-mac-intel` (another first welcome for the Mac app; main has its own since, and issue 245 is down to cloud accounts: who pays for those is Joshua's call) and `coder-js-rows` (JavaScript practice, written before `training/js_rows.py`). Look at each before deleting it.
- **The iPhone app** is built by `store.yml` on a `store-*` branch, signed and sent by `scripts/appstore-ios.sh`. Apple turned the first upload away for two reasons, both fixed in 10.27.1: its own Swift library has to travel in the upload, and Siri's description may not name an Apple product. Its picture on the site is the old recording turned grey: film it again when an Apple silicon Mac is free. `apps.yml` photographs and films all three apps, and a push that touches `ios/`, `gui/` or `web/fonts/` cancels the run before it, so let it finish.
- **Scripts from this week**, in `~/Documents/Code/runs/2026-12-25-samantha` on the Mac Mini: `ci_local.py` runs all 91 checks of `test.yml` in under two minutes (`tests/test_make.py` fails on that Mac only), `ship.sh` builds, notarizes and publishes a release, `watch.sh` is the one watcher, `rehearse.py` and `push_probe.py` try a Kaggle kernel on a free CPU session. Each has a folder path at its top to change.

## Next, in order

1. **Round 10, on her own base, with fresh practice.** `gh workflow run train.yml --ref main -f track=practice -f again=true`, about 75 minutes, now with the terminal jobs, 26 languages and all of Pith. Then `-f track=coder -f again=true`, 4 to 5 hours. Then `gh workflow run code.yml --ref main -f adapter=kaggle -f gguf=https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/main/Qwen3-4B-Instruct-2507-Q4_K_M.gguf -f set=js`, and the same with `set=programs` and `set=basic`; Python is scored by the round itself. Change one thing a round, so a score has one cause. Read a training log with `git fetch origin train-log && git show origin/train-log:eval/kaggle-coder.log | tail -2`. While a round runs its newest version has no output, so pass `-f version=N` when scoring an older one.

   | Meter | Untrained | Round 6 | The next round needs |
   | --- | --- | --- | --- |
   | Python, HumanEval+ and MBPP+ | 370 of 542 | 386 | 370 or more, HumanEval+ 77% or more |
   | JavaScript, `set=js` | 409 of 558 | 391 | 409 or more |
   | App bench, `set=basic` | 28 of 33 runs | 25 | 28 or more |
   | Whole programs, `set=programs` | 46 of 149 | 47 | 46 or more |

   Rounds 7, 8 and 9 are judged and none ships: HumanEval+ 75.6, 75.6 and 76.8 against a bar of 77 (untrained 77.4). Rounds 8 and 9 learned from the same practice rows as round 7, so they repeated its score.
   A round that passes: read the sealed set once for it (`set=coder40`, eight runners, because a model that reasons first is too slow for one), then put her coder in the Mac download: `python3 training/local_round.py app <its peft adapter folder> models/samantha-coder`, `./gui/package.sh`, upload to the `mac-app` release.
2. **The picker round with the Mac apps** (1,226 new rows, `training/mac_app_rows.py`). It starts by itself, or with `gh workflow run train.yml --ref main -f track=picker -f again=true`. A refusal now prints Kaggle's own words. Score `eval/heldout_macapps.jsonl` by itself: it is never part of the fixed 500 row hard set.
3. **The tools model** against 12.0 bars 1 and 2: When2Call 75% (round 4: 72.2, round 5: 66.8), BFCL 65% and 5 points over the untrained model (round 5: 88.3, but untrained is 89.7, so not met), and shell commands no worse than the untrained 17.3% (round 5: 19.0). The shell filter is read in `nl2sh`, the new when-to-call rows in `when2call`. If shell still loses, train a round without NL2SH.
4. **The sealed 30 terminal tasks** for 12.0 bar 3 are written (2026-12-24): score them once per candidate good enough to ship. The rule for a sealed set: a writer who has seen neither her transcripts nor `eval/terminal_tasks.py`. The scorer is `eval/terminal30.py` (`code.yml` set=terminal30), and its docstring has the format. A first set was written on 2026-12-24 and set aside unread and unscored, because its writer had been told to read `eval/terminal_tasks.py`. Do not use it (commit b6c76b3). The checks were proved on a Mac with Python 3.12, not yet on Ubuntu.
5. **While training runs:** the small list at the end of this file.

## If her base changes (only after Joshua's yes)

A base that reasons first, taught by its own shortest right answers. Everything is written, and was rehearsed end to end on free Kaggle CPU machines: practice, scoring with and without an adapter, and a LoRA trained on two cards. Nothing of it has run on a GPU yet.

1. **The base he said yes to**, if it also passes the rule under "What is known about her coder". The scores are the `code.yml` runs named there.
2. **Fill `SETTINGS`** in `training/kaggle/track.py` and push main first. For Nanbeige: practice `BASE Nanbeige/Nanbeige4.3-3B, GGUF <its Q4_K_M link>, THINK 4096, TASKS 3500, TRIES 3, PRACTICE_MIN 420`; score the same `GGUF` with `THINK "4096 8192", WHO base`; coder the same `BASE` with `REVISION 1839e48bbb22c1991b1b7ff53122a26d981fc82d, THINK 4096, MICRO 1, BUDGET_MIN 420, LR 5e-5`.
3. `gh workflow run train.yml --ref main -f track=practice -f again=true` (8 hours), beside it a short try of the coder's kernel with made-up long rows (memory, speed, no NaN), then `-f track=score` (the base on every dev problem, 4096 tokens to think against 8192). Kaggle runs two GPU sessions at once and gives about 30 hours a week.
4. **When practice is done:** `-f track=coder -f again=true`, then `score` with `WHO tuned`, then `code.yml` with `set=basic` and `adapter=kaggle`. The bars are below; the sealed set is read once, for a coder that meets them.
5. `rotate.py` pushes nothing by itself before 2026-12-29 (`HOLD`).

## Every language, and the coding terminal (2026-12-24)

From the "Turing Code" session. Worktree `~/Documents/turing-langs-wt`, branch `every-language`.

**Measured.** `langs.yml` asks her coder MultiPL-E problems in 24 languages plus Plank (Rust problems translated by `eval/plank_tasks.py`) and prints one LANGBENCH line, weakest language first. Base model first: `gh workflow run langs.yml`; a trained one: `-f lora_run=<code.yml run id>`. Plank is asked with the card in `app/plank_card.py`; `-f no_card=true` shows what she knows without it.

**Trained.** The practice round now deals easy contest problems to 26 languages (`training/lang_rows.py`, Plank four times as often), and only answers that pass the tests are learned. Nothing is trained yet: Kaggle refused on 2026-12-24 06:21 UTC. After the reset: `gh workflow run train.yml --ref main -f track=practice -f again=true`, then `-f track=coder -f again=true`, then `code.yml` and `langs.yml -f lora_run=...`. Write the bar in `roadmap.md` from the base LANGBENCH before the first trained round. Set `LANG_WEIGHTS` from the ranking: weak languages more often.

**The terminal.** `samantha code` opens `app/code_tui.py`. With `~/.samantha/cloud.json` it uses GLM 5.3 through the Worker in `cloud/` (`samantha-code`, $10 a day, held back before each request so parallel ones cannot run past it, key in that file only); the header says it is not her own model. Without the file it is her own coder, which this iMac cannot run. Redeploy: `cd cloud && npx wrangler deploy`.

**Then.** The landing page shows her building things in many languages, from real recordings, once a trained round has numbers (Joshua, 2026-12-24). Its own pull request.

## Conversation and pictures (2026-12-24, v10.25.2 live)

Handed over from the "Turing +" session. Its worktree is `~/Documents/turing-talk-wt`, branch `talk-pictures`; everything in it is on main once the pull request that adds this section is merged.

**Live on the site.** `talk.js` and `worker.js`: conversation that remembers the chat, and FLUX.2 pictures from a written plan. These are big Cloudflare models, not her own 500 MB one. Test with `python3 eval/talk_live.py` (66 conversations, about 4 minutes; `SAMANTHA_URL` points it at a local copy). v10.25.0 scored 57 of the 57 there were then.

**Pictures.** Counts are right up to about six things. Seven boats, nine eggs and eight candles still came out one to three off. "To the left of" cuts the bicycle off at the edge.

**Her own small model** (Joshua, 2026-12-24: train her on general data and all of Fieldbook). Ready and not yet trained:

1. Read the dry run: `gh run list -w talk-try.yml`. The whole script has to finish on 64 lessons with no GPU first. The first try failed because it looked for the lessons on main; the second was still going at handover.
2. Write the bar in `roadmap.md` before the first round, not after.
3. When Kaggle's 30 weekly GPU hours reset (refused on 2026-12-24 06:21 UTC): `gh workflow run train.yml --ref main -f track=talk -f again=true`. The talk track has no day in `rotate.py`, so it only runs when asked.
4. If it wins, put the model in the Mac app (`app/ask.py` MODEL and ADAPTER). Nothing is wired yet.

668 of 2,600 lessons are written (`training/talk_batches/one.jsonl`), enough for a first round. For more: `cd training/talk_teacher_worker && npx wrangler dev --port 8797`, then `TEACHER=http://localhost:8797 python3 training/talk_teacher.py 2600 one` writes only what is missing, for about 60 cents a thousand on Joshua's Cloudflare account.

**Known traps.** DeepSeek's `-1214` build refuses half the calls and mixes in Chinese; keep `-1017`. The account gets about 300 model calls a minute, the live site included. Wikipedia answers 429 when tests hammer it from this Mac.

## Colours (2026-12-24)

Black and white since v10.27.2, colour only in her tape and icon: tokens in `web/landing.css` and `brand/tokens.css`, same values in the iPhone, Mac and Android code.
The trailer, its gif and the demo are black and white since 2026-12-24. Still in the old colours: the icon and the book.

## What is known about her coder

- **Qwen3.5-4B is not a better base** (2026-12-25, untrained, Q4_K_M, run 51751959341 stopped halfway): 184 of the first 281 JavaScript problems against 207 for untrained Qwen3-4B, 9 won and 32 lost. She stays on Qwen3-4B-Instruct-2507.
- **Twice the size does not help either** (2026-12-25, untrained, Q4_K_M, thinking off): Qwen3.5-9B passes 394 of the 558 JavaScript problems and Qwen2.5-Coder-7B 419, against 409 for untrained Qwen3-4B (42 won, 32 lost, p = 0.30). Not worth double the download.
- **Reasoning first is the lever** (2026-12-25). Every score before this had it off (`--reasoning-budget 0`); `code.yml -f think=4096` gives a model that many tokens to reason before it answers, then makes it answer. Qwen3-4B-Thinking-2507, untrained and the same size as her base, passes 30 of 76 whole programs where Qwen3-4B-Instruct passes 20 (won 15, lost 5, p = 0.04), and 17 against 8 of the 33 contest problems. JavaScript is level (107 of 144 against 111) and so is EvoEval (61 of the 80 problems both answered, against 59). It does 10 of the 11 app jobs, one run each (51812803622), where Qwen3-4B-Instruct does 28 of 33. On all of EvoEval untrained Qwen3-4B-Instruct passes 167 of 240 (difficult 6 of 10, creative 29 of 42, combine 51 of 86, subtle 76 of 92, tool use 5 of 10).
- **Three newer small models were measured, and one is stronger at whole programs** (2026-12-25, untrained, Q4_K_M, `think=4096`, the same 76 problems). Nanbeige4.3-3B (Apache-2.0, 22 layers run twice, 2.8 GB) passes 40, where Qwen3-4B-Thinking-2507 passes 30 (won 12, lost 2, p = 0.01) and Qwen3-4B-Instruct 20 (won 24, lost 4, p = 0.0002). JavaScript is level: 106 of 144 (51820154122), against 107 and 111. llama.cpp b13107 and mlx-lm 0.32.2 run it. Its EvoEval and app jobs were cancelled from Joshua's account and not started again. Spark-X2.6-4B passes 28 and VibeThinker-3B 29 (with 100 of 144 JavaScript and 63 of 80 EvoEval): both are out. The rule, written before any score came back: a new base has to beat Qwen3-4B-Thinking-2507's 30 of 76, problem by problem, with p under 0.05, and lose nothing to it on the same JavaScript and EvoEval problems.
- **Nanbeige loses more on a Mac than in the scorer** (2026-12-25, one text of 6,789 tokens on a Kaggle CPU). llama.cpp's Q4_K_M, which every score above uses, has the full model's loss (3.291 against 3.293). MLX's 4-bit builds, which the Mac app would run, do not: 3.394 for the plain one (2.36 GB, the same next word as the full model 71% of the time) and 3.366 for MLX's 4 and 6 bit mix (2.58 GB, 78%). A coder on it needs its scores read again on the Mac's own build before it ships. The app's code runs it, with an adapter, as it is.
- **Nanbeige knows our code worse** (2026-12-25, untrained, 40 of the 293 held-out chunks on a Kaggle CPU): 1.956 a token and 0.627 a byte, where bar 3 allows 1.83 and 0.503 over the same bytes. Qwen3-4B untrained is at 1.662 and 0.476, so it passes before any training. Training took Qwen down by a tenth; Nanbeige would have to come down by a fifth, so a round on it needs many more rows of our own code.
- **Nanbeige can be trained and read back** (2026-12-25, on a free Kaggle CPU session with the coder kernel's own code). transformers has no code for its design, so `training/looped.py` runs Llama's layers twice: it agrees with llama.cpp on 148 of 160 next words, and its biggest number is a tenth of what half precision holds. A LoRA trained that way, converted with `--base FOLDER` (by name alone the converter refuses) and run by llama.cpp gave back the sentence it was taught. Two cards end with the same weights and match one, also when a batch runs out of memory or the clock runs out on one of them.
- **Bars for the first coder trained on a thinking base (2026-12-25, before any training):** both answer the same 300 problems with 4096 tokens to think (76 whole programs, 144 JavaScript, 80 EvoEval). Trained has to get more right than the same base untrained, no one of the three sets may drop by more than 3, and the app bench stays at 28 of 33 or more. Then the sealed set, once. `_reason` in `app/tools_llm.py` was checked with a real model: thinking cut at the budget and carried on from the cache gives the same words as one long prompt.
- **A think limit needs a mark.** llama.cpp drops `--reasoning-budget` without a word when a model's chat format never shows `</think>`. VibeThinker's does not: pass `-f template=Qwen-Qwen3-0.6B.jinja`.
- **The reasoning round is written and off.** `THINK` in `training/practice.py` and both Kaggle kernels: only answers whose reasoning ended inside the budget count, the tests read what follows it, her shortest right one is learned, and the loss is taken a slice at a time so a 5,000-token row fits a T4 (checked against the plain loss on a tiny model: same loss, same gradients). To turn it on, fill `SETTINGS` in `training/kaggle/track.py`: the plan for this week is at the top of this file. A reasoning trainer refuses practice rows without reasoning, so practice goes first.
- **Rounds can run on the Mac** (`training/local_round.py`): 4-bit MLX, four answers at a time, about 40 seconds a task and 7.6 GB at its peak, then about 10 seconds a row to train. Tasks and tests stay on GitHub (`.github/workflows/local-round.yml`).
- **Every round starts from the base.** Nothing carries over, so repeating a recipe repeats its score.
- **Rounds 2 to 4, other people's short code:** 369, 368 and 365 of 542 against 370 untrained. Her comments fell from 76% of answers to 3%, and with them her planning.
- **Round 6, her own passing answers:** 386 of 542, the first round to win (33 tasks won, 17 lost, p = 0.03). It lost JavaScript, 409 to 391, because every row was Python, so it did not ship.
- **Round 7, practice first:** 2,304 whole programs, classes, functions and JavaScript problems; 718 rows of her own right answers and 1,500 bugs planted in them. A plan first lifted contest problems from 59% to 68% solved at least once.
- **Whole programs are her weak spot:** 46 of 149. On 27 of 43 contest misses she thinks in code comments until her 2,048 tokens are gone.
- **The terminal, untrained:** 2 of 10 jobs, 8 of 30 runs. With the harness fixes of PR 151, 12 of 30 runs (run 50452566010): deleting, renaming and packing files pass sometimes where they never did. Changing a port, making a repo and writing a build script still never pass. That skill has to come from the next practice round. Since Dec 23 pipes are joined by `app/code_pipes.py`, never a shell (law 17), in use and in practice.
- **The app bench and the harder tier are near their ceiling.** They catch damage; they cannot show a gain. Judge a gain on the 542, paired, task by task (artifact `kaggle-evals`).

## What is known about her tools model

- When2Call rose from 38.2% to 65 to 69% in rounds 1 to 3, and every one of them lost shell commands (17.3% to 12.7, 15.7 and 14.0).
- Two causes found on Dec 18, both fixed for round 4: the shell rows were full of blanks and private aliases (`training/shell_rows.py` keeps one in four), and the sampled When2Call SFT rows never showed a call (`PREF=1` uses the preference set).

## Rules that cost us something

- A bar is written before it is measured and never loosened. The sealed sets in `eval/sealed/` are never opened, only scored by CI, once per candidate, and never used to choose a recipe.
- A harness change is judged on its transcripts and on runs a/b, not on one total: the same harness swings two or three tasks.
- One broken answer must not end a round. `tested()` in the practice kernel counts it as wrong; before that, one half character lost 75 minutes of GPU.
- Kaggle gives about 30 GPU hours a week and two sessions at once.
- `training/kaggle/agent/kernel.py` and `app/code_cli.py` sit at their 650 line limit. The SYSTEM prompt in `app/code_cli.py` is copied into training data, so a change to it changes the training.

## Small list, for while training runs

- **Everyday questions, on a Mac with no Ollama and no Apple Intelligence** (Intel, or macOS before 26): still 32 of 65, because nothing there can read the article she finds. On macOS 26 and later Apple's own model reads it (`gui/helpers/mind.swift`, 2026-12-25). Next: her own 1.5B picker, or the 1.5B it was trained from, as the reader.
- `eval/basic_questions.py` gets rate-limited by Wikipedia on a cold cache. Never shorten its pause. Run it twice and keep the second score.
- Security, all low: the cost of scanning a chat's body in worker.js, the image word blocklist, inline styles in `web/_headers`.
- Landing: Joshua noted that the demo is too fast (2026-11-23), and that the screenshots need a refresh, as GIFs (issue 275).
- Nobody has tried these yet: pairing on a real iPhone, "Ask Samantha" spoken to Siri, the voice screen with real speech. They need Joshua's phone.

## Pace and stops

- Read `~/.claude/usage.json` at the top of every wake. Weekly at 85%: stop and /save. Five-hour over 90%: one light wake an hour.
- A slice is done when it is released, deployed and checked live. The number moves only when a bar is met: patch for site and harness work, minor for a new ability, major for a roadmap bar.
- Talk to Joshua in one or two lines. "tldr" is not a request to stop.

## Restart prompt

```
/loop Turing to 11.0, then 12.0, in the turing repo. Read CLAUDE.md and docs/LOOP-HANDOFF.md first and follow "This Mac" exactly. Each wake: git pull --rebase, gh run list (fix red first), usage, then do the first open step of "Next, in order" and update this file. One background task at most. Talk about Samantha, not about other people's models. TL;DR to Joshua.
```
