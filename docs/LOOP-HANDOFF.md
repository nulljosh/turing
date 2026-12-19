# Turing loop handoff (2026-12-18, 23:45 MST, v10.16.1, the loop runs to 11.0 and then 12.0)

The plan and the bars are in [roadmap.md](roadmap.md), everything after 15.0 in [ROAD-TO-1000.md](ROAD-TO-1000.md), what shipped in [PROGRESS.md](PROGRESS.md). This file says what is running, what to do next and what not to do. Older loop notes (the coding harness run by run, the book, the landing restyle) are in this file's git history: `git show bebba59:docs/LOOP-HANDOFF.md`.

## This Mac (read first)

The iMac has 8 GB of RAM and a Fusion disk. A local model froze it twice on 2026-12-08. Never train here and never start llama.cpp, Ollama or MLX here: training runs on Kaggle, the benches on GitHub. `app/ram_guard.py` refuses model loads and law 14 keeps every loader behind it. Local checks: `./gate.sh` (never `--full`), unit tests, `--check` modes. One subagent at a time, and only when Joshua asks.

## Running now

| What | Where | Due | Then |
| --- | --- | --- | --- |
| Coder round 7 (v7, seed 206) | `eval/kaggle-coder.log` on branch `train-log` | about 02:00 MST, Dec 19 | Step 1 below |
| Tools round 4 (v4, seed 203) | `eval/kaggle-agent.log` on `train-log` | about 02:30 MST, Dec 19 | Step 4 below |

Read a log with `git fetch origin train-log && git show origin/train-log:eval/kaggle-coder.log | tail -2`. The logs are written by train.yml, every 6 hours by itself, or at once with `gh workflow run train.yml --ref main -f track=auto`. While a round runs, its latest version has no output, so always pass `version` when scoring.

## Next, in order

1. **Judge round 7.** Run code.yml with `adapter=kaggle version=7` and the Qwen3-4B Q4_K_M base, sets `basic`, `js` and `programs`. (The session of Dec 18 does this by itself if it is still open.) It ships only if it wins and loses nothing:

   | Meter | Untrained | Round 6 | Round 7 needs |
   | --- | --- | --- | --- |
   | Python, HumanEval+ and MBPP+ | 370 of 542 | 386 | 370 or more, HumanEval+ 77% or more |
   | JavaScript, `set=js` | 409 of 558 | 391 | 409 or more |
   | App bench, `set=basic` | 28 of 33 runs | 25 | 28 or more |
   | Whole programs, `set=programs` | 46 of 149 | 47 | 46 or more |

   **If it passes:** read the sealed set once for it (`set=coder40`), then put her coder in the Mac download: `gh run download <its code.yml run> -n lora-gguf -D <dir>`, copy `lora.gguf` to `models/samantha-coder-lora.gguf`, `./gui/package.sh`, upload to the `mac-app` release. That is 11.0 bar 1 and a minor release; 11.0 itself waits for bar 2. **If it does not:** write down which meter it lost and go on to step 3.
2. **Merge draft PR 151** (branch `run-shell-line`) after round 7 is judged, so both are measured on the same harness, and only if `set=basic` on the branch does not lose to 28 of 33 runs. It holds: 28 runs passed with one still to come (code.yml run 50452568484, 2026-12-18). It teaches `samantha code` to work on files: folders, secrets and missing files told apart, pipes run on the same yes, a delete skipped after a failed step, and about 800 terminal jobs for practice.
3. **Round 8.** `gh workflow run train.yml --ref main -f track=practice -f again=true`, about 75 minutes, now with the terminal jobs. Then `-f track=coder -f again=true`, about 4 to 5 hours. Change one thing a round, so a score has one cause.
4. **Read tools round 4** against 12.0 bars 1 and 2: When2Call 75% (round 3: 65.0), BFCL 65% (its first reading), and shell commands no worse than the untrained 17.3%. The shell filter is read in `nl2sh`, the new when-to-call rows in `when2call`. If shell still loses, train a round without NL2SH.
5. **Write the sealed 30 terminal tasks** for 12.0 bar 3, blind: by a writer who has seen neither her transcripts nor `eval/terminal_tasks.py`.
6. **While training runs:** the small list at the end of this file.

## What is known about her coder

- **Every round starts from the base.** Nothing carries over, so repeating a recipe repeats its score.
- **Rounds 2 to 4, other people's short code:** 369, 368 and 365 of 542 against 370 untrained. Her comments fell from 76% of answers to 3%, and with them her planning.
- **Round 6, her own passing answers:** 386 of 542, the first round to win (33 tasks won, 17 lost, p = 0.03). It lost JavaScript, 409 to 391, because every row was Python, so it did not ship.
- **Round 7, practice first:** 2,304 whole programs, classes, functions and JavaScript problems; 718 rows of her own right answers and 1,500 bugs planted in them. A plan first lifted contest problems from 59% to 68% solved at least once.
- **Whole programs are her weak spot:** 46 of 149. On 27 of 43 contest misses she thinks in code comments until her 2,048 tokens are gone.
- **The terminal, untrained:** 2 of 10 jobs, 8 of 30 runs. With the harness fixes of PR 151, 12 of 30 runs (run 50452566010): deleting, renaming and packing files pass sometimes where they never did. Changing a port, making a repo and writing a build script still never pass. That skill has to come from round 8's practice.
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

- **Everyday questions need Ollama.** With every model off she gets 32 of 65, none wrong, 33 declined (2026-12-18): she finds the right article ("the capital of France") and has nothing to read it with, because the reader is qwen3:1.7b in Ollama. Check what a downloaded app does on a Mac without Ollama; it should read with a model it already has.
- `eval/basic_questions.py` gets rate-limited by Wikipedia on a cold cache. Never shorten its pause. Run it twice and keep the second score.
- `architecture.svg` and `release.sh` still sit in the root; they belong in `docs/` and `scripts/`.
- Security, all low: the cost of scanning a chat's body in worker.js, the image word blocklist, inline styles in `web/_headers`.
- Landing: issues 141 (stop listing what the video shows) and 123 (a demo that starts simple).
- Nobody has tried these yet: pairing on a real iPhone, "Ask Samantha" spoken to Siri, the voice screen with real speech. They need Joshua's phone.

## Pace and stops

- Read `~/.claude/usage.json` at the top of every wake. Weekly at 85%: stop and /save. Five-hour over 90%: one light wake an hour.
- A slice is done when it is released, deployed and checked live. The number moves only when a bar is met: patch for site and harness work, minor for a new ability, major for a roadmap bar.
- Talk to Joshua in one or two lines. "tldr" is not a request to stop.

## Restart prompt

```
/loop Turing to 11.0, then 12.0, in the turing repo. Read CLAUDE.md and docs/LOOP-HANDOFF.md first and follow "This Mac" exactly: no models, no local training, ./gate.sh never --full. Each wake: git pull --rebase, gh run list (fix red first), usage, then do the first open step of "Next, in order" and update this file. TL;DR to Joshua.
```
