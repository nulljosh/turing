# FAQ

## What is Turing?

Turing is the project: the pipeline, the repo, this whole effort to build small language models on consumer hardware. It is not a model itself. Turing is fixed as a name, the way Anthropic is fixed as a company name.

## Summarize what Turing is in one sentence.

Turing is a pipeline for building small language models on consumer hardware.

## What is Samantha?

Samantha is the first assistant Turing produced: a small AI that lives on your computer, picks one of 214 tools for what you ask, and says yes or no with you before anything changes. Two small models are hers: a chat model, a LoRA fine-tune of `Qwen2.5-0.5B-Instruct-4bit`, and a 1.5B model that picks the tool. Neither was pretrained from scratch; each starts from an already-trained open model and adjusts it.

## What is the relationship between Turing and Samantha?

The same relationship as Anthropic and Claude, or Anthropic and one specific Claude model like Haiku or Fable. The project name stays fixed. Each model Turing produces gets its own name, not a version-bumped name like "Samantha-2". The next model will have a different name entirely, chosen for whatever it is actually built for.

## Why doesn't Turing pretrain a model from scratch at full scale?

Needs data-center-scale compute: gigabytes of clean text and enough GPU time to make noise start looking like language. That's a research-lab budget, not a hobby project's. Arthur (see next answer) already proved what happens when you try it anyway on consumer hardware, gibberish, no working checkpoint. Turing's answer is LoRA fine-tuning an already-trained small base model instead, which needs a tiny fraction of the data and compute.

## What went wrong with Arthur?

Arthur was an earlier attempt at this same idea, months before Turing. Arthur tried to pretrain a language model completely from scratch on a single Mac, with no borrowed base weights. After a few days of training it produced gibberish. The project was abandoned. The lesson from Arthur is the reason Turing exists: pretraining from raw text at any useful scale needs gigabytes of clean data and real compute, more than a single consumer machine can provide in a reasonable timeframe. Turing's answer to that lesson is LoRA fine-tuning a small existing base model instead of training one from zero.

## What base model does Samantha use?

Her chat model starts from `Qwen2.5-0.5B-Instruct-4bit` and her tool picker from `Qwen2.5-1.5B-Instruct`. On a computer with under 4 GB of memory the picker is a `Qwen2.5-0.5B` one instead.

## Was another base model tried?

Yes, several. `Qwen3.5-0.8B-4bit` crashed the Mac it was trained on three times, and that comparison was dropped. Her picker moved from 0.5B to 1.5B and went from 82% to 94% on tests it had never seen. Her coder is being trained on `Qwen3-4B`. The scores are in docs/BENCHMARKS.md.

## What's the difference between LoRA and full fine-tuning?

LoRA (Low-Rank Adaptation) trains a small set of weight deltas on top of a frozen, already-trained base model, cheaper, faster, and it never touches or retrains the base model's own weights. Full fine-tuning retrains all of a model's weights directly, which needs far more memory, compute, and data to avoid destroying what the base model already knew. Samantha uses LoRA.

## Is Samantha fine-tuned or pretrained from scratch?

Fine-tuned. LoRA (Low-Rank Adaptation) trains a small set of weight deltas on top of a frozen, already-trained base model. It never retrains the base model's own weights from zero. The from-scratch idea (what Arthur tried, and what failed) lives on in this repo as a separate, deliberately small experiment, see the next answer.

## What is scratch/ in this repo?

A second, independent track alongside the main LoRA pipeline: a genuine from-scratch character-level transformer, built and trained with zero borrowed weights. Its own tiny architecture (`scratch/model.py`), its own training loop (`scratch/train.py`). It will not be fluent, that is expected and intentional, it is small on purpose. The point of `scratch/` is proving Turing can build a model from nothing without repeating Arthur's failure (gibberish for days with no working checkpoint), not proving it can compete with the LoRA path.

## What data was Samantha trained on?

Primarily this repo's own docs (README, WHITEPAPER, roadmap.md, TRAINING.md, this FAQ, and eval result writeups), repeated a few times so they are not drowned out. A capped sample of the wider ~50-repo fleet's READMEs, roadmap.md files, and CLAUDE.md files, and a slice of the personal Obsidian wiki, is mixed in for house voice and variety, but capped so it cannot dominate the training data the way it did in an earlier run (see roadmap.md's progress log, run 3).

## Why does Samantha hallucinate, or sometimes make things up?

Not enough real, distinct training content yet to override the base model's habit of answering "what is X" questions with a plausible-sounding, generic, confident answer. Five training runs on 2026-09-13 confirmed this is the actual bottleneck, not the training format (fixed in run 2), not which fleet projects were included (fixed in run 3), not how aggressively existing content was repeated (tuned in runs 4 and 5). More genuinely distinct real content, like this FAQ, is the real fix, not another resampling trick.

## Should Samantha try to beat Claude or GPT?

No. Samantha's base model is Qwen2.5-0.5B, so a LoRA fine-tune of it cannot outperform Qwen in general, only on the narrow thing it was actually fine-tuned for. The real benchmark is whether the fine-tuned version answers questions about this project better than the stock base model does, not whether it beats a frontier lab's model. Beating a frontier model was never the goal, see roadmap.md's "What we will never do on this budget" section.

## What is the honest win condition?

Ask Samantha to draft something in house voice, or answer a real question about one of these projects, and have the answer be good enough to use without rewriting it. Not "beat GPT."

## What is house voice?

Plain, short sentences. No em dashes anywhere, in code, UI, or prose. No emojis. No AI-brochure language like "leverage", "seamlessly", or "robust" used as filler. Say the problem, then the thing, then stop. This rule applies fleet-wide across every project, not just Turing.

## What tool actually runs training?

`mlx_lm.lora`, through Apple's MLX framework, trained her chat model on a Mac, always inside `run_lora_capped.py`, which caps the memory it may take. Her picker and her coder train on Kaggle's free GPUs, started by `.github/workflows/train.yml`. The steps are in docs/TRAINING.md.

## Why was run_lora_capped.py written?

MLX's lazy-evaluation graph caches intermediate Metal (GPU) buffers, and on a memory-constrained machine during a long sustained training loop, that cache can grow without bound and eventually cause an out-of-memory crash mid-run, even with a small batch size and gradient checkpointing already enabled. This happened three times during Phase 3's base-model comparison before the cause was found. `run_lora_capped.py` calls `mx.set_cache_limit()` and `mx.set_memory_limit()` before training starts, capping both explicitly. It does not patch the `mlx-lm` package itself, so it survives package upgrades.

## What is train_resilient.sh?

A wrapper around `run_lora_capped.py` for long unattended runs: it checks free memory before each attempt, auto-restarts on crash with a backoff delay, resumes from the last saved checkpoint instead of starting over, and gives up after a capped number of retries. It is not a daemon, it runs once when invoked and exits when the training finishes or the retries run out.

## How does the landing page get its loss chart data?

There is no loss chart on the page any more. `training/parse_log.py` still turns a training log into `web/status.json` for anyone who wants to draw one.

## What license is this project under?

Apache License 2.0. You can use it, change it and share it, also for work; keep the notice.

## Who maintains this project?

Joshua Trommel, listed as the author in `LICENSE` and `TRAINING.md`.

## What's blocked or paused right now?

Nothing is broken. The next training rounds, for her picker, her coder and a chat model that is all her own, wait for the free weekly GPU hours on Kaggle. docs/LOOP-HANDOFF.md says what is running today.

## What does Phase 4 of the roadmap involve?

Retrieval instead of memorization: wiring Samantha to `brain` (the existing RAG-over-notes project) so it answers from live retrieved documents instead of trying to recall facts from its own trained weights. Confirmed working on 2026-09-13, this whole FAQ is part of what makes that retrieval accurate.

## Does Turing use a paid API or cloud service to train?

No paid one. Her chat model was trained on-device with Apple's MLX, and her picker and coder train on Kaggle's free GPUs. The demo on the website does run on Cloudflare's models, and that has a small bill; the app you download runs its own models locally.

## Can I add my own FAQ entries?

Yes. `docs/FAQ.md` is a plain markdown file, `faq_match()` in `app/ask.py` re-parses it fresh on every question, no rebuild step. Add a new `## Your question here` header followed by a paragraph answer, in the same style as every existing entry, and it's immediately queryable.

## What happens if a question isn't in docs/FAQ.md and isn't covered by the project docs either?

It falls through to retrieval plus generation, brain's index is searched for the closest real passages it has, then the base model generates an answer from that context. Quality varies at that point, that's the honest ceiling this whole project has been documenting, not a special error case.

## Can Samantha answer general-knowledge questions, not just project facts?

Yes, for clean factual/definitional queries ("what's the capital of France"), via a DuckDuckGo-instant-answer-then-Wikipedia-summary fallback (`general_knowledge()` in app/ask.py, reusing nimble's existing pattern). It's genuinely unreliable for ambiguous subjects (picked Tchaikovsky's overture over Shakespeare's play for "who wrote Romeo and Juliet" on one search, a different wrong answer on the next, Wikipedia's own search ranking is what varies here, not this code). It never fires on project questions, an explicit keyword gate keeps "Turing" (also Alan Turing's name) from getting hijacked by unrelated Wikipedia articles. It also never fires on a task instruction ("write a commit message for X"), only on something actually shaped like a question, `is_question()` gates it after a task prompt once got hijacked into Wikipedia's Git article.

## Can it answer "who's the president" or "who's the prime minister of X" correctly?

Yes, as of 2026-09-13. DDG and a plain Wikipedia summary both describe the office, never today's actual holder, that was a real limitation for months. Fixed with `current_officeholder()`: for a "who is/who's the X" question, it looks up the office in Wikidata and reads its officeholder claim directly, picking whichever claim Wikidata's own editors marked `rank: preferred`, that is literally how Wikidata flags which value is current among several historical ones (a fixed-term office like the presidency pre-fills an expected end-of-term date even on the sitting holder, so "no end date" alone isn't a safe signal, only the rank is). Tested against "who is the president of the united states" (correctly returns the sitting president) and "who's the prime minister of canada" (correctly returns Mark Carney). Facts like this can go stale after the next election, that's an accepted limitation of any live lookup, not a bug, Wikidata's own edits are what keep it current.

## What would Phase 5 let Samantha actually do for someone?

In-voice drafting (journal entries, commit messages, README sections in house style), answering project-status questions from real data via retrieval instead of memorized weights, local autocomplete that never touches the network, or acting as a cheap first-pass judge/filter model on every commit or PR before anything reaches a bigger model.

## What should Samantha be used for eventually, and what will Turing never do on this hardware?

Every small job on your computer, with you saying yes: opening, finding, writing a draft, filling a form, fixing a bit of code, answering a question. Turing will never pretrain a foundation model from raw text at frontier scale; that needs data-center-scale compute and a research team's budget. Beating Claude or GPT was never the goal.

## What is app/chat.py?

A multi-turn conversation loop on top of app/ask.py's retrieval. Same underlying model and same FAQ-matching/general-knowledge/retrieval/generation chain, but it carries the last few exchanges as short-term memory, so a follow-up question like "what's its first model called" correctly resolves "its" to whatever was discussed a turn earlier, instead of needing every question spelled out standalone. Until 2026-09-13 it only had FAQ-matching and retrieval, not general-knowledge, so it couldn't answer "who's the president" even though app/ask.py could, that gap is now closed.

## What's the actual difference between app/ask.py and app/chat.py?

app/ask.py is the one-shot core: a single question in, one grounded answer out, no memory of anything before it. app/chat.py wraps app/ask.py's exact same answer logic (FAQ-match, officeholder lookup, retrieval, generation) in a loop that also remembers recent turns, so it handles follow-ups and feels like a real conversation instead of restarting from zero every question. Neither is a separate model, both call the same Samantha.

## What is the FAQ-matcher?

`faq_match()` in app/ask.py: parses this file's own `## Question` headers and answer paragraphs, fuzzy-matches an incoming question against them, and returns the real answer verbatim when confident, skipping retrieval and generation entirely. Added 2026-09-13 after hand-writing one-off fixes for failing eval questions turned into whack-a-mole. Jumped the eval score from about 10 out of 28 correct to about 24 out of 28 in one change, the single biggest win of that session. The lesson: a well-maintained FAQ beats fancier retrieval or training tricks for the questions people actually ask most.

## Why is there no live chat demo on the landing page?

There is one. Open turing.jaybulb.com and type in the box next to the display. It runs on Cloudflare's models, bigger than her own, so don't type anything there you would not post. In the app her own small models run on your computer.

## What's the current eval score?

Her picker chooses the right tool for 94% of 420 sealed requests it never trained on, and her tools pass 307 of 307 checks. On Windows and Linux the same model got 792 of 900 fresh phrasings right with no rules to help it. Every score, with the ones she misses, is in docs/BENCHMARKS.md.

## How long does a question actually take to answer, and how much memory does it use?

Measured on a Mac mini: an FAQ-matched question (no model load at all) answers in about 0.04 seconds using about 26MB. A question that falls through to retrieval plus generation takes about 2 seconds and peaks around 570MB, mostly the base model loading into memory. Neither is slow enough to need a persistent server process, that's why `app/ask.py` is invoked fresh each time instead of running as a daemon.

## How does app/ask.py decide when to trust a FAQ match versus generate an answer?

A similarity score (Python's difflib, comparing the question to every FAQ question) has to clear a threshold (0.55) before the FAQ answer is used. Below that, it falls through to retrieval plus generation instead, so a genuinely novel question doesn't get force-matched to an unrelated FAQ entry.

## How do I boot into Samantha and chat with her?

On a Mac, open the Samantha app. In a terminal, `brew install nulljosh/tap/turing` and then `samantha`. From a copy of the repo, run `install/samantha`. Type a question, get an answer, and `exit` or Ctrl+C to quit.

## Is there a TUI, not just a plain CLI?

Yes. `install/samantha --tui` launches a full-screen curses interface (`app/chat.py`'s `tui()` function, stdlib `curses`, no new dependency), same conversation logic as the plain CLI, just a scrolling full-screen view instead of line-by-line prints. `install/samantha` with no flag stays plain-text.

## What happens if I run install/samantha with no flags at all?

Plain-text mode, the default. No flag means the ordinary line-by-line CLI (`app/chat.py`'s `chat()` function), not the TUI. Only `--tui` changes that.

## Can Samantha be used from other apps, not just the terminal?

Yes. `./.venv/bin/python app/serve.py` serves her over the OpenAI chat API shape on port 8127 (`POST /v1/chat/completions`, `GET /v1/models`), which is the one wire format most local-LLM tooling already speaks. Nimble needs no code changes at all: pick its Ollama engine and set the base URL to `http://localhost:8127`. A question Samantha declines comes back as the literal string `UNKNOWN`, which is Nimble's own signal to fall through to another engine rather than showing a refusal as if it were an answer. Run `./.venv/bin/python tests/test_nimble.py` to check the pipe still works; it starts the server itself, sends the exact request Nimble builds, and parses the reply the way Nimble does.

## Can Samantha use websites and other apps for me?

Yes. Say "open wikipedia, search for Alan Turing and tell me when he was born" or "in Notes, click New Note and type groceries". She shows her whole plan, one yes runs it, and she stops at the first thing that isn't what she expected. Websites work on Mac, Windows and Linux, other apps on Mac and Windows. Anything that pays, sends or deletes asks again by itself, and passwords, payments and "are you a person" checks stay yours.

## What languages does Samantha understand?

English, Spanish, French, German, Portuguese and Italian, for everyday commands. Many of her short replies come back in your language; other answers may be in English. Longer conversation is best in English.

## Does Samantha know the apps on my Mac?

Yes, every app Apple has put on a Mac since Mac OS X came out in 2001. Ask what one does, what replaced it, or which app does a job, like joining two PDFs. Ask for an old one and she opens the new one: iTunes opens Music. Any other app is read from your own computer when you ask, and nothing about it leaves.

## What computers does Samantha run on?

Mac (13 or later), Windows, Linux, iPhone, Android and Joshua Tree. Her tool picker comes in three sizes, chosen by the computer's memory: one for 4 GB or more, one for 2 GB, and one that runs in 500 MB. The phone apps answer simple things by themselves and pair with your Mac for the rest.

## What is Pith?

Pith is Joshua Trommel's own file compressor, written in C++. It starts at the middle of a file and works outward both ways at once, guessing each byte from the ones it has just written. Nothing is lost, and every packed file carries a checksum of the original. Samantha can use it: say "compress ~/book.txt with pith", and later "unpack ~/book.txt.pith". She asks first and keeps the original. It is free, at github.com/nulljosh/pith, or `brew install nulljosh/tap/pith`.

## How does Pith work?

Pith starts in the middle of a file and works outward both ways at once. It guesses each byte from the ones it has just written, and a good guess takes almost no room to store. Unpacking makes the same guesses in the same order, so every byte comes back, and a checksum proves it.

## Is Pith better than zip or gzip?

It packs smaller and takes longer. On the Canterbury corpus, a standard set of test files, Pith makes them 7.42 times smaller, or 8.08 with its smallest setting. gzip, the same method a zip uses, manages 3.84, bzip2 5.18 and xz 5.71. gzip is still far quicker.

## What is Joshua Tree?

Joshua Tree is an operating system Joshua Trommel is building from nothing in C: its own bootloader, kernel, memory manager, filesystem, network stack, window system and typeface renderer, plus 25 native apps. No libc, no Linux underneath. It runs on a 32-bit Intel (i386) machine, and live in a browser tab at joshuatree.jaybulb.com. It is free and open source under Apache 2.0, at github.com/nulljosh/joshuatree.

## What apps does Joshua Tree have?

25 native apps live in its Apps folder, and the dock pins a handful: the Apps folder, Files, Mail, Calendar, Notes, Reminders, Terminal, Chat, Weather, Stocks and Trash. Others include Curbfind (Craigslist deals), Keyrate (a typing test), Bookrank, Quotes and Plan.

## How do I try Joshua Tree?

Open joshuatree.jaybulb.com in a browser, no install. To run it as the real OS on a PC, write the ISO from the GitHub releases to a USB stick and boot from it.

## How does Samantha relate to Joshua Tree?

Joshua Tree is the operating system, Samantha is the assistant in it. She opens its apps, takes notes and answers, and a small copy of her picker runs inside its kernel, in plain C, with the network off.

## How do I contribute?

Open an issue with the bug form, or a pull request with the checklist filled in. Run `./gate.sh` before you push; it runs what CI runs. `git config core.hooksPath .githooks` turns on the same checks as git hooks. Keep the house rules in CLAUDE.md: anything that writes, sends or deletes asks first, every function has a docstring, every new tool has its JavaScript twin, and no model loads without `app/ram_guard.py`. Commit subjects start with the area they touch (`picker: ...`, `site: ...`, `training: ...`); a release is `Release vX.Y.Z: what shipped`.

## Is there a book about Samantha?

Yes, The Turing Book, a picture book with pages that turn, at turing.jaybulb.com/book. It says what she can do, how she works and how to start, one idea a page.

## Can Samantha draw pictures and hold a conversation?

Yes. Ask for a photo, a painting or a logo in one line, then say "make it night time" and she changes the last one. Tell her about your day and she remembers what you just said. On the website both run on bigger models in the cloud.
