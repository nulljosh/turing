# Turing loop handoff (2027-01-01, late evening, v10.37.0)

The plan and the bars are in [roadmap.md](roadmap.md), everything after 15.0 further down the same page, what shipped in [PROGRESS.md](PROGRESS.md). This file says where things stand, what to do next and what not to do. Older loop notes (the coding harness run by run, the book, the landing restyle, the week of 2026-12-18) are in this file's git history: `git show bebba59:docs/LOOP-HANDOFF.md` and `git show 9af697a:docs/LOOP-HANDOFF.md`.

## Upstairs, on the Mac Mini (2026-12-28, start here there)

```
cd ~/Documents/Code/turing && git pull && ./training/mini_round.sh
```

It runs rounds until Ctrl-C (`training/mini_round.sh`). Close Samantha and any other model first. In order:

1. A try with her longest rows, about ten minutes. It prints `tokens a second` and `GB at its peak`, and moves to shorter rows by itself when 4,096 tokens do not fit (`data/pool/maxlen`).
2. About 5 hours learning from the 1,138 right answers Kaggle already has, so the first night ends with a trained coder.
3. Then round after round: new tasks from GitHub, 4 hours of answers with what she knows so far, grading on GitHub, about 5 hours of training on from the last adapter, newest right answers first. The tasks get harder with what she passes.

Each adapter goes to the draft release `local-round`. Stopped anywhere, the same command goes on at that step. **Before starting, see that the newest `mini` run on GitHub is green** (`gh run list -w mini -L 3`): it does every step in miniature with random weights. At 04:56 on 2026-12-28 grading had passed, the sliced loss matched the library in a third of the memory (3.05 to 1.04 GB), and a try and a first round had run; the compiled step, the second round and answering with the adapter were still being tested. No real round has run there yet: look at step 1's two numbers.

Left open that morning: `apps` run 52278454557 (10.37.0 for iPhone and Mac) waited for a GitHub Mac. On 2027-01-01 App Store Connect had the Mac app at 10.37.0 waiting for review, and the iPhone app at 10.27.1, also waiting for review and behind the repo; no decision has been made on the iPhone version. When the run is done, look at the iPhone pictures, then package the Mac download with its `mac-app` artifact (`GUI_APP=... ./gui/package.sh`, `update.yml`, then the zip and version.txt to `mac-app`). `./scripts/brew_publish.sh` for 10.37.0 had not reported back: check the tap's version. Delete the branch `mini-try` once its run is read. Then score the adapter with `code.yml -f adapter=local`; bar 3 (held-out loss) is still only read on Kaggle.

**Harder every round (built 2026-12-28, never run for real).** A round carries `level.json`: contest rating, language rating and made-up-language level go up where she solves six tasks in ten and down under three in ten, and a language she fails is dealt more often (`next_level` in `training/practice.py`). New kind `tongue` (`training/tongue_rows.py`): a language made up for the task, and she writes its interpreter or a program in it. She answers with the last round's adapter. Answers may now run to 3,500 tokens: at 1,536, only 434 of her 1,138 right answers so far would have been finished. Watch in round 1: tokens a second, how many answers finish, and whether 9 GB is enough.

The speed research of 2026-12-28 left more checked ideas (the memory guard run less, a shorter dead-network wait, caching for weather and news, the site's talker before cache). Also asked and not started: an audit of security, speed and old-system compatibility.

## Her own demos (Joshua, 2026-12-30, the current work)

In his words: "it should just be my model. train my model and replace the claude ones." The site plays only animations her own coder wrote (`web/hers/`). To make her better at them:

1. `modal run training/demo_modal.py --lora her.gguf --seed N` has her write 132 scenes, and keeps her own that play well and look like their scene.
2. `modal run training/modal_round.py::main --seed N --own 500 --maxlen 8192` trains on them beside her older answers. Save `out/N/adapter.tar`.
3. `modal run training/demo_modal.py::main --lora her.gguf --seed 9N --tries 5 --test` scores her on the site's twelve scenes. Never train on those.

| Round | Rows | 33 app tasks | Unseen code, loss a byte |
|---|---|---|---|
| 220 | puzzles, 2,000 pieces of our code | 28 | 0.417 |
| 221 | 357 more puzzles, the same 2,000 | 24 | 0.415 |
| 231 | 79 demos three times over, 500 pieces of our code | being scored | 0.446 |

On the site's twelve scenes, five tries each, none of them trained on: seed 220 made 6 of 60 that play well and 4 that look like what was asked, seed 231 made 16 and 13. Still none for rain, life, sorting bars and a maze. The sunset and the city on the site are seed 231's.

What went wrong on the way, so it is not done twice: no row was a demo before 231. Over half of the rows of 220 and 221 were our own code. `samantha code` ignored a whole program in a fence that only opened with `// draw.js`, and pasted what she said after a fence into the file (both fixed 2026-12-31, so scores from before are not on the same footing). She wrote that a program "plays well" without running it; those words are cut from her rows. llama.cpp with `--kv-unified` wrote 253 tokens a second on an A100, with separate memory for each answer 742.

## The impress loop (Joshua, 2026-12-30)

In his words: "What else can you do to impress me? /loop forever on this, with recursively more impressive ideas." Then: "as we go, keep updating landing page demo to reflect our awesome ideas and experiments", "Less snakes / More unique demos and experiments", "impress me or surprise me". It runs beside the Samantha work below, not instead of it.

**STOPPED (Joshua, 2026-12-30).** No more Claude experiments, and none on the site: "it should just be my model". The site shows only what her own model made; train her on what she gets wrong. The rules below are history.

**The rules.**
- Each one is more impressive than the last and unlike the others. No second snake.
- Prove it works with a check that can fail, then send him a picture or a film, then top it.
- Every one goes on the landing page: a card under "Things to try" and a turn in the demo at the top.
- Experiments are by Claude, not Samantha, and the page says so.
- No swarm and no fan out. Replies are one line.

**Done**, in `workshop/` (see its README), published to `web/play/`:

| Experiment | What proves it | On the site |
|---|---|---|
| `ouroboros/` a language whose compiler is written in itself, and a snake that carries its program in its scales | three stages give the same 6,235 bytes | no, taken off |
| `glass/` clear glass that bends sunlight into a picture, with a 3D print file | 97% of the light lands right, traced with Snell's law | no, taken off |
| `dust/` a still cloud of specks that gallops when turned (Muybridge, 1878) | each of 11 photographs is best seen from its own angle | no, taken off |
| `tree/` an arbutus grown from one cell by a learned rule, grows back when pruned | 9 seeds grow and heal, stable for 3,000 steps | no, taken off |
| `sheets/` two sheets of dots: one word each, a third when stacked | 0 of 10800 dots read wrong for three trios | no, taken off |
| `sound/` one stereo sound: plot it for a snake, lay out its pitches for your words | words 20x over the dark cells; outline within 2% below 3 kHz | no, taken off |
| `shadow/` four carved blocks that cast three words as shadows, type your own, print them | twelve shadows read back off the grid as whole letters; print file has 0 open edges | no, taken off |

**Off the site (2026-12-30).** Nothing links to them, and `web/.assetsignore` keeps `web/play/` and `web/reel/play/` from being served. The files stay here.

## Her own work on the site (2026-12-30, the current one)

Joshua: "it should just be my model. train my model and replace the claude ones." Two jobs, both by her trained coder (Nanbeige4.3-3B with the adapter of run 52756766877), never by Claude or a hosted model:

1. **Animations for the page.** The branch `impress` has twelve scenes (`impress.py`). She writes `draw.js`, `play.js` tells her what is wrong, five turns at most, her thinking on. Run 52823540462. Look at each picture and read each file before it goes up. A good one goes in `web/hers/`, with a row in `web/hers.js` (`window.HERS`: name, title, say, ask, line); then the top demo plays hers instead of the hosted model's, and asking for one runs it (`D.live`). Say plainly that `play.js` was given to her.
2. **Practice on what she gets wrong.** `modal-round.yml -f step=weak -f seed=221 -f minutes=45 -f lora_run=ID`: her adapter answers new tasks, mostly whole classes, and only her own answers that pass are kept, on the Modal volume. Then `-f step=round -f seed=221` learns them with the rest. A 10 minute try first (run 52823326905).

## Her coder on Modal (2026-12-30)

Modal (modal.com) rents the GPU. `gh workflow run modal-round.yml --ref main` gathers Kaggle's practice rows, trains on one A10 and puts `adapter.tar` in the draft release `local-round`. Run 52756766877, seed 220, base Nanbeige4.3-3B: 3,114 rows, 390 steps, 93.6 minutes, finished 14:51 UTC.

- **Measured:** her loss on our own held-out code went from 0.627 to 0.417 a byte. Bar 3 is 0.528, which the untrained base failed, so she passes it now.
- **App bench (run 52774527356): 28 of 33 with one run of `app_todo` still going**, bar 28, the last round 23. Both finished runs of the to-do app failed: it is her weak spot, with whole classes.
- **Not measured yet:** JavaScript and EvoEval, whose runs were cancelled by hand, and most of the programs (run 52799455437). No new abilities: training can only make her better at coding.
- **Scoring, started 2026-12-30:** `code.yml` with `-f adapter=local -f gguf=<Nanbeige4.3-3B Q4_K_M> -f think=4096`, one run each for `set=basic`, `programs`, `js`, `evo`, and one `evo` without the adapter (the base was never read on it). Runs 52774527356 (basic), 52774535408 (programs), 52774541813 (js), 52774548464 (evo) and 52774555207 (evo, untrained). Pass: more right than the untrained base on the 300 (76 programs, where it got 40; 144 JavaScript, 106; 80 EvoEval), no set down by more than 3, app bench at least 28 of 33. Only then the sealed set, once.
- **Her shipping model today** (Qwen3-4B, run 52768158217): 27 of 33 on the app bench.

## What the loop is

One session works through "Next, in order" until the three bars of 11.0 are met, then those of 12.0, and releases as it goes. Joshua stopped it at 13:31 on 2026-12-25 and turned it back on at 17:00. If the session that runs it is gone, the prompt at the end of this file starts it again.

## This Mac (read first)

The iMac has 8 GB of RAM and a Fusion disk. A local model froze it twice on 2026-12-08. Never train here and never start llama.cpp, Ollama or MLX here: training runs on Kaggle, the benches on GitHub. `app/ram_guard.py` refuses model loads and law 14 keeps every loader behind it. Local checks: `./gate.sh` (never `--full`), unit tests, `--check` modes. One subagent at a time, and only when Joshua asks.

That is the shared iMac. The Mac Mini (`/Users/joshua`, 16 GB) may answer and train with `training/local_round.py`; Joshua called a local round ideal on 2026-12-25. Code that a model or a dataset wrote still runs only on Kaggle or GitHub. On either Mac: one background task at a time, one script watching every job (Joshua, that day, after counting seven).

## Where things stand

- **v10.37.0 is the newest release** (2026-12-28): one FAQ (`docs/FAQ.md`, copied by `scripts/faq.py`) that she answers from everywhere, phones that queue messages, terminal fixes, the footer machine (`tests/test_footer.mjs`). The Mac app at 10.37.0 is in App Store review (checked 2027-01-01). The iPhone app there is 10.27.1, in review and behind the repo; 10.37.0 has not been sent to iPhone (`apps.yml` run 52278454557 was still waiting for a GitHub Mac on 2026-12-30). Package any new Mac download from its `mac-app` artifact, not from an older zip.
- v10.36.3: Escape, typing and reading the screen fixed on a real Mac. v10.36.2 made the Mac app look like the Mac it is on; what is left from that night is the last list in [roadmap.md](roadmap.md).
- **v10.35.0**: the Mac app updates itself (Check for Updates, `gui/Update.swift`). Every Mac download now needs two uploads to the `mac-app` release, the zip first and then `version.txt`; `gui/package.sh` prints both. Before one goes out, put it and an older signed one in the prerelease `update-test` and run `update.yml`. Copies older than 10.35.0 have no updater and are replaced by hand once. 10.34.2 went to GitHub, the site, the Mac download, Hugging Face and Homebrew. In `apps` (51842165993) the Mac app passes on an Intel Mac with no graphics chip, where 10.34.0 crashed as it opened. The iPhone job found no Apple silicon Mac to run on and was asked for again; the drawing it shares with the Mac app type-checks for the iPhone.
- **Her coder starts from Nanbeige4.3-3B since 2026-12-25, 17:00.** Joshua said yes to that base, and only that one: another needs a new yes. He also said "our model is samantha", so the talk is about her and her scores, never about a new model. The base before it was Qwen3-4B-Instruct-2507. The Mac app is unchanged until a trained coder passes.
- **Practice on the new base** (2026-12-25, Kaggle `samantha-coder-practice` version 5, seed 204, pushed from the Mac with `push_probe.py` because GitHub started no jobs for half an hour; the line is in the train-log). Version 4 stopped at once: llama.cpp saw no GPU, because its library path hid Kaggle's driver (fixed in `training/llama_gpu.py`). A ten minute try on the real cards then answered, tested and wrote rows: 41 right of 62, 14 out of thinking time (8 of those right anyway). It is slow: about 120 tokens a second over both cards, so seven hours gives roughly 1,000 answers and 300 rows. A second round, `samantha-coder-practice-b` (seed 205, 345 minutes so both end together), runs beside it in the other GPU session; the coder reads every round it mounts (`practice_chats`, and both are in its `kernel_sources`). Both finished by 01:03 on 2026-12-26 with 868 rows, and the coder round (Kaggle `samantha-coder-train` version 10, seed 209) finished at 06:15 after 3 hours of training (474 of 474 steps, 3,788 rows). **It passes bar 3**: 0.397 a byte and 1.189 a token on the 321 held-out chunks, where the untrained base has 0.617 and 1.849 and the bar is 0.524 and 1.83. Scored the same day: whole programs 39 of 76 (untrained 40: contests 23 against 22, classes 16 against 18), JavaScript 111 of 144 (106), EvoEval 64 of 80 (65, run 51986104909), so the 300 problem bar passes at 214 against 211, app bench 23 of 33 (51986108171) where the bar is 28. All 10 app failures began with her base's own tool tags, which the terminal did not read. PR 284 (branch `tool-tags`) reads them, and the bench is being scored again on that branch (52002178907). Plain coding answers never used the tags (0 of 220), so the sealed scoring is not touched by it. Do not push a new `samantha-coder-train` version until this coder is settled: scoring reads the latest output.
- **Long rows fit now.** A try of the coder on real cards skipped every row over about 3,500 tokens: on a T4 only SDPA's math kernel does GQA, and it holds a whole row's attention. `no_gqa_sdpa()` in `training/looped.py` repeats the keys first, so the memory-efficient kernel takes the row: 6,400 tokens in 7.5 GB and 31 seconds a card, where 4,000 ran out of 15 (Kaggle `samantha-try-memory` version 2). 40% of the try's practice rows were over that length. With rows this fast the round uses 3,000 chunks of our code (`OWN_ROWS`), because this base starts further from it: in the try, 16 chunks already took the held-out loss from 0.615 to 0.576 a byte, against a bar of 0.548 on those 24 chunks.
- **Planning first does not win** (2026-12-25): neither sentence beat asking plainly with p under 0.05 (50 of 149 against 46, p = 0.56; 26 of 76 against 20, p = 0.21). Practice stays as it is. The branch `plan-words` can be deleted.
- **The untrained side is read on GitHub** (runs 51868274903 and 51868289440, both finished): the numbers are in step 1 below.
- **Kaggle's 30 GPU hours a week** came back on 2026-12-25 at 17:00 on Joshua's Mac (Saturday 00:00 UTC) and come back next on 2027-01-01 at 17:00. One full try on this base takes about 20, so there is one a week. Nothing starts by itself before 2027-01-02 (`HOLD` in `training/kaggle/rotate.py`): on 2026-12-28 there were 7 GPU hours left, the queued coder needs about 3 and a picker round 5.2. Every `train.yml` run now prints the quota.
- **Local round 1** stopped at 492 of its 922 tasks, in `data/local-round-1` on the Mac Mini (tasks run 51754853046, seed 300). `python3 training/local_round.py answer data/local-round-1 MINUTES` goes on from there.
- **Open pull requests.** 253 (`click-by-sight`): she clicks what she sees on a real Mac, then uses a real browser there. Read the Mac job's log and pictures, since a missing permission prints SKIP and still passes, then merge; issue 114 is then down to voice with a microphone. Trippy's 280 is open too.
- **Two old branches** hold work that never reached main: `apps-mac-intel` (another first welcome for the Mac app; main has its own since, and issue 245 is down to cloud accounts: who pays for those is Joshua's call) and `coder-js-rows` (JavaScript practice, written before `training/js_rows.py`). Look at each before deleting it.
- **The iPhone app** is built by `store.yml` on a `store-*` branch, signed and sent by `scripts/appstore-ios.sh`. Apple turned the first upload away for two reasons, both fixed in 10.27.1: its own Swift library has to travel in the upload, and Siri's description may not name an Apple product. Its picture on the site is the old recording turned grey: film it again when an Apple silicon Mac is free. `apps.yml` photographs and films all three apps, and a push that touches `ios/`, `gui/` or `web/fonts/` cancels the run before it, so let it finish.
- **Cryptography (2026-12-27, Joshua: "I want to learn encryption here").** A second skill head beside math: lessons in `training/crypto_rows.py`, bar in `eval/crypto_head.py`, four exact tools in `app/util_crypto.py` with picker rows. Nothing trained. Neither head needs Kaggle: `training/run_lora_capped.py` on the Mac Mini writes the adapter where `tools_learn.skill_for()` looks (the command is in roadmap.md under niche skills). Minutes, not GPU hours, and never on the iMac.
- **Scripts from this week**, in `~/Documents/Code/runs/2026-12-25-samantha` on the Mac Mini: `ci_local.py` runs all 91 checks of `test.yml` in under two minutes (`tests/test_make.py` fails on that Mac only), `ship.sh` builds, notarizes and publishes a release, `watch.sh` is the one watcher, `rehearse.py` and `push_probe.py` try a Kaggle kernel on a free CPU session. Each has a folder path at its top to change.

## Next, in order

1. **Train the second coder on the new base (queued, not trained).** Round seed 210 (`samantha-coder-train` version 11, with practice C, `samantha-coder-practice-c`, seed 206) was pushed 2026-12-27 06:22 UTC and Kaggle still had it QUEUED at 2026-12-28 02:20 UTC. It has no output yet, so scoring with `adapter=kaggle` stops at once (runs 52208052429 and 52208058026). A second one, seed 211 (version 12), was pushed at 02:24 UTC on 2026-12-28 and waits too. It is not our setup: 7 of 30 GPU hours were left, all three practice rounds are complete, nothing else on the account runs, and a two-line GPU notebook (`samantha-probe-queue`) also sat queued for ten minutes at 02:35 UTC. Other Kaggle users report T4 rounds queued for days since early December (kaggle.com/product-feedback/766023). So do not push more; wait, or train on the Mac Mini. **On the Mini, not tried yet:** the three practice rounds are gathered and filtered (`local-round.yml` step=rows, run 52212795497): 1,138 answers, half of them over 1,945 tokens; 434 fit in 1,536 tokens, 926 in 4,096. Start with a try on the 8 longest, which prints speed and peak memory, and work out the night from its tokens a second:
   ```
   gh run download 52212795497 -n rows -D data/kaggle-rows
   export BASE=mlx-community/Nanbeige4.3-3B-oQ8e BASE_FULL=Nanbeige/Nanbeige4.3-3B LR=5e-5 MAXLEN=4096 LIMIT_GB=9
   TRY=8 python3 training/local_round.py train data/kaggle-rows data/try-adapter
   python3 training/local_round.py train data/kaggle-rows data/coder-adapter   # the whole round, only if the try fits
   ```
   Then put `data/coder-adapter` in `adapter.tar` in the draft release `local-round` and score it with `code.yml -f adapter=local`. Bar 3 (loss on the held-out files) is only read on Kaggle so far, so a Mini round still needs that number before it can ship. Read the `coder` status line in the newest `train.yml` run, and score it once it says complete; `-f version=11` or `12` picks one round if both finish. The first trained coder (seed 209) missed: 25 app bench jobs passed and 7 failed, where the bar is 28 of 33. Its sealed set was never read. The untrained base's one read of the sealed set is done (`code.yml` run 51917978981): 25 of 40 (Python 22 of 30, JavaScript 3 of 10). Do not run it again; a trained coder needs 28. The scoring path with an adapter over this base is proven (run 51919069897, the trial adapter). Then score the trained one, `code.yml -f adapter=kaggle -f gguf=https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF/resolve/main/Nanbeige4.3-3B-Q4_K_M.gguf -f think=4096` with `set=programs`, `set=js`, `set=evo` and `set=basic`, two at a time: more than twenty jobs at once hold up every other test on Joshua's account. The untrained side: 40 of the 76 programs, 106 of the 144 JavaScript problems (51820154122), EvoEval and the app bench in 51868274903 and 51868289440. The bars are under "What is known about her coder".
   **Modal works** since 2026-12-30: see "Her coder on Modal" above. Score that round before training another. Kaggle has retired the P100, so there is no other card there.
   A coder that passes: the sealed set once (`set=coder40 -f adapter=kaggle`), then the Mac build. `python3 training/local_round.py app <its peft adapter folder> models/samantha-coder`; `app/coder_fetch.py` already pins the 8-bit build (`mlx-community/Nanbeige4.3-3B-oQ8e`, 4.43 GB, Apache-2.0: the 4-bit builds lose to the GGUF the scores come from) and a thinking budget of 4096, since 2026-12-25. Then `./gui/package.sh` and the two uploads. That build has been on the Mac Mini since 22:07 (Joshua: "You decide"). Her Mac check needs 8.2 GB free: `app/ram_guard.py` refuses to load her coder on less, and other programs held the memory at 22:10 on 2026-12-25. The adapter's wiring is checked without loading the model: its 154 modules all match the base's weights and shapes (22:56, the trial adapter).
2. **The picker round with the Mac apps** (1,226 new rows, `training/mac_app_rows.py`). It starts by itself, or with `gh workflow run train.yml --ref main -f track=picker -f again=true`. A refusal now prints Kaggle's own words. Score `eval/heldout_macapps.jsonl` by itself: it is never part of the fixed 500 row hard set.
3. **The tools model** against 12.0 bars 1 and 2: When2Call 75% (round 4: 72.2, round 5: 66.8), BFCL 65% and 5 points over the untrained model (round 5: 88.3, but untrained is 89.7, so not met), and shell commands no worse than the untrained 17.3% (round 5: 19.0). The shell filter is read in `nl2sh`, the new when-to-call rows in `when2call`. If shell still loses, train a round without NL2SH.
4. **The sealed 30 terminal tasks** for 12.0 bar 3 are written (2026-12-24): score them once per candidate good enough to ship. The rule for a sealed set: a writer who has seen neither her transcripts nor `eval/terminal_tasks.py`. The scorer is `eval/terminal30.py` (`code.yml` set=terminal30), and its docstring has the format. A first set was written on 2026-12-24 and set aside unread and unscored, because its writer had been told to read `eval/terminal_tasks.py`. Do not use it (commit b6c76b3). The checks were proved on a Mac with Python 3.12, not yet on Ubuntu.
5. **While training runs:** the small list at the end of this file.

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
- Landing: Joshua noted that the demo is too fast (2026-11-23; the film now runs at three quarters speed, `PACE` in `web/hero.js`), and that the screenshots need a refresh, as GIFs (issue 275).
- Nobody has tried these yet: pairing on a real iPhone, "Ask Samantha" spoken to Siri, the voice screen with real speech. They need Joshua's phone.

- Train the crypto and math heads on the Mac Mini (roadmap.md, niche skills): minutes each, no Kaggle hours, then score each with its bar.
## Pace and stops

- Read `~/.claude/usage.json` at the top of every wake. Weekly at 85%: stop and /save. Five-hour over 90%: one light wake an hour.
- A slice is done when it is released, deployed and checked live. The number moves only when a bar is met: patch for site and harness work, minor for a new ability, major for a roadmap bar.
- Talk to Joshua in one or two lines. "tldr" is not a request to stop.

## Restart prompt

```
/loop Impress me, and keep Samantha improving toward 11.0 then 12.0, in the turing repo. Read CLAUDE.md and docs/LOOP-HANDOFF.md first and follow "This Mac" exactly. Each wake: git pull --rebase, gh run list (fix red first), usage. If training or a bench finished, say plainly what she can do now and update this file. Then build the next experiment: more impressive and more surprising than the last, unlike the others. Prove it works, put it on the landing page (a card and a turn in the top demo), QA it on film, send it to me, then top it. One background task at most. No swarm. Say which model did what. TL;DR to Joshua.
```
