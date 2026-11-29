# Turing loop handoff (2026-11-29, after v10.1.5)

## What the loop is

A self-paced `/loop` that works down the work list in this file, one small slice per wake, and goes quiet when there is nothing safe to do. It runs inside a Claude Code session, wakes every 20 to 30 minutes, and never uses cron, launchd or a cloud routine. The Mac stays awake because Amphetamine is holding it.

Every tick tests security, reliability, performance, stability and efficiency. A slice is not done until those five reach A+. "Fully shipped" means the tag, the GitHub release, the deploy and a live check.

The loop runs to the end of the work list, never to a version number. A version ships when its work is finished and checked. A number is never bumped to hit a target, and a bar never moves after a measurement.

**Status: stopped.** The v10 goal was reached on 2026-11-26, and the landing QA loop (v10.1.1 and v10.1.2) was stopped after an A grade. Nothing runs until a new `/loop` is started with the restart prompt below.

## Where things stand

- **Released:** v10.1.5 (d256937, 2026-11-29). CI and deploy were running at save time; confirm turing.jaybulb.com/stats.json shows 10.1.5 before trusting it. v10.1.4 locked the public voice: the cloned voice reads only text Turing's own chat or ask produced, whole or one sentence at a time; anything else plays in Samantha's voice, Joshua Tree's `say` command included.
- **Picker, v10.0.0:** the small C picker in the Joshua Tree kernel. Parity 297 of 297 with the Python reference (QEMU, network off), 81.2 percent right on 4,455 pooled dev rows, 2.2 percent false tool calls on not-a-command rows. Any new picker claim needs a fresh sealed set; heldout12 and heldout15 are spent.
- **Coder, v10.1.0:** she writes code herself. A LoRA on Microsoft's MIT-licensed Phi-4-mini, trained with MLX on this Mac on the tracked code of every repo under ~/Documents/Code (training/coder_data.py, with vault, lockfiles, generated and secret-looking files left out). It runs inside the app with no server. On held-out files its loss is 1.83 against the untrained base's 2.24. The adapter is models/samantha-coder, on this Mac only; it is not in the public Mac download. Answers are signed "Answered by Samantha's coder". Its first Rust fibonacci had a bug (fib(0) returned 1): useful, not reliable yet.
- **Files:** she saves pages and sites as files ("write a one page website ... to ~/Desktop/x.html"), and an html or rust code fence is saved as only the code.
- **Code questions:** she answers with the biggest model Ollama has pulled, not a default that is missing.
- **Mac and iPhone apps:** silver look, neutral chat bubbles, no red. The Mac bundle is Samantha.app, so the Dock says Samantha. The Mac download was re-uploaded.
- **Landing:** v10.1.1 and v10.1.2 are the QA pass, desktop and phone, light and dark, graded A. v10.1.5: the Last Supper is off the landing; a dithered, silver-tinted screenshot of a real Mac fills the band; the paint demo paints the Chess screenshot; a showtime demo ("go crazy", "show off") chains stained glass, dither, scanlines, glitch, a logo and a barrel roll, then resets the page.
- **Disk: 11 GB free, below the 20 GB rule.** Run /cleanup before any large download or before the next loop wake.
- **LaCie is gone.** The 9B model and its data are lost until a new drive. Sealed heldout7 is lost.
- **Roadmap:** docs/roadmap.md. Issues are in sync.

## Next, in order

1. **Disk first.** Free space to 20 GB or more with /cleanup before any download or training run.
2. **11.0, bar 3: a longer coder run.** Started 2026-11-26 at 17:30 on this Mac: 3,000 steps on the same data and split as v10.1.0, adapter in models/samantha-coder-r2, log in its run.log. Compare its held-out loss with 1.83 before it replaces models/samantha-coder.
3. **11.0, bars 1 and 2.** Bundle the coder into the Mac download, so the public app has it, then write the sealed 40 coding tasks with tests before running any candidate on them. Re-upload the mac-app release after the bundle is in and checked.
4. **9.0, in your pocket (Joshua-gated).** The iPhone as a thin client to the Mac over his own network, voice first. Needs a signed device build and the Yeti mic.
5. **Any picker claim (ongoing).** A fresh sealed set, written blind by a separate writer who has seen only the tool list, read once, with the bar written down before the read.
6. **Joshua's open calls:** the iCloud entitlement for the iPhone.

## The ladder

**7.0, remembers and comes to you. Shipped 2026-10-12.** Left over for Joshua: the iPhone reading the iCloud copy needs an iCloud entitlement and a signed build.

**8.0, learns from the big ones. Shipped 2026-11-18.** Distillation: a frontier model writes the hard cases and she learns them. Work for later picker rounds is the teacher batches for every tool a model may pick (`training/extra_to_data.py`, never a sealed or dev phrasing), and her own misses (`~/.samantha/misses.jsonl`) labelled into rows. Check free memory before any local model run and never run two at once.

**9.0, in your pocket.** Open. Joshua-gated (see Next, item 4).

**10.0, her own home. Shipped 2026-11-26.** A small picker in freestanding C on the Joshua Tree kernel, checked in QEMU with the network off. The three bars were written before any measurement and all three passed. The numbering skipped 9.0 on purpose, so 9.0 stays open. Joshua Tree work goes in a worktree off fresh origin/main, a branch and a draft PR, with ci-local green before ready.

**11.0, her own coder.** Open. Bars, written 2026-11-26 before any of them is measured, and never moved after: (1) the coder is in the public Mac download: the app carries the adapter and fetches the Phi-4-mini base once, in the background, the first time she needs it, never mid-chat; (2) a sealed set of 40 small coding tasks, each with tests, written before any candidate is run and never trained on: she passes at least 28 of 40, and more than the untrained Phi-4-mini, every answer run in her own sandbox; (3) on the held-out files her loss stays at or below the v10.1.0 adapter's 1.83. A bar that is missed is said out loud, and the number waits.

## Pace and stops

- Usage is read at the top of every wake with `~/.claude/scripts/usage.sh`.
- Under 80 percent weekly: a wake every 20 to 30 minutes, one slice per wake.
- 80 to 84 percent: one wake an hour, CI fixes and checks only.
- 85 percent weekly: stop the loop, run /save, and never go past it.
- One Haiku subagent at a time, never a fan-out, and only for a slice that is code. The main session plans and merges.
- A wake with nothing to do says so in one line and sleeps longer. Nothing is invented to look busy.

## Every wake

1. `git pull --rebase`, then `gh run list`. Any red check is fixed before anything else.
2. Read the usage line and pick the pace above.
3. Take the next item from "Next, in order". Build it in the smallest slice that ships.
4. Gate every push on exit codes, with `./.venv/bin/python` (the shell's python3 is 3.9). Write python output to a file, never through grep.
5. Test the slice on the five bars and log the grade. A bar below A+ is the next slice.
6. Commit by exact path, push, then check every workflow run (test, release, deploy) and the live `/stats.json`.
7. Teach her what she missed: if `~/.samantha/misses.jsonl` or `~/.samantha/feedback.jsonl` grew since the last wake, label each new line as {"text","tool","arg"} in a scratchpad batch, run `training/extra_to_data.py BATCH --out training/teacher_batches/misses-DATE.jsonl`, and log the count here.
8. Rewrite "Where things stand" and "Next, in order" in this file so a fresh session can pick up cold.
9. One line to Joshua only when something shipped, broke, or needs him.

## Hard-won rules

- A Kaggle output download of the 3 GB model breaks with IncompleteRead about half the time. Fetch only the merged model, in a retry loop: `uvx kaggle kernels output OWNER/KERNEL -p DIR -o -q --file-pattern 'hands-merged/'`, up to six tries with a 20 second sleep, and trust only "DL rc=0" plus a 3.1 GB `model.safetensors`.
- Compare rounds on the pooled nine dev sets, never one set, and treat anything under about 25 rows as noise.
- Joshua Tree PRs: work in a worktree off fresh `origin/main` (no "samantha" in the path). `VERSION`, `landing/version.txt` and `landing/index.html` conflict on every main move, so take main's side and set the new number. Regenerate `docs/TESTING.md` with `tools/gen/testing-doc.py`. New check scripts use `mktemp -d`, never a fixed /tmp path. Every new source file gets an ARCHITECTURE row. `tools/ci-local.sh` must pass before `gh pr ready`.
- Before `ci-local`, run `pgrep -fl "ci-suite|ci-local|qemu-system"`. Another session's QEMU is not mine: never kill it. Kill only processes whose cwd is my own worktree.
- Python in a pipeline: write results to a file. numpy in-place masking through the builtin `abs()` once flipped signs silently, so use `np.where(np.abs(x) < t, 0, x)`.
- The kernel's room is shared: `tools/checks/bss-margin-check.py` wants 16KB free. The picker may use about 40KB of it; say the number in the PR.
- When a bar is missed, write the miss in this file the same day. Never move a bar after a measurement.

## Needs Joshua

- Clicking any macOS permission prompt (she never does).
- A signed device build and the Yeti mic, for 9.0.
- iCloud entitlement and App Store submission at $1 (name through the asc-name-creator skill, privacy URL, age rating, review notes).
- A new drive for the LaCie data, if the 9B model is wanted back.
- Anything that spends money or posts publicly.

## Restart prompt

```
/loop to next major semver! ultrathink
```
