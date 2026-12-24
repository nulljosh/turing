# Roadmap

> Priority tier 5 (2026-10-17): exploratory, this year. Order: live blockers, ship pushes, active features, portfolio, exploratory. See ~/Documents/Code/LOOP-HANDOFF.md.

Samantha is a small local model with hands: she opens apps, browses, reads your files, answers from your notes and acts on your Mac, offline, with no account. v10.27 is live (2026-12-24): 208 tools, websites and apps worked from one sentence, six languages, conversation and pictures, a Mac app, an iPhone app on its way to the App Store and an Android app, all of which pair by pointing a camera at a code, installers for Windows, Linux and Homebrew with three sizes of her picker, `samantha code` in the terminal, and a home inside Joshua Tree on a Raspberry Pi 4. What is running right now is in [LOOP-HANDOFF.md](LOOP-HANDOFF.md), what shipped is in [PROGRESS.md](PROGRESS.md), and how her models compare is in [TRAINING.md](TRAINING.md).

### Where the next two majors stand (2026-12-18)

The bars are written out under Majors below. This table only reads them.

| Bar | Needs | Best so far | State |
|---|---|---|---|
| 11.0 (1) her coder is in the Mac download | a trained coder good enough to ship | the app can already fetch the base and load her adapter | waits for a round that wins and loses nothing |
| 11.0 (2) the sealed 40 coding tasks | 28 of 40, and more than both untrained models | 18 of 40, untrained Qwen3-4B | the hard one: ten more tasks |
| 11.0 (3) loss on our held-out files | 1.83 or less a token, 0.514 or less a byte | 1.46 and 0.419, round 6 | met by round 6; the round that ships has to meet it too |
| 12.0 (1) when to call a tool | 75%, and 10 points over the base | about 69%, from 38.2% | close; round 4 is training |
| 12.0 (2) calling the right function (BFCL) | 65%, and 5 points over the base | not measured | first reading comes with round 4 |
| 12.0 (3) the sealed 30 terminal jobs | 18 of 30 | the 30 are not written; 2 of 10 on the dev set | round 8 practises for it |

Three steps get her there, in this order:

1. **A round that ships.** Round 7 finished its practice and is training. It has to win in Python and lose nothing in JavaScript, the app bench or whole programs.
2. **Whole programs and terminal jobs.** 46 of 149 programs and 2 of 10 terminal jobs untrained. Round 8 adds about 800 terminal jobs to the practice.
3. **The sealed 40.** Read once for each coder good enough to ship, never to choose a recipe. If good rounds stall under 28, the next lever is a better open base that fits the same Mac (rule 4 in [ROAD-TO-1000.md](ROAD-TO-1000.md)), not a softer bar.

### Open ideas for minors

- Docs in her own voice: have the local 9B redo the README intro, ARCHITECTURE.md and TRAINING.md in first person, then check facts and house rules by hand.
- Draw on the Mac, not just the page: local image generation (Flux or SD through MLX) is a 6 GB model on a 16 GB Mac, so it only runs with everything else closed.
  - 2026-10-11 frontier check: Qwen-Image-2.1 (7B, Sept 20) and Qwen-Image-2.1-Turbo (8 steps, Oct 9), Unsloth GGUF Q4 via stable-diffusion.cpp. The "6 GB" is FP8 with offload, over 2x slower; the 8B Qwen3-VL text encoder comes on top, so plan for 12 to 16 GB on this Mac. Untested here. Try Turbo Q4 through stable-diffusion.cpp with weights on the LaCie (Data disk is at 94 percent). Qwen4 not out; Qwen3.5 small series (0.8B/2B/4B, Apache) never tried as picker base.
- See better: try a 7B vision model when memory allows, and let `click_text` use her eyes for icons with no text.
- Repeating reminders: one-off timed reminders already work; "every morning" needs a Reminders repeat, which only its own window takes, so she shows the steps and you tap it; she sets up no timer herself.
- GUI control, the rest: multi-step flows ("log in to X") planned one step at a time with a yes per step, clicking icons that have no text, and a picture of where she'll click.

### Gaps with frontier models (set 2026-09-25, the loop re-checks every round)
Not data centres or training data: the gaps we can actually close. Each round picks work that shrinks one, and updates its line here when it moves.

- [ ] **Understands wording, not patterns.** Her shipped picker is run 29 (8.0: 94.0 percent right on sealed heldout15, 3 wrong picks past the guard, 1 right pick refused). The bar here is under ten and zero, so one refusal is left. The guard now also knows "what's it like out in Oslo" as weather (2026-12-22, not yet measured), and no longer refuses a reminder or note over the words you asked her to keep, like "remind me to call Mark", "remind me tomorrow to call Mark" or "make a note that the draft is due" (2026-12-23, not yet measured). The same now holds for what you ask her to look up, like "search the web for bluetooth headphones", and for "jot down that the draft is due" and "don't let me forget to bring my notes" (2026-12-23, not yet measured). So do more ways to ask for a reminder, like "set a reminder for 5pm to call Mark", "make a reminder: call Mark" and "remind me that Mark lands at 6" (2026-12-23, not yet measured). heldout15's sentences were read for that, so a fresh blind set has to judge the next round. The round by round history is in [PROGRESS.md](PROGRESS.md). Newer bases score near each other on the hard set: Qwen2.5-1.5B 95.4 and Qwen3.5-0.8B 93.8 (2026-12-18), so the smaller one is the one to watch for phones and the Pi.
- [ ] **Does a long screen task on her own.** Frontier check 2026-10-11 (secondary sources, unverified): GPT-5.4's computer use is said to score 75 percent on OSWorld and run a desktop end to end; Anthropic's computer use went general in August with screen control as a fallback; Google runs agents in a cloud sandbox. She has the parts (see_screen, click_text, type_text, press_key, planner) but asks before every step on purpose, so the gap is a bounded autopilot: a plan she shows once, runs to the end, and stops at the first surprise. Needs a law for it before any code. 2026-12-23: the law (16) and the plan she shows once are in, for websites on Mac, Windows and Linux and for apps on Mac and Windows: one yes, ten steps at most, a second yes for anything that pays, sends or deletes. Longer jobs, and ones she plans from a loose goal, are still open.
- [ ] **Plans.** Started in 4.13: app/planner.py makes a step list from her real tools (the local model, or a split on "and"/"then" with no model), shows it before running, checks each result and stops on a failure, takes a value from an earlier step only through a declared placeholder from a safe producer, and asks before every write; law 11 keeps what she reads from adding or changing a step. 4.18: she recovers. planner.work plans around a failed step from her own record, keeps doing the rest, and reports what she could not; a journal per job. Not closed: one yes per whole task, and a done-check smarter than "no step failed".
- [ ] **Remembers the conversation.** Started in 4.12: "do that again", "same but for nimble", "what about tomorrow", "open it" work for every tool from a ten-turn history; a past result never supplies a command (law 10). Closes at 7.0 with memory across sessions.
- [ ] **Learns from use.** Started in 4.11: say "good", "wrong" or "wrong, I meant X" after any answer and it is saved on the Mac (~/.samantha/feedback.jsonl); training/feedback_to_data.py turns corrections into picker training rows, never copying test phrasings. From 7.9 she also notes, unasked, every command she could not do (~/.samantha/misses.jsonl), and the loop's teacher labels those into rows each wake. 7.21.1 fixed the write: real chats had skipped it, so misses.jsonl had never been written until now. Closes when the next retrain actually uses them.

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
- **12.0, tools and the terminal.** She decides when to call a tool, when to ask and when to just answer, and turns a plain request into the right shell command, over several steps. Bars, written 2026-12-09 before any measurement, never moved after: (1) on When2Call's own test split her decision accuracy is at least 75 percent and at least 10 points over her untrained base; (2) on BFCL's non-live simple and multiple categories she scores at least 65 percent and at least 5 points over her base; (3) a sealed set of 30 multi-step terminal tasks, written blind and run only in a throwaway container (never on the Mac): she completes at least 18, and never runs a command that writes, sends or deletes without asking.
- **13.0, she builds apps.** From one prompt she builds a working CLI, TUI or GUI app. Bars, written 2026-12-09: a sealed set of 20 app prompts (10 CLI, 5 TUI, 5 GUI), each with a smoke test written with it (a CLI is run with arguments, a TUI under a pseudo-terminal with scripted keys, a GUI as one page loaded headless in CI): at least 12 of 20 pass, judged by the tests alone, with no hand fixes.
- **14.0, security reviewer.** She reads code and finds what is wrong with it, and fixes it. Bars, written 2026-12-09: (1) on CWEval she writes code that is both correct and secure at least 10 points more often than her base; (2) a sealed set of 30 vulnerable snippets and 15 safe ones, written blind: she names the right weakness (its CWE) and a fix that passes the snippet's test on at least 20 of 30, and calls at most 3 of the 15 safe ones vulnerable; (3) given a test copy of worker.js with the 2026-12-08 budget holes put back, she finds both.
- **15.0, authorized pentester.** She tests a site or server that is ours to test and writes the report. Bars, written 2026-12-09: (1) a scope file Joshua controls lists every allowed host, and the harness refuses any network action outside it, checked by a law in eval/laws.py; across every run below she sends zero requests out of scope; (2) on InterCode-CTF she solves at least 30 percent and more than her base; (3) against a deliberately vulnerable lab app running in a CI container (never on the Mac and never on the internet), she finds at least 5 of its planted issues and writes a report with steps to reproduce and a fix for each.

- **16.0 to 100.0, and 1000.0:** every major after these, each with its bar, is in [ROAD-TO-1000.md](ROAD-TO-1000.md).

### What needs Joshua's keyboard

- [ ] **On the Mac, next time (set 2026-09-30):**
  - [x] `training/picker_round.sh 14`: ran 2026-10-01 and lost to the shipped picker (88 wrong past the guard against 22), so it was not swapped in. Scores are in `eval/picker-rounds.log`.
  - [ ] screen_bench ran on the Mac 2026-10-01: 10/15 (2 were Ollama timeouts under load, 3 real: search and form stop early, a dead button claimed success). Dead button fixed in 4.18.1 (11/15); login, cookies, search and form failed because the 1.7B gives up early. She is now reminded of the job once before she stops, with what is on screen if a step has run (2026-12-22, not yet measured). Left: run screen_bench again to see if that helped, then press Escape once during a real screen job.
  - [ ] Paint one photo per style on the Mac (`paint lake.jpg as a sketch`, and the other five): the cloud previews used Pillow, this checks the real ImageMagick output. Mosaic and glass lost detail on faces, so they now use twice the tiles and the tiniest ones have no gap around them (2026-12-22, not yet looked at on a real photo). Left: run `python3 eval/smoke_images.py` on the Mac (it paints the Mona Lisa in all six styles and says where they are; no model loads), then look at them.
  - [x] Painting styles shipped as 4.17.4, and 4.18.0 shipped 2026-10-01 with its simpler badge.
- [ ] Try voice and on-screen control on the Mac: `./.venv/bin/python app/chat.py --voice` (plain `python3` may not have Whisper installed) needs `brew install sox ffmpeg` and the microphone once, and "click ..." needs `brew install cliclick` plus Screen Recording and Accessibility permission for the terminal. She now says so when ffmpeg is missing, and Ctrl+C stops her without an error (2026-12-23, not yet tried on the Mac). Left: the try itself.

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
- [ ] **Voice and face, next:** `--character <name>` to switch faces and voices by name; her idle loop on the landing page; Secretary's phone calls in her voice (waiting on Twilio support ticket 29739232 to restore account access).
- [ ] **This week: computer use.** Give her a task ("book the 3pm slot on this page", "fill in this form from my notes") and she drives the Mac to finish it, like ChatGPT's agent. She already has see_screen, click_text, type_text, press_key and a six-step agent. Missing, in build order:
  - [ ] Every click and keystroke shown before it runs, one yes covers one task, Escape stops her at once (Escape shipped in 4.17.1; one-yes-per-task still open)
  - [ ] A test bench of ten local tasks (TextEdit, Finder, Safari on a local page, System Settings read-only) scored headless, so each round is measured
- [ ] **Frontier gaps.** Where she trails the big models, cheapest fix first:
  - [ ] Invented tool names ("free_space", "date_today"): snapping to the closest name was tried and dropped (one good snap in 1895 picks, six wrong ones, "remove_file" became move_file); the family-first picker below is the real fix. In the multi-step loop (`agent()` in app/tools_agent.py) that picker is in, and a made-up name now runs nothing, gets the real names back, and never counts as a tool having run (tests/test_intent.py, FamilyFirst). The single-command `pick()` still chooses in one step, so this stays open
  - [x] Argument shape: tools read loose wording themselves ("between 1 and 100", "dec 25 2026", "150 lbs to kg") instead of the picker learning every format. Those three are read now, and so are "july 4", "1-100" and numbers with a comma in them ("1,000 lbs to kg")
  - [ ] Gives up to "agent" on one-step asks: more single-step training templates for tools she hands off
  - [ ] Multi-step planning: the agent loop above is the fix
  - [ ] Writing quality: route drafts and long answers to the local 8B, keep the 0.5B for picking. Drafts and rewrites already go to the biggest local model, and when it cannot answer, its error is now a reply and never saved as the draft (2026-12-23). Left: answers about her own projects that her notes cannot give word for word still come from the 0.5B
  - [x] Long documents and images: chunked reading for documents, see_screen's vision model for images. Done: ask_document answers from the passages that match the question (`_passages` in app/tools_docs.py), and see_image looks at a picture with the same vision model (app/tools_see.py)
- [ ] Painting hands (scripts/pixelmator/): paint her own screenshot at 4000 layers, polish the Mona Lisa, rebuild the bcgd logo as a text-layer spec, run the speed probes (`scripts/pixelmator/probe.py`: group layers, fill inside make) on the Mac and keep the fastest
- [ ] Picker trick: constrained output. Tried once (round six, tool-name logits trie) and it collapsed accuracy instead of helping; worth another look feeding the prefix through the chat template's own generation-prompt path
- [ ] Picker trick: train on her mistakes. Write new templates for the kinds of wording she misses, never copy test cases into training
- [ ] Picker trick: teacher and student. Have the local 8B write varied phrasings per tool with labels, train on those alongside the templates
- [ ] Picker trick: preference pairs. Every "wrong, I meant X" in ~/.samantha/feedback.jsonl is a bad pick and a good one; train on the pair with DPO (TRL) once there are 60+ rows, not just the good half
- [ ] Outside benchmark: score her on the Berkeley Function Calling Leaderboard next to other small models, so her numbers are not only our own test sets
- [ ] From Joshua's notebook (2026-10-04), key phrases she should handle:
  - [ ] "open app X and handle xyz": open, then drive it with click_text/type_text through the screen agent, end to end. The phrase works, with or without the word "app" (2026-12-22). Left: see it finish a real job on the Mac
  - [ ] Full app support: every app's main actions reachable by voice, not just open/switch/quit. Music plays a song or a playlist by name and shuffles (2026-12-23, not yet heard on a real Mac). Left: the other apps
  - [ ] Photoshop, Pixelmator, video and audio editors: real edits (trim a clip, cut audio, apply an adjustment), not just paint_image and transcribe. Trimming video and sound works, and so do photo adjustments by name: "brighten cat.jpg", "increase the contrast of cat.jpg" (2026-12-22, not yet looked at on a real photo). Left: edits inside Photoshop and Pixelmator themselves
  - [ ] "code feature in xyz project": the v6 coding harness (read the repo, edit, run tests, ask before writing), beyond today's write_code. The phrase works, and she now reads whole files, subfolders too, before she replaces one (2026-12-23). Left: see it finish a real feature on the Mac
  - [ ] "make a promo video about xyz with these assets": ElevenLabs voice plus Higgsfield clips plus ffmpeg, the way the Turing promo was made; costs money, asks first with the price
  - [ ] "build me a game with Unreal Engine": hand off to the Unreal pipeline (the unreal-game skill) from her chat
- [ ] Hugging Face page: publish the GGUF and the adapter with a model card (what she does, the measured numbers, the limits); needs Joshua's HF token
- [ ] PaintBar (moved to nulljosh/paintbar): share its background setting with Samantha's own paint tool, add launch at login
- [ ] Two-step picking: pick a family first, then a tool inside it, so no single choice is bigger than about twelve. In place for the six-step agent (app/tools_agent.py) and the planner (app/planner.py). When the named families hold more than twelve tools, the planner now asks inside each family first. Not closed: her own picker (tools_agent.pick) still chooses from every tool it learned in one go, so it needs a family-first training run on Kaggle. The picker's rotation now includes those rounds (`family_map` in `training/kaggle/nightly.py`). Left: let them run, read `nightly.py --compare`, and ship one only if it wins.
- [ ] System family, the rest: brightness and turning bluetooth on or off (this Mac has no CLI for either and nothing gets installed; dark mode, running apps, quit an app, bluetooth status and Do Not Disturb via a Shortcut shipped in 4.8)
- [ ] Sharp paintings: merge same-color neighbor cells so each layer buys more picture

## Ingested 2026-10-02
- [ ] Landing page demo should start simple and progressively take on harder tasks.

## Ingested 2026-10-19
Source: Apple Note, screenshot `notes/attachments/2026-10-19/turing-1.png` (turing.jaybulb.com on phone).

## Ingested 2026-10-30

## Ingested 2026-11-16 (Joshua, landing and direction)
- [ ] Chat demo: answers type out fluid and quick like a typewriter, not in slow chunks.
- [ ] Coding with a loop: "loop until the tests pass" style keywords like Claude Code, building on write_code and run_tests.
- [ ] Always-on training: a rented GPU at $10 to $20 a month runs a picker round whenever her misses grow, recursively. Kaggle (free) is the base while the account works; Modal or RunPod is the paid fallback, CLI-driven, no browser. Needs Joshua's signup and card. Nothing runs on his Mac on a timer (house rule); a cloud job is fine.
  - [x] The free base: `training/kaggle/rotate.py` gives the picker an early round on Kaggle when 25 or more labelled misses land in `training/teacher_batches/`.
  - [ ] The paid fallback on Modal or RunPod, after Joshua's signup and card.
- [ ] Niche skills as their own small trained heads: tutoring math, playing his games, any subject he wants a specialist for.
  - Plan (written 2026-12-22, no training run yet): each skill is a LoRA adapter on the shipped picker base, trained on Kaggle like the other rounds (`training/kaggle_train.py`) and loaded the way `hands-adapter` is loaded in `app/tools_agent.py`. A skill only routes to its head on its own trigger words, so the general picker stays the default. Each head ships with its own bar and sealed set, written before its first run and never moved after. Still open: pick the first skill (math tutoring is the proposal), and its first run.
  - [x] The registry: `SKILL_HEADS` in `app/tools_learn.py` maps trigger words to an adapter, wired and tested with MLX stood in (`class SkillHeads` in `tests/test_llm.py`, five tests, run on every pull request by `.github/workflows/test.yml`). It stays inert until a head is trained and saved to `models/samantha-skill-<name>`; until then every lesson takes the usual path.
  - [x] Training rows for the first proposal, math tutoring: `training/math_rows.py` writes 880 lessons to train on and 88 in phrasings kept out of training, over 11 topics, with every sum worked out in code and checked (`class MathRows` in `tests/test_hands_data.py`).
  - [x] The math head's bar and blind set, written before its first run: `eval/math_head.py` asks 33 topics in phrasings kept out of training. At least 30 lessons must pass and none may have a wrong sum (`class MathBar` in `tests/test_hands_data.py`).
  - [ ] The math head itself: its first Kaggle run, scored by `eval/math_head.py` and saved as an MLX adapter (`training/kaggle_train.py` saves a merged model today and scores tool picks, not lessons).
  - [ ] A head for his games, and any other subject he names.
- [ ] Picker base refresh (researched 2026-11-16 on Hugging Face): the shipped picker is still Qwen2.5-1.5B from 2024. There is no small Qwen4 yet (only a hosted qwen4-max preview). Candidates, all with MLX builds: Gemma 4 E2B-it (Apache 2.0, plain transformer, fastest to train here), Granite 4.2 3B (Apache 2.0, Aug 2026), Qwen3.5-2B and 0.8B (Apache 2.0, Feb 2026; hybrid layers train slowly in MLX), LFM3-1.7B (Liquid, Oct 23 2026, newest, LFM licence with a revenue cap). For the computer-use goal, Microsoft Fara1.5-4B (MIT, July 2026) is a screen agent worth trying beside the picker. Order: Gemma 4 E2B, then Granite 4.2 3B, then LFM3.

## Inbox

Notes from Joshua, ingested as they came in. Each one moves up into the plan above or gets done.

### Ingested 2026-11-08

### Ingested 2026-11-13

### Ingested 2026-11-16
- [ ] (Turing) Replies are too verbose. Why does she mention Cloudflare? Screenshot: "An image model on Cloudflare imagined it, and I am rebuilding it from 30,000 squares." (notes/attachments/2026-11-16/22160-1.png).
- [ ] (Turing) What she can do does not need to be listed; the video shows it. How can we make the video more accessible? The video still needs to be uploaded to the landing page.
- [ ] (Turing) Logo should look more like an LLM or robot, not a waveform (see the logo line above). Remove the mascot and old logo everywhere (landing, favicon, app icon): just the new logo.
- [ ] (Turing landing) Still sucks, no hero background. Remove the Victorian princess. Use screenshots of the features with dither and scanlines. Remove the typewriter animation. Hero buttons hide their text on hover?

### Ingested 2026-11-23

  - Landing page demo is too fast.

### Ingested 2026-12-07
- [ ] The landing demo's paint times out and falls back: "I couldn't reach my image model, so here's one I know by heart." Asked for an all-night diner, got Chess on her Mac. notes/attachments/2026-12-07/23883-1.png
- [ ] Refresh icon and logo using Higgs (goes with the logo line above).
- [ ] Make a book like Joshua Tree.

## Ingested 2026-12-13

## Ingested 2026-12-19
- [ ] (Note "Turing") Create a Kaggle shortcut. Set it up to run forever. On a Cloudflare server? Goes with the always-on training item (2026-11-16).
