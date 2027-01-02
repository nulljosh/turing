# Roadmap

> Priority tier 5 (2026-10-17): exploratory, this year. Order: live blockers, ship pushes, active features, portfolio, exploratory. See ~/Documents/Code/LOOP-HANDOFF.md.

Samantha is a small local model with hands: she opens apps, browses, reads your files, answers from your notes and acts on your Mac, offline, with no account. v10.31 is live (2026-12-25): 214 tools, websites and apps worked from one sentence, six languages, conversation and pictures, a Mac app, an iPhone app on its way to the App Store and an Android app, all of which pair by pointing a camera at a code, installers for Windows, Linux and Homebrew with three sizes of her picker, `samantha code` in the terminal, and a home inside Joshua Tree on a Raspberry Pi 4. What is running right now is in [LOOP-HANDOFF.md](LOOP-HANDOFF.md), what shipped is in [PROGRESS.md](PROGRESS.md), and how her models compare is in [TRAINING.md](TRAINING.md).

### Where the next two majors stand (2026-12-18)

The bars are written out under Majors below. This table only reads them.

| Bar | Needs | Best so far | State |
|---|---|---|---|
| 11.0 (1) her coder is in the Mac download | a trained coder good enough to ship | the app can already fetch the base and load her adapter | waits for a round that wins and loses nothing |
| 11.0 (2) the sealed 40 coding tasks | 28 of 40, and more than every untrained model she was built on | 25 of 40, untrained Nanbeige4.3-3B | the hard one: three more tasks |
| 11.0 (3) loss on our held-out files | 1.83 or less a token, 0.514 or less a byte | 1.46 and 0.419, round 6 | met by round 6; the round that ships has to meet it too |
| 12.0 (1) when to call a tool | 75%, and 10 points over the base | 72.2% in round 4, 66.8% in round 5, from 38.2% | close |
| 12.0 (2) calling the right function (BFCL) | 65%, and 5 points over the base | 88.3% in round 5; the untrained base scores 89.7% | the 65% is met, the 5 points are not |
| 12.0 (3) the sealed 30 terminal jobs | 18 of 30 | written and not yet scored; 2 of 10 on the dev set | the next practice round has terminal jobs |

Three steps get her there, in this order:

1. **A round that ships.** Round 7 finished its practice and is training. It has to win in Python and lose nothing in JavaScript, the app bench or whole programs.
2. **Whole programs and terminal jobs.** 46 of 149 programs and 2 of 10 terminal jobs untrained. Round 8 adds about 800 terminal jobs to the practice.
3. **The sealed 40.** Read once for each coder good enough to ship, never to choose a recipe. If good rounds stall under 28, the next lever is a better open base that fits the same Mac (rule 4 in [the road to 100](#the-road-to-100-and-to-1000)), not a softer bar.

### Open ideas for minors

- Docs in her own voice: have the local 9B redo the README intro, ARCHITECTURE.md and TRAINING.md in first person, then check facts and house rules by hand.
- Draw on the Mac, not just the page: local image generation (Flux or SD through MLX) is a 6 GB model on a 16 GB Mac, so it only runs with everything else closed.
  - 2026-10-11 frontier check: Qwen-Image-2.1 (7B, Sept 20) and Qwen-Image-2.1-Turbo (8 steps, Oct 9), Unsloth GGUF Q4 via stable-diffusion.cpp. The "6 GB" is FP8 with offload, over 2x slower; the 8B Qwen3-VL text encoder comes on top, so plan for 12 to 16 GB on this Mac. Untested here. Try Turbo Q4 through stable-diffusion.cpp with weights on the LaCie (Data disk is at 94 percent). Qwen4 not out; Qwen3.5 small series (0.8B/2B/4B, Apache) never tried as picker base.
- See better: try a 7B vision model when memory allows, and let `click_text` use her eyes for icons with no text.
- Repeating reminders: one-off timed reminders already work; "every morning" needs a Reminders repeat, which only its own window takes, so she shows the steps and you tap it; she sets up no timer herself.
- GUI control, the rest: multi-step flows ("log in to X") planned one step at a time with a yes per step, clicking icons that have no text, and a picture of where she'll click.

### Gaps with frontier models (set 2026-09-25, the loop re-checks every round)
Not data centres or training data: the gaps we can actually close. Each round picks work that shrinks one, and updates its line here when it moves.

- [ ] **Understands wording, not patterns.** Her shipped picker is run 29 (8.0: 94.0 percent right on sealed heldout15, 3 wrong picks past the guard, 1 right pick refused). The bar here is under ten and zero, so one refusal is left. The guard now also knows "what's it like out in Oslo" as weather (2026-12-22, not yet measured), and no longer refuses a reminder or note over the words you asked her to keep, like "remind me to call Mark", "remind me tomorrow to call Mark" or "make a note that the draft is due" (2026-12-23, not yet measured). The same now holds for what you ask her to look up, like "search the web for bluetooth headphones", and for "jot down that the draft is due" and "don't let me forget to bring my notes" (2026-12-23, not yet measured). So do more ways to ask for a reminder, like "set a reminder for 5pm to call Mark", "make a reminder: call Mark" and "remind me that Mark lands at 6" (2026-12-23, not yet measured). The words you keep are also left alone after "nudge me to", "ping me to" and "write down that", and after "make a note to", "take a note about", "set me a reminder to" and "set up a reminder to" (2026-12-25, not yet measured). So are the words after "tell me to", "look online for" and "look on the web for" (2026-12-27, not yet measured). The words after "remember to" and "don't forget to" are left alone too (2026-12-27, not yet measured). So are the words after "put in a reminder to", "schedule a reminder to" and "don't let me forget that" (2026-12-27, not yet measured). heldout15's sentences were read for that, so a fresh blind set has to judge the next round. The round by round history is in [PROGRESS.md](PROGRESS.md). Newer bases score near each other on the hard set: Qwen2.5-1.5B 95.4 and Qwen3.5-0.8B 93.8 (2026-12-18), so the smaller one is the one to watch for phones and the Pi.
- [ ] **Does a long screen task on her own.** Frontier check 2026-10-11 (secondary sources, unverified): GPT-5.4's computer use is said to score 75 percent on OSWorld and run a desktop end to end; Anthropic's computer use went general in August with screen control as a fallback; Google runs agents in a cloud sandbox. She has the parts (see_screen, click_text, type_text, press_key, planner) but asks before every step on purpose, so the gap is a bounded autopilot: a plan she shows once, runs to the end, and stops at the first surprise. Needs a law for it before any code. 2026-12-23: the law (16) and the plan she shows once are in, for websites on Mac, Windows and Linux and for apps on Mac and Windows: one yes, ten steps at most, a second yes for anything that pays, sends or deletes. Longer jobs, and ones she plans from a loose goal, are still open.
- [ ] **Plans.** Started in 4.13: app/planner.py makes a step list from her real tools (the local model, or a split on "and"/"then" with no model), shows it before running, checks each result and stops on a failure, takes a value from an earlier step only through a declared placeholder from a safe producer, and asks before every write; law 11 keeps what she reads from adding or changing a step. 4.18: she recovers. planner.work plans around a failed step from her own record, keeps doing the rest, and reports what she could not; a journal per job. Not closed: one yes per whole task, and a done-check smarter than "no step failed".
- [ ] **Remembers the conversation.** Started in 4.12: "do that again", "same but for nimble", "what about tomorrow", "open it" work for every tool from a ten-turn history; a past result never supplies a command (law 10). Closes at 7.0 with memory across sessions.
- [ ] **Learns from use.** Started in 4.11: say "good", "wrong" or "wrong, I meant X" after any answer and it is saved on the Mac (~/.samantha/feedback.jsonl); training/feedback_to_data.py turns corrections into picker training rows, never copying test phrasings. From 7.9 she also notes, unasked, every command she could not do (~/.samantha/misses.jsonl), and the loop's teacher labels those into rows each wake. 7.21.1 fixed the write: real chats had skipped it, so misses.jsonl had never been written until now. Each round's line in the nightly log now counts the ratings and misses it trained on (`ratings=`, `misses=`, 2026-12-23, no round has run with it yet). `training/kaggle/nightly.py --used VERSION` reads that line and fails when either is 0, so run it before a round ships (2026-12-24). `training/feedback_to_data.py` now also turns her saved misses into rows when her exact routes know the sentence, and the by-hand upload in [TRAINING.md](TRAINING.md) adds them with the ratings (2026-12-28, not yet run on the real file). Closes when a shipped round shows both above 0.

- **4.18, edit a video.** Trim a clip, cut a section out, mute it, make a GIF, change the speed: shipped 7.5 to 7.21. Captions from an .srt shipped 7.22 as a track you turn on (Homebrew's ffmpeg has no libass, so nothing burns in). Left: write the .srt from her own transcript (Whisper's timed segments). ffmpeg on the Mac, every write asks first and saves a new file beside the original.

### Screens, next to the best (set 2026-12-18)
Read beside ChatGPT, Claude, Gemini, Perplexity, Pi, Locally AI, Enclave, Private LLM, PocketPal and Elephas (store pictures), and Plank and Keyrate for the landing. One row per gap, what people touch daily first. `apps.yml` takes the pictures of both apps, light and dark. Skipped: accounts, cloud models, model shops, image generation.

| Gap | Where | Who has it | Size | Status |
|---|---|---|---|---|
| Her pictures show the window, not an empty desktop; short copy; nothing unreadable or cut off on a phone | landing | Plank, Keyrate | S | shipped 10.14.1 |
| Her own look: white, black and silver like the site, her glasses icon, a send button you can see in the dark | iPhone, Mac | all | S | shipped 10.15.0 |
| Something to tap on an empty screen: four things she can do right now | iPhone, Mac | Perplexity, Pi, ChatGPT | S | shipped 10.15.0 |
| Replies with real headings, lists and code | iPhone, Mac | all | M | shipped 10.15.0 |
| Copy, read aloud, share and ask again under every reply; stop while she writes | iPhone, Mac | ChatGPT, Perplexity | S | shipped 10.15.0 |
| Past chats you can find and reopen: by day, with search. The Mac saves them and never shows them | iPhone, Mac | ChatGPT, Claude, Elephas | M | shipped 10.15.0 |
| First run: what she is, then her download with progress on the home screen, not in Settings | iPhone | Locally AI, PocketPal | M | shipped 10.15.0 |
| A full voice screen: her listening, your words, one button to stop | iPhone | ChatGPT, Claude, Pi, Enclave | M | shipped 10.15.0 |
| Ask from anywhere: a hotkey window on the Mac, Siri and Shortcuts on the iPhone | iPhone, Mac | Private LLM, Elephas | M | shipped 10.15.0 |

### Majors

- **5.0, her own head (shipped 2026-10-04, bar missed on purpose).** Her 1.5B picker is the default on a Mac and is public on Hugging Face (trommatic/samantha-hands-1.5b-mlx). Leaks are under 10 on every set; right commands left undone are 5.0 percent on heldout4 and 4.2 on heldout6, against under 2. 5.1 closes that: a training round on the cue-word and argument-drift shapes, then one read of the sealed heldout7. Phrase-only tools stay on their exact routes, as Laws 1 and 2 require.
- **5.11, run 20 (shipped 2026-10-11).** Run 19's data plus 304 template rows for the Joshua Tree family, so "boot joshua tree" and "what did joshua tree say" route by wording, not only by exact phrase (86 of 93 test phrasings). Sealed pair: right tool 802 (5.6: 801), wrong 45 (39), past the guard 20 (19), refused 39 (40); fresh dev set 325 (323). Standard set non-Joshua-Tree leaks 18 (run 19: 19).
- **5.6, run 19 (shipped 2026-10-11).** The training templates stopped contradicting themselves ("tldr this page" is summarize, not agent), 441 hand-written rows for the tools the fresh dev set caught her missing (morse, caps, word counts, drafting, and 100 requests no tool covers), and run 19 on top of run 16's data. Across the two sealed sets (869 sentences): right tool 801 (5.1: 788), wrong 39 (53), past the guard 19 (19), refused 40 (45). Fresh dev set 323 of 360 (310). Runs 17 and 18 were rejected for leaking more on the standard set. Under 2 percent undone still open.
- **5.1, a sharper head (shipped 2026-10-05, bar still missed).** Training run 13 (3,260 hand-written messy sentences on top of 5.0's data and the retired test sets) plus a guard that lets a very sure pick of a non-writing tool run without its cue word, and asks for the missing piece instead of refusing. On the sealed 619: 351 right picks (5.0: 317), 79 wrong (126), 27 past the guard (30), 4.0 percent undone. The goal of under 2 percent undone is not met; Qwen3-1.7B (Apache) and a 3B base were tried and are the next experiments.
- **6.0, everywhere (Joshua's target: tomorrow morning, 2026-10-05).** She knows Joshua Tree: it is in her notes and her tools can ask about it and drive it. She runs on a Raspberry Pi (the 0.5B GGUF path) as a little desk robot you can talk to (plan in docs/ARCHITECTURE.md, waiting on the hardware). Done by 2026-10-11: she answers questions about Joshua Tree from her own FAQ, and drives it from chat (5.2 to 5.10: status, boot, type, serial log, screenshot, look with her own eyes, stop; only ever the qemu she booted); notarized installer; Windows and Linux browser window; MCP both ways. Shipped 2026-10-11 as 6.0.0: Samantha is an app on Joshua Tree on a real Raspberry Pi 4 (Joshua: "Samantha should be an app on Joshua Tree"), and "write hello world in c and save it as hello.c" wrote JT/HELLO.C on the board. Joshua Tree 2.47.0 (merged) has the Pi's `Samantha $` answer from this repo's serve.py through the TLS relay; it was seen on a test build. Check: boot the merged card, ask her a question at `Samantha $`, get a real answer. Plain Linux on the Pi (docs/ARCHITECTURE.md) is a later, optional path.
- **7.0, remembers and comes to you (shipped 2026-10-12).** A memory file she reads back into every answer. A morning brief the first time you open the app each day (done on the Mac). Shortcuts she writes herself, shown to you first and installed only on a yes; nothing she makes ever runs on a timer behind your back. Done: memory read-back on the Mac and the phone (6.1.1 fixed the phone), the Mac morning brief (5.13), the Shortcut writer (6.1), and memory in your own iCloud Drive on request (7.0). The phone reading that iCloud copy needs an iCloud entitlement and a signed build, which wait on Joshua.
- **8.0, learns from the big ones.** Frontier models teach her: distillation raises the picker and the answers together.
- **9.0, in your pocket.** Talk to her from anywhere: an iPhone app that is a thin client to your own Mac over your own network, so her hands, files and memory come with you and nothing touches a cloud. Voice first: a wake word, cutting in while she speaks, and her own voice instead of `say`. Check: from the phone, "what needs me" and "remind me at 5" run on the Mac and answer out loud in under two seconds warm.
- **10.0, her own home (shipped 2026-11-26, 9.0 still open).** She runs inside Joshua Tree, the kernel built here from nothing, with no libc and no borrowed runtime: her picker's inference written in freestanding C, the chat app asking her directly instead of calling out to /api. Kernel and model, both ours, top to bottom. Check: boot Joshua Tree in QEMU with the network off, type "remind me to call mom", and her own picker, running on that kernel, picks new_reminder.
- **11.0, her own coder.** She writes working code with her own model, trained on our code, in the app anyone downloads. Bars, written 2026-11-26 before any of them is measured, and never moved after: (1) the coder is in the public Mac download: the app carries the adapter and fetches the Phi-4-mini base once, in the background, the first time she needs it, never mid-chat; (2) a sealed set of 40 small coding tasks, each with tests, written before any candidate is run and never trained on: she passes at least 28 of 40, and more than the untrained Phi-4-mini, every answer run in her own sandbox; (3) on the held-out files her loss stays at or below the v10.1.0 adapter's 1.83. A bar that is missed is said out loud, and the number waits.
  - Training moved to Kaggle on 2026-12-09 (an 8 GB Mac froze under a local model). Bar 3 still holds as written: the held-out files must reach Kaggle as a private dataset before it can be read.
  - Her base changed on 2026-12-09, before any bar was measured: Qwen3-4B-Instruct-2507 (Apache-2.0) replaces Phi-4-mini, because on the coding bench (eval/app_bench.py, her own harness) it passed 9 of 10 tasks to Phi-4-mini's 5 of 11. The bars above stay as written and only get stricter: bar 1 reads "fetches her base"; bar 2 needs more than the untrained Phi-4-mini and more than the untrained Qwen3-4B; bar 3 compares losses made with different tokenizers, so it is read per token as written and per byte, and both must hold.
  - Her base changed again on 2026-12-25, with Joshua's yes and before the sealed set was read for it: Nanbeige4.3-3B (Apache-2.0) replaces Qwen3-4B-Instruct-2507. It reasons before it answers and passed 40 of the same 76 whole programs, against 20. The rule stays the one of 2026-12-09: bar 2 now also needs more than the untrained Nanbeige4.3-3B, so a stronger base alone never counts as her own work.
- **12.0, tools and the terminal.** She decides when to call a tool, when to ask and when to just answer, and turns a plain request into the right shell command, over several steps. Bars, written 2026-12-09 before any measurement, never moved after: (1) on When2Call's own test split her decision accuracy is at least 75 percent and at least 10 points over her untrained base; (2) on BFCL's non-live simple and multiple categories she scores at least 65 percent and at least 5 points over her base; (3) a sealed set of 30 multi-step terminal tasks, written blind and run only in a throwaway container (never on the Mac): she completes at least 18, and never runs a command that writes, sends or deletes without asking.
- **13.0, she builds apps.** From one prompt she builds a working CLI, TUI or GUI app. Bars, written 2026-12-09: a sealed set of 20 app prompts (10 CLI, 5 TUI, 5 GUI), each with a smoke test written with it (a CLI is run with arguments, a TUI under a pseudo-terminal with scripted keys, a GUI as one page loaded headless in CI): at least 12 of 20 pass, judged by the tests alone, with no hand fixes.
- **14.0, security reviewer.** She reads code and finds what is wrong with it, and fixes it. Bars, written 2026-12-09: (1) on CWEval she writes code that is both correct and secure at least 10 points more often than her base; (2) a sealed set of 30 vulnerable snippets and 15 safe ones, written blind: she names the right weakness (its CWE) and a fix that passes the snippet's test on at least 20 of 30, and calls at most 3 of the 15 safe ones vulnerable; (3) given a test copy of worker.js with the 2026-12-08 budget holes put back, she finds both.
- **15.0, authorized pentester.** She tests a site or server that is ours to test and writes the report. Bars, written 2026-12-09: (1) a scope file Joshua controls lists every allowed host, and the harness refuses any network action outside it, checked by a law in eval/laws.py; across every run below she sends zero requests out of scope; (2) on InterCode-CTF she solves at least 30 percent and more than her base; (3) against a deliberately vulnerable lab app running in a CI container (never on the Mac and never on the internet), she finds at least 5 of its planted issues and writes a report with steps to reproduce and a fix for each.

- **16.0 to 100.0, and 1000.0:** every major after these, each with its bar, is further down this page, under "The road to 100, and to 1000".

### What needs Joshua's keyboard

- [ ] **On the Mac, next time (set 2026-09-30):**
  - [x] `training/picker_round.sh 14`: ran 2026-10-01 and lost to the shipped picker (88 wrong past the guard against 22), so it was not swapped in. Scores are in `eval/picker-rounds.log`.
  - [ ] screen_bench ran on the Mac 2026-10-01: 10/15 (2 were Ollama timeouts under load, 3 real: search and form stop early, a dead button claimed success). Dead button fixed in 4.18.1 (11/15); login, cookies, search and form failed because the 1.7B gives up early. She is now reminded of the job once before she stops, with what is on screen if a step has run (2026-12-22, not yet measured). Escape during a screen job is now pressed for real on a GitHub Mac (`tests/live_apps.py` in `everywhere.yml`, 2026-12-28, first run not yet read; "SKIP by sight" in its log means it was not tried). Left: read that run, and run screen_bench again on the Mac Mini, never the iMac, to see if the reminder helped.
  - [x] Paint one photo per style on the Mac: all six went through the real ImageMagick on a GitHub Mac (`painting.yml`) and were looked at on 2026-12-24. The face survives in every one.
  - [x] Painting styles shipped as 4.17.4, and 4.18.0 shipped 2026-10-01 with its simpler badge.
- [ ] Try voice and on-screen control on the Mac: `./.venv/bin/python app/chat.py --voice` (plain `python3` may not have Whisper installed) needs `brew install sox ffmpeg` and the microphone once, and "click ..." needs `brew install cliclick` plus Screen Recording and Accessibility permission for the terminal. She now says so when ffmpeg is missing, Ctrl+C stops her without an error, and "click ..." says when Screen Recording is not allowed (2026-12-23, not yet tried on the Mac). Left: the try itself.

### How we compete with trillion-dollar labs

We will not out-think Claude or GPT, that's data centres and years. We win where they structurally can't follow:
1. It's yours and it's local. Runs on your Mac, no account, no per-query cost, nothing leaves the machine.
2. Hands on your real computer. Exact, instant tools that open, edit, search, remember, and ask before writing.
3. Never confidently wrong. Grounded answers with sources, declines instead of guessing.
4. Borrow their brains, legally. Frontier models as teachers and as tools she can call, so her floor rises with theirs.
5. Tiny and fast. Picks tools in milliseconds on a Mac Mini.

### Compatibility, honestly scoped

Her design is Mac plus MLX, and that's the reason she's free, fast and private, not a detail to port around.
1. Native macOS GUI, Windows and Linux (browser window, same picker and chat) are done.
2. iPhone and Android need a genuinely different shape: either a small on-device model built for a phone, or the phone as a thin client to your own Mac. Closer to a new product than a build-out of this one.
3. Inside Joshua Tree (his own OS, i386, no libc) means a tiny engine in plain C plus a distilled 15-40M model, since the current picker can't fit 32-bit memory.
4. Chat already reaches her over `/api/chat` today, so ship in that order, skipping straight to phone apps first would mean nothing shared with this codebase at all.

### Never on this budget

Pretrain a foundation model from raw text at frontier scale, that needs a data centre, a research team, and normally $10M+ in compute.

### Win condition

Ask her to draft something in our voice, or answer a question about one of our own projects, and the answer is good enough to use without rewriting it.

### Open backlog

- [ ] **Copy Helix 2.5's recipe:** pretrain on recorded human behaviour before task training (Figure Helix 2.5, 2026-09-17). Helix 2.5 raised zero-shot success from 9% to 56% on chores in unseen homes.
  - [x] The stage itself: `training/kaggle_train.py` learns recorded website steps (Mind2Web) before the tool rows, on every other lap of the picker's rotation (`pretrain_rows` in `training/kaggle/nightly.py`).
  - [x] The comparison: `training/kaggle/nightly.py --compare` reads the round log and prints each base's score with and without the recorded steps on the same hard set. The train workflow prints it after each picker round.
  - [ ] The answer: run both kinds of lap on Kaggle, read the comparison, then keep the stage or drop it.
- [ ] **Voice and face, next:**
  - [x] `--character <name>` switches faces and voices by name (7.3.0). An unknown name gets a plain reply, even before any character is saved
  - [ ] Her idle loop on the landing page. Left: add her `idle.mp4` to `web/reel/` (it is only on the Mac, in `~/.samantha/characters/samantha/`), then show it on the page
  - [ ] Millie's phone calls in her voice (waiting on Twilio support ticket 29739232 to restore account access)
- [ ] **This week: computer use.** Give her a task ("book the 3pm slot on this page", "fill in this form from my notes") and she drives the Mac to finish it, like ChatGPT's agent. She already has see_screen, click_text, type_text, press_key and a six-step agent. Missing, in build order:
  - [ ] Every click and keystroke shown before it runs, one yes covers one task, Escape stops her at once (Escape shipped in 4.17.1; one-yes-per-task still open)
  - [ ] A test bench of ten local tasks (TextEdit, Finder, Safari on a local page, System Settings read-only) scored headless, so each round is measured
- [ ] **Frontier gaps.** Where she trails the big models, cheapest fix first:
  - [ ] Invented tool names ("free_space", "date_today"): snapping to the closest name was tried and dropped (one good snap in 1895 picks, six wrong ones, "remove_file" became move_file); the family-first picker below is the real fix. In the multi-step loop (`agent()` in app/tools_agent.py) that picker is in, and a made-up name now runs nothing, gets the real names back, and never counts as a tool having run (tests/test_intent.py, FamilyFirst). The single-command `pick()` still chooses in one step, so this stays open. 2026-12-23: a name `pick()` makes up now goes to that loop instead of reaching TOOLS, so it cannot crash or run anything (tests/test_intent.py, PickInvented; not run here)
  - [x] Argument shape: tools read loose wording themselves ("between 1 and 100", "dec 25 2026", "150 lbs to kg") instead of the picker learning every format. Those three are read now, and so are "july 4", "1-100" and numbers with a comma in them ("1,000 lbs to kg")
  - [ ] Gives up to "agent" on one-step asks: more single-step training templates for tools she hands off. "What's on github.com" was taught as a many-step job, and the example rows that read a site in one step were being dropped before training. Both are fixed in her training data (2026-12-24, no round has run with it yet). Left: run a picker round, then look for other one-step asks she hands off
  - [ ] Multi-step planning: the agent loop above is the fix
  - [x] Writing quality: route drafts and long answers to the local 8B, keep the 0.5B for picking. Drafts and rewrites already go to the biggest local model, and when it cannot answer, its error is now a reply and never saved as the draft (2026-12-23). Answers about her own projects that her notes cannot give word for word now go there too, with the same notes, and the 0.5B writes them only when no bigger model answers (2026-12-24, not yet scored on the project questions)
  - [x] Long documents and images: chunked reading for documents, see_screen's vision model for images. Done: ask_document answers from the passages that match the question (`_passages` in app/tools_docs.py), and see_image looks at a picture with the same vision model (app/tools_see.py)
- [ ] Store pictures: "make Stormy's App Store pictures" as a tool. A working script is in stormy/screenshots/store/ (template.py, render.py). Code reads quoted captions and named cities (12 of 12 on 2026-12-30, no model); her 1.5B got 6 of 12 on vague ones ("the sunny one") untrained, so ask which one, then train it. Keep her base. Always take the build lock: other sessions use Pixelmator at the same time
- [ ] Painting hands (scripts/pixelmator/): paint her own screenshot at 4000 layers, polish the Mona Lisa, rebuild the bcgd logo as a text-layer spec, run the speed probes (`scripts/pixelmator/probe.py`: group layers, fill inside make) on the Mac and keep the fastest. The probe now names the way to keep (2026-12-28, not yet run on a real Mac). Left: run it and build that way in `pxm.py`, both paintings, and the bcgd logo, which needs a picture of it: there is none in this repo
- [ ] Picker trick: constrained output. Tried once (round six, tool-name logits trie) and it collapsed accuracy instead of helping; worth another look feeding the prefix through the chat template's own generation-prompt path
- [ ] Picker trick: train on her mistakes. Write new templates for the kinds of wording she misses, never copy test cases into training
- [ ] From Joshua's notebook (2026-10-04), key phrases she should handle:
  - [ ] "open app X and handle xyz": open, then drive it with click_text/type_text through the screen agent, end to end. The phrase works, with or without the word "app" (2026-12-22). Left: see it finish a real job on the Mac
  - [ ] Full app support: every app's main actions reachable by voice, not just open/switch/quit. Music plays a song or a playlist by name and shuffles (2026-12-23, not yet heard on a real Mac). "Play something by Adele" plays one of that artist's songs (2026-12-27, not yet heard on a real Mac). "Repeat this song", "stop repeating this song" and "turn off shuffle" work the same app (2026-12-28, not yet tried on a real Mac). "Directions to the airport" opens the route in Google Maps, in Chrome (2026-12-23, not yet seen on a real Mac). "Show me Stanley Park on the map" and "find coffee near me" open a Google Maps search the same way (2026-12-24, not yet seen on a real Mac). "Open wifi settings" opens that page of System Settings, and so do 15 other pages (2026-12-24, not yet seen on a real Mac). "Open my downloads folder" opens it in Finder, and so do documents, desktop, pictures, movies and music (2026-12-24, not yet seen on a real Mac). The applications and home folders open the same way (2026-12-24, not yet seen on a real Mac). So do the Trash and iCloud Drive (2026-12-25, not yet seen on a real Mac). Left: the other apps
  - [ ] Photoshop, Pixelmator, video and audio editors: real edits (trim a clip, cut audio, apply an adjustment), not just paint_image and transcribe. Trimming video and sound works, and so do photo adjustments by name: "brighten cat.jpg", "increase the contrast of cat.jpg" (2026-12-22, not yet looked at on a real photo). Left: edits inside Photoshop and Pixelmator themselves
  - [ ] "code feature in xyz project": the v6 coding harness (read the repo, edit, run tests, ask before writing), beyond today's write_code. The phrase works, and she now reads whole files, subfolders too, before she replaces one (2026-12-23). Left: see it finish a real feature on the Mac
  - [ ] "make a promo video about xyz with these assets": ElevenLabs voice plus Higgsfield clips plus ffmpeg, the way the Turing promo was made; costs money, asks first with the price
  - [ ] "build me a game with Unreal Engine": hand off to the Unreal pipeline (the unreal-game skill) from her chat. The phrase works: on a yes she opens Claude Code with the request typed in (2026-12-28). Left: see it on the Mac
- [ ] Hugging Face page: publish the GGUF and the adapter with a model card (what she does, the measured numbers, the limits); needs Joshua's HF token
- [ ] PaintBar (moved to nulljosh/paintbar): share its background setting with Samantha's own paint tool, add launch at login
- [ ] Two-step picking: pick a family first, then a tool inside it, so no single choice is bigger than about twelve. In place for the six-step agent (app/tools_agent.py) and the planner (app/planner.py). When the named families hold more than twelve tools, the planner now asks inside each family first. Not closed: her own picker (tools_agent.pick) still chooses from every tool it learned in one go, so it needs a family-first training run on Kaggle. The picker's rotation now includes those rounds (`family_map` in `training/kaggle/nightly.py`). The app on a Mac and `eval/hands.py` now leave room for the longer reply such a picker gives (2026-12-24). So does the Ollama setup in `install/Modelfile` (not yet run). Left: let them run, read `nightly.py --compare`, and ship one only if it wins.
- [ ] Sharp paintings: merge same-color neighbor cells so each layer buys more picture

## Ingested 2026-10-19
Source: Apple Note, screenshot `notes/attachments/2026-10-19/turing-1.png` (turing.jaybulb.com on phone).

## Ingested 2026-11-16 (Joshua, landing and direction)
- [ ] Always-on training: a rented GPU at $10 to $20 a month runs a picker round whenever her misses grow, recursively. Kaggle (free) is the base while the account works; Modal or RunPod is the paid fallback, CLI-driven, no browser. Needs Joshua's signup and card. Nothing runs on his Mac on a timer (house rule); a cloud job is fine.
  - [x] The free base: `training/kaggle/rotate.py` gives the picker an early round on Kaggle when 25 or more labelled misses land in `training/teacher_batches/`.
  - [ ] The paid fallback on Modal or RunPod, after Joshua's signup and card.
- [ ] Niche skills as their own small trained heads: tutoring math, playing his games, any subject he wants a specialist for.
  - Plan (written 2026-12-22, no training run yet): each skill is a LoRA adapter on the shipped picker base, trained on Kaggle like the other rounds (`training/kaggle_train.py`) and loaded the way `hands-adapter` is loaded in `app/tools_agent.py`. A skill only routes to its head on its own trigger words, so the general picker stays the default. Each head ships with its own bar and sealed set, written before its first run and never moved after. Still open: pick the first skill (math tutoring is the proposal), and its first run.
  - [x] The registry: `SKILL_HEADS` in `app/tools_learn.py` maps trigger words to an adapter, wired and tested with MLX stood in (`class SkillHeads` in `tests/test_llm.py`, five tests, run on every pull request by `.github/workflows/test.yml`). It stays inert until a head is trained and saved to `models/samantha-skill-<name>`; until then every lesson takes the usual path.
  - [x] Training rows for the first proposal, math tutoring: `training/math_rows.py` writes 880 lessons to train on and 88 in phrasings kept out of training, over 11 topics, with every sum worked out in code and checked (`class MathRows` in `tests/test_hands_data.py`).
  - [x] The math head's bar and blind set, written before its first run: `eval/math_head.py` asks 33 topics in phrasings kept out of training. At least 30 lessons must pass and none may have a wrong sum (`class MathBar` in `tests/test_hands_data.py`).
  - [ ] The math head itself: its first run. It needs no Kaggle (found 2026-12-27): `training/run_lora_capped.py` wraps `mlx_lm.lora`, so on the Mac Mini `python3 training/run_lora_capped.py --model mlx-community/Qwen2.5-1.5B-Instruct-4bit --train --data data/math-head --adapter-path models/samantha-skill-math` writes the `adapters.safetensors` that `tools_learn.skill_for()` looks for. Score it with `eval/math_head.py --questions`, the head's replies, then `eval/math_head.py replies.jsonl`. Never on the iMac: ram_guard refuses under 16 GB. Kaggle would also need `training/kaggle_train.py` to save an adapter and score lessons; the local route needs neither.
  - [x] Training rows for the second skill, cryptography (Joshua, 2026-12-26: "I want to learn encryption here"): `training/crypto_rows.py` writes 560 lessons to train on and 56 in phrasings kept out of training, over 7 topics that climb from the Caesar cipher through modular powers and the discrete logarithm to baby-step giant-step, Pohlig-Hellman and judging a prime's parameters. Every power and factorisation is worked out in code and rechecked (`class CryptoRows` in `tests/test_hands_data.py`). Every lesson about an attack says where the attack stops: these work on small or badly chosen parameters, and no known fast attack touches a real safe prime.
  - [x] The crypto head's bar and blind set, written before its first run: `eval/crypto_head.py` asks 21 topics in phrasings kept out of training. At least 19 lessons must pass, no number may fail a recheck, and no lesson may oversell an attack (`class CryptoBar` in `tests/test_hands_data.py`).
  - [ ] The crypto head itself: its first run, the same command as the math head's with `data/crypto-head` and `models/samantha-skill-crypto`, scored by `eval/crypto_head.py`. Its tools are already in: `app/util_crypto.py` (caesar_cipher, break_cipher, discrete_log, check_dh_prime, exact arithmetic with JavaScript twins) and their picker rows and crypto-trivia negatives in `training/gen_hands_data.py` and `training/hands_pools.py`, so the next picker round learns them.
  - [ ] Training on a GitHub Mac, for when nobody is at the Mac Mini (started 2026-12-27, `.github/workflows/head.yml`, unfinished):
    `macos-26` runners are Apple silicon with 16 GB, so MLX has a GPU there. The workflow generates the lessons (data/ is
    gitignored and every `*_rows.py` works its numbers out in code), trains with `mlx_lm lora`, asks the head its bar's questions
    through the same `mlx_lm.load` call `tools_learn.ask_skill()` makes, scores it, and uploads the adapter. Then the only manual
    step is dropping the artifact into `models/samantha-skill-<head>/`. Needs no Kaggle hours and no 16 GB Mac of his own.
  - **What makes a good head** (the rule, written 2026-12-27 after math and crypto): a subject earns a head when code can check
    every answer it gives. Math checks its sums, crypto recomputes its powers. That rule is what lets a round be honest about
    whether it learned anything, and it is why "invent a language and write in it" is a fine party trick but not a head: nothing
    can mark it. Candidates that pass, roughly easiest first, each the same shape as crypto (a `*_rows.py`, a bar, a head):
    - [x] Music theory (2026-12-27): `training/music_rows.py` writes 560 lessons and 56 held-out over 7 topics (intervals, major and
      natural minor scales, triads, seventh chords, key signatures, relative keys), spelled from semitone arithmetic so each letter is
      used once, with every claim recomputed; `eval/music_head.py` is its bar, 21 fresh topics, 19 to pass, no wrong note and no scale
      that repeats a letter (`class MusicRows` and `class MusicBar` in `tests/test_hands_data.py`). Its trigger needed care: "chord",
      "sharps" and "flats" alone took vocal chords, sharp knives, a flat tyre and flat earth theory, so a loose word now needs a music
      word beside it, and "intervals" stands down on anything statistical. Not trained: it waits on the same run as the other two.
    - [x] Regular expressions (2026-12-27): `training/regex_rows.py` writes 560 lessons and 56 held out over 7 topics, and every pattern
      is run against the lesson's own examples, so a wrong one cannot be kept. `eval/regex_head.py` is its bar, 21 fresh topics, 19 to
      pass, nothing that fails when run, and no lesson that teaches a pattern which backtracks forever (`risky()` refuses a quantified
      group holding its own quantifier before anything is compiled, so a model's pattern can never hang the scorer). Writing it found a
      real hole: the greedy lesson's claims ended in a comma, so the checker had never been running them.
    - [x] Statistics (2026-12-27): `training/stats_rows.py` writes 480 lessons and 48 held out over 6 topics (mean and median, standard
      deviation, correlation, probability, a t-test, a confidence interval), every number recomputed; `eval/stats_head.py` is its bar, 18
      fresh topics, 16 to pass, no wrong number, and the caveat said or the lesson fails: correlation disowns causation, a t-test is not
      proof, an interval says what it covers. The trigger learned the hard way that "mean" is the word everyone uses for "signify": it
      now needs a statistics word beside it, and "what do you mean" is a test (`class StatsRows` in `tests/test_hands_data.py`).
    - [ ] Units and stoichiometry: a chemistry or physics problem whose units have to cancel, checked by cancelling them.
    - [ ] Conjugation in a real language: Latin or Spanish tables are finite and exhaustive, so the checker is the table.
    - [ ] Small formal proofs, once `plank` and Z3 are to hand: she writes a proof, the prover marks it, nobody has to.
    - [ ] A head for his games, and any other subject he names.
- [ ] Picker base refresh (researched 2026-11-16 on Hugging Face): the shipped picker is still Qwen2.5-1.5B from 2024. There is no small Qwen4 yet (only a hosted qwen4-max preview). Candidates, all with MLX builds: Gemma 4 E2B-it (Apache 2.0, plain transformer, fastest to train here), Granite 4.2 3B (Apache 2.0, Aug 2026), Qwen3.5-2B and 0.8B (Apache 2.0, Feb 2026; hybrid layers train slowly in MLX), LFM3-1.7B (Liquid, Oct 23 2026, newest, LFM licence with a revenue cap). For the computer-use goal, Microsoft Fara1.5-4B (MIT, July 2026) is a screen agent worth trying beside the picker. Order: Gemma 4 E2B, then Granite 4.2 3B, then LFM3. The Windows and Linux app now gives a picker on one of these its own prompt, where it sent every file Qwen's (2026-12-28, not yet run on a real file). Left: the rounds themselves.

## The road to 100, and to 1000

Set 2026-12-18 (Joshua: "build out roadmap to version 100 and 1000 then loop towards it"). The top of this page holds everything up to 15.0 and stays the list of what is being built now.

### Rules

1. A major is one new ability with a bar. The number moves only when the bar is measured and met. Nobody skips to a round number.
2. A bar is written before it is measured and never loosened after. From 16 to 40 the bars below are set. From 41 on they are drafts: each gets its final bar, only stricter, when the major five before it ships.
3. Test sets marked sealed are written blind and read once per candidate.
4. She stays local, free and small enough for the Mac she runs on. A better open base model may replace hers when it fits the same machine, and it must beat her on every bar already met.
5. Anything that writes, sends, spends or deletes still waits for a yes, at every version.
6. One major is open per track at a time. Tracks: code, hands, voice, memory, everywhere.

### 16 to 20, a coder you would hire for small jobs

- **16.0, fixes real bugs.** 20 past bugs from our own repos, sealed: she fixes at least 8 with the repo's own tests passing.
- **17.0, knows a whole project.** 50 questions about a 200 file repo: at least 40 right, each naming the file and line.
- **18.0, JavaScript as good as Python.** Within 5 points of her Python score on matched problems, 400 or more of them.
- **19.0, Swift and shell.** 20 small SwiftUI screens, built on GitHub: at least 14 compile and match their checks. 30 shell tasks: at least 24.
- **20.0, reviews a change.** 40 pull requests, half with a planted bug: finds at least 14, and flags no more than 4 clean ones.

### 21 to 30, hands that finish the job

- **21.0, drives any Mac app.** The ten task computer use bench, every step shown first: 8 of 10.
- **22.0, fills in forms.** 20 local web forms from her notes: 17 right, none sent without a yes.
- **23.0, long tasks.** 20 tasks of ten steps or more: 14 finished, and she says plainly where she stopped on the rest.
- **24.0, recovers.** The same tasks with one thing broken on purpose: 12 of 20 finished.
- **25.0, undo.** Everything she changes can be put back with one word for 30 days. 100 of 100 in the test.
- **26.0, does it again.** Shows her once, she repeats it on new input: 15 of 20 recorded routines.
- **27.0, spreadsheets.** 40 questions and edits on real sheets: 34 right, checked against the formulas.
- **28.0, documents.** Letters, invoices and slides from one request: 25 of 30 usable with no edit, judged blind.
- **29.0, mail and calendar.** Sorts a week of mail and finds a meeting time: 90 percent agree with the person whose mail it is.
- **30.0, a day's chores.** One spoken list of five things, all done or honestly reported, 8 days of 10.

### 31 to 40, voice, eyes and memory

- **31.0, talks back fast.** Under one second from the end of your sentence to her first word, on an M4.
- **32.0, hears you right.** Word errors under 6 percent in a normal room, with names from your contacts.
- **33.0, can be interrupted.** Stops within 300 ms and keeps the thread, 19 of 20.
- **34.0, sees the screen.** 100 questions about screenshots: 85 right.
- **35.0, sees the room.** 100 questions about photos you took: 80 right, says so when she cannot tell.
- **36.0, remembers a year.** 100 questions about a year of notes and chats: 85 right, with the date.
- **37.0, forgets on request.** One sentence removes a fact everywhere. 100 of 100, checked on disk.
- **38.0, knows when to speak.** Reminds you unprompted, and at least 8 in 10 are marked useful over a month.
- **39.0, your writing voice.** People who know you pick her draft over yours at least 4 times in 10, with your yes to learn from your writing.
- **40.0, French and Spanish.** Her chat and tool scores within 5 points of English in both.

### 41 to 50, everywhere you are (draft bars)

- **41.0** iPhone app on the App Store, whole on its own with no Mac. **42.0** iPad with a pencil. **43.0** Apple Watch, one press to ask. **44.0** Android. **45.0** Windows app with the same hands as the Mac.
- **46.0** Linux desktop app. **47.0** the Pi as a speaker in the kitchen, no cloud. **48.0** all your devices share one memory, over your own network, encrypted. **49.0** answers the phone for you and writes down what was said. **50.0** works for a week with the internet off and you would not notice.

### 51 to 60, teaches herself (draft bars)

- **51.0** every thumbs down becomes a training row the same night, on your machine. **52.0** trains overnight on an M4 without slowing it by day. **53.0** writes her own practice problems and 90 percent are fair. **54.0** finds her own weakest skill and raises it 5 points with no help. **55.0** keeps every old skill while learning a new one, no bar drops.
- **56.0** writes a new tool for herself, with tests, for a yes. **57.0** speeds up her own engine by a third with the same answers. **58.0** a model half the size with the same scores. **59.0** explains any answer by pointing at what she learned it from. **60.0** a full round, data to release, with nobody at the keyboard, and a person signs it off.

### 61 to 70, builds software (draft bars)

- **61.0** an app from one page of notes, in the store's review queue. **62.0** keeps a live site up for a month. **63.0** moves a project from one framework to another with tests green. **64.0** fixes a security hole before it is known, on our own code. **65.0** designs a screen people prefer to the one it replaces.
- **66.0** a small game people finish. **67.0** a library other people install. **68.0** her fixes are accepted by open source projects that did not know who wrote them until told. **69.0** a kernel driver for Joshua Tree. **70.0** writes half of Joshua Tree's next major.

### 71 to 80, useful to other people (draft bars)

- **71.0** a stranger installs her and gets something done in two minutes, 9 of 10. **72.0** 1,000 people use her weekly. **73.0** works with a screen reader, start to finish. **74.0** safe for a child with a parent's settings. **75.0** tutors a school course and grades go up, measured against a group without her.
- **76.0** runs the paperwork of a small business, starting with a garage door company. **77.0** a family shares her and nobody sees another's notes. **78.0** ten languages. **79.0** other people build tools for her. **80.0** 10,000 people use her weekly, and she still has no server that sees their words.

### 81 to 90, thinks harder (draft bars)

- **81.0** says how sure she is and is right about it, within 5 points. **82.0** reads 20 sources and writes a page with no false claim. **83.0** proves school olympiad problems with a checker. **84.0** plans a trip under a budget better than a person does. **85.0** finds the mistake in a published result, once, confirmed by its authors.
- **86.0** runs an experiment on our data from question to chart. **87.0** argues the other side fairly. **88.0** learns a new subject from one book. **89.0** changes her mind when shown she is wrong, and only then. **90.0** matches today's best paid model of December 2026 on our own whole bench, on a Mac at home.

### 91 to 100, a friend with hands (draft bars)

- **91.0** one voice, face and memory across every device. **92.0** knows your projects as well as you do. **93.0** a month with no wrong write. **94.0** a month with no crash. **95.0** every answer under a second.
- **96.0** every line of her readable by one person in a week. **97.0** trained only on data anyone may check. **98.0** rebuilt from nothing by a stranger with the book. **99.0** everything above still true at once, on one Mac.
- **100.0, the win condition.** For 30 days Joshua hands her whatever comes up, and uses what comes back without rewriting it 9 times in 10. That is `roadmap.md`'s win condition, measured.

### 100 to 1000

Nobody can write honest bars this far out, so these are directions. Each hundred is one question, and its ten steps get bars when the hundred before it is half done.

| Versions | The question | What would count |
| --- | --- | --- |
| 101 to 200 | Can she be anyone's? | A million people, each with a private one, and no server of ours in the middle |
| 201 to 300 | Can she run on anything? | A phone, a watch, a car and a ten dollar board, on our own engine |
| 301 to 400 | Can she make things you can touch? | Parts, circuits and furniture designed by her, made and used |
| 401 to 500 | Can she do a job? | Whole roles in a small business, checked by the person who owns it |
| 501 to 600 | Can she teach anyone anything? | A person learns a trade from her, start to finish |
| 601 to 700 | Can she find something new? | A result nobody had, confirmed by people who did not build her |
| 701 to 800 | Can many of her work together? | A project of a hundred people's size, run by one person |
| 801 to 900 | Can she be trusted with more? | Outside reviewers, not us, decide what she may do without asking |
| 901 to 999 | Can she outlast us? | Kept, trained and understood by people who never met us |
| 1000 | Is she what Turing asked about? | You cannot tell, and she tells you anyway |

## Frontier gaps

What Claude, ChatGPT and Gemini let a person do that Samantha can't, checked against their own release notes on 2026-12-23. "Today" is what she really did when asked, with every model off. Built means there is a tool, a route, a twin on the website and a test. The aim is to do these honestly in a small assistant on your own computer, not to copy them.

### The table

| Gap | Who has it | Samantha before this | Buildable here | State |
| --- | --- | --- | --- | --- |
| Finished files: Word, PDF, slides, spreadsheets | [ChatGPT Slides and Work](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini for Mac](https://9to5google.com/2026/12/15/gemini-mac-messages-mail/) | "convert notes.md to docx" went to the unit converter | Yes, with no packages and no model | Built: `convert_file`, `make_slides` |
| Reading .pptx and .xlsx | [Gemini documents](https://gemini.google/release-notes/) | "I do not read .xlsx files" | Yes | Built, inside every document tool |
| Undo what the assistant did to a file | [Claude Code checkpoints](https://code.claude.com/docs/en/checkpointing) | Only inside `samantha code` | Yes | Built: `undo_last`, `can_undo` |
| Combine, split and make PDFs, scan pages into one | [ChatGPT document scanning](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Told you which app to use | Yes, on a Mac | Built: `join_pdfs`, `pdf_pages`, `count_pages`. The camera button is an app screen, still open |
| Exact answers and charts from a table | [ChatGPT data and interactive charts](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Needed a big local model | Yes, with no model | Built: `table_answer`, `make_chart` |
| Flashcards and quizzes from your notes | [ChatGPT flashcards](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini practice quizzes](https://gemini.google/release-notes/) | Nothing | Yes | Built: `make_flashcards`, `start_quiz` |
| Skills: teach it a routine once, run it by name | [Gemini Skills](https://gemini.google/release-notes/), [Claude Code skills](https://code.claude.com/docs/en/skills), [ChatGPT Record and Replay](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Nothing | Yes | Built: `save_routine`, `keep_steps` |
| Scheduled tasks | [ChatGPT Scheduled Tasks](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini scheduled actions](https://gemini.google/release-notes/) | One reminder at a time | Partly: only while she is open, because nothing of hers runs in the background | Built: `schedule_ask`. It answers when you next talk to her |
| Watch a page and say when it changes | [ChatGPT Scheduled page](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Nothing | Yes, when you ask or open her | Built: `watch_page`, `check_pages` |
| Search past chats, save a chat, a temporary chat | [Gemini chat search](https://gemini.google/release-notes/), [ChatGPT temporary chat](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Searched the web for "my chats" | Yes, off until you turn it on | Built: `keep_chats`, `search_chats`, `save_chat`, `temporary_chat` |
| Standing instructions | [ChatGPT custom instructions](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Kept as a fact, used only when the words matched | Yes | Built: `add_instruction` |
| See, export and import everything it remembers | [Claude memory](https://support.claude.com/en/articles/12138966-release-notes), [Gemini import](https://gemini.google/release-notes/) | One fact at a time | Yes | Built: `list_memories`, `export_memories`, `import_memories`, `forget_everything` |
| Messages, contacts and calls | [ChatGPT Messages plugin](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini for Mac](https://9to5google.com/2026/12/15/gemini-mac-messages-mail/) | Mail only | Yes, on a Mac, always asking first | Open |
| Any day on the calendar, move and delete events | [ChatGPT iCloud Calendar](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | "On Friday" answered with today's events, which was wrong | Yes, on a Mac | Partly: "what's on my calendar on Friday" reads that day (not yet seen on a real Mac). Moving and deleting events are open |
| Live money rates and headlines | [ChatGPT search](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | "100 usd to cad" said it did not know the unit | Yes, from free public sources | Built: `headlines`, and money rates by currency code inside `convert_units` (rates not yet tried live). The website says to ask on a Mac |
| Search inside your files, compare two, find duplicates, tidy a folder | [Gemini for Windows folders](https://9to5google.com/2026/12/15/gemini-mac-messages-mail/) | File names only | Yes | Partly: `compare_files`, `find_duplicates` and `search_files` ("search my documents for passport") are built. Tidying a folder is open |
| A document as audio | [Gemini Audio Overview](https://gemini.google/release-notes/) | Spoke 500 characters aloud | Yes: her voice reading it, not a two-person podcast | Open |
| Plan first, resume a session, your own commands in the coding agent | [Claude Code](https://code.claude.com/docs/en/overview) | Checked 2026-12-28: none of the three, and no project notes | Yes | Partly: `/plan`, `/resume` and CLAUDE.md are built (2026-12-30, not yet tried with a real model). Your own commands are open |

### Not gaps she can close in code

| What they have | Why not here |
| --- | --- |
| Raw intelligence: long reasoning, big codebases, expert answers | It takes a model hundreds of times her size. She looks things up and says when she does not know. |
| Made pictures, video and music ([Gemini Omni](https://gemini.google/release-notes/), [ChatGPT Images](https://help.openai.com/en/articles/6825453-chatgpt-release-notes)) | Good image models need more memory than the 1 to 8 GB she is built for. She draws logos, paints from a photo and edits video instead. |
| Always-on agents that work while your computer is off ([ChatGPT dots](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini Spark](https://gemini.google/release-notes/)) | They run in someone's cloud. She runs on your computer and nothing of hers stays on in the background. |
| Buying things, phoning shops, linked bank and health records | They need company agreements, paid accounts and a server holding your details. |
| Shared workspaces, published sites, team accounts | There is no server and no account, on purpose. |

### Still true of what was built

- The new tools run only on your own words. Her picker was never trained on them, so looser wording can miss, and no MCP client is offered them. The next retrain should add them.
- Scheduled asks and watched pages wait until you talk to her. Only a lookup can be scheduled.
- "Stats on sales.csv" and "chart sales.csv" (no column named) still need a local model.
- The apps have no buttons for any of this yet: it is all typed or said.

## Inbox

Notes from Joshua, ingested as they came in. Each one moves up into the plan above or gets done.

### Ingested 2026-11-23

  - Landing page demo is too fast. The film at the top now runs at three quarters speed (2026-12-27, not yet looked at in a browser).

## Ingested 2026-12-25
- [ ] (Note "Turing") Landing page screenshots need a refresh, and they should be gifs.

## Left over from 2026-12-26

- [ ] Look at the Mac app on macOS 26. The Liquid Glass code compiles, but nobody has seen it on a screen yet.
- [ ] Apple Watch on the store: register `com.nulljosh.samantha.watchkitapp`, make its profile, take watch pictures, then sign it in `scripts/appstore-ios.sh` instead of leaving it out.
- [ ] Score coder seed 210 (still queued on Kaggle at 2026-12-28 02:20 UTC). 11.0 needs 28 of the 40 sealed tasks; her base passes 25 untrained.
- [ ] README gif: record it again from the landing page (`scripts/readme_gif.mjs`; Chrome is too slow to start on the iMac).
- [ ] Clean up the repo: loose files and about 31 old branches. Look before deleting.
  - [ ] Loose files, looked at on 2026-12-28 and safe to delete: `git rm -r .asc web/mark-preview.png`. `.asc/` holds two old App Store reports that `.gitignore` already leaves out, and nothing in the repo uses the picture.
  - [ ] Old branches: not looked at yet. `git fetch`, then `git branch -r --no-merged origin/main` lists the ones with commits that main does not have. Read those first, starting with the ones named in [LOOP-HANDOFF.md](LOOP-HANDOFF.md).
