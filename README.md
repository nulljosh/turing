<img src="web/samantha-logo.png" width="128" alt="The Turing icon: a tape of coloured cells and a head reading one, which together make a T">

[![test](https://github.com/nulljosh/turing/actions/workflows/test.yml/badge.svg)](https://github.com/nulljosh/turing/actions/workflows/test.yml)
[![deploy](https://github.com/nulljosh/turing/actions/workflows/deploy.yml/badge.svg)](https://github.com/nulljosh/turing/actions/workflows/deploy.yml)
[![train](https://github.com/nulljosh/turing/actions/workflows/train.yml/badge.svg)](https://github.com/nulljosh/turing/actions/workflows/train.yml)
[![release](https://img.shields.io/github/v/release/nulljosh/turing?label=release&color=3352ff)](https://github.com/nulljosh/turing/releases)
[![license](https://img.shields.io/badge/license-Apache%202.0-3352ff)](LICENSE)
[![macOS](https://img.shields.io/badge/macOS-13%2B-3352ff?logo=apple)](https://github.com/nulljosh/turing/releases)
[![weights](https://img.shields.io/badge/weights-Hugging%20Face-3352ff?logo=huggingface)](https://huggingface.co/trommatic/samantha-hands-1.5b-mlx)

**Samantha.** A small, private AI that lives on your Mac and does things for you. Anything that writes, sends or deletes asks first.

## What she does

- **Runs your Mac.** Opens apps, types, sets reminders, plays music, finds files, reads your mail and notes: 173 tools, each picked by a tiny model trained for that one job.
- **Uses websites and apps for you.** "Open python.org, click Downloads and tell me the latest version." "In Notes, click New Note and type groceries." She shows the whole plan, one yes runs it, and she stops at the first surprise. Passwords, payments and "are you a person" checks stay yours.
- **Knows your Mac's apps.** Every app Apple has shipped since 2001: what it does, what replaced it, and which one does the job you have. Ask for iTunes and she opens Music.
- **Speaks six languages.** English, Spanish, French, German, Portuguese and Italian, for commands and her answers to them.
- **Writes code.** `samantha code`, from the source install on a Mac with 16 GB, opens a project folder, fixes a bug or builds a small app, runs the tests, and shows you every change and command before it happens.
- **Comes with you.** The iPhone app runs a small model of its own, or pairs with your Mac by pointing the camera at a code.
- **Stays on your Mac.** The models run locally. Nothing you say leaves the machine unless you ask for the web.
- **Asks first.** Anything that writes, sends or deletes waits for a yes. If she doesn't know, she says so.
- **Learns in the open.** Every model trains on free cloud GPUs (Kaggle) from scripts in this repo, is scored on sealed tests it never trains on, and ships only when it beats the last one.

## How she's measured

| Check | Score | Last measured |
| --- | --- | --- |
| Picks the right tool, 420 sealed requests | 94% | 2026-11-18 |
| Her tools do the right thing | 307 / 307 | 2026-12-23 |
| Fixes a bug or builds a small app | 5 to 7 of 11 over eight full runs (first run: 1 of 6) | 2026-12-18 |
| Everyday questions answered | 62 / 65 (was 47) | 2026-09-21 |
| Confidently wrong answers in those | 0 (was 18) | 2026-09-21 |
| Questions about this project | 29 / 29 | 2026-09-22 |
| A job with several steps | 5.3 s (was minutes) | 2026-09-20 |
| Memory her hands need | 3.5 GB (was 7.6) | 2026-09-20 |

The numbers live in `scripts/stats.py`, which writes `web/stats.json`. The coding bench runs on GitHub every day. The September rows need a Mac with 16 GB to run again.

## Get it

**Mac:** [download the app](https://github.com/nulljosh/turing/releases/download/mac-app/SamanthaGUI.zip), unzip, open. macOS 13 or newer, Apple silicon or Intel, signed and notarized.

**iPhone:** not on the App Store yet. Build it from `ios/` with Xcode.

**From source:**

```sh
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
./.venv/bin/python app/chat.py
```

**Windows and Linux** get her chat, websites, and the tools that don't need a Mac. On Windows she uses your apps too:

```sh
curl -fsSL https://raw.githubusercontent.com/nulljosh/turing/main/install/install.sh | sh    # Linux
irm https://raw.githubusercontent.com/nulljosh/turing/main/install/install.ps1 | iex         # Windows, in PowerShell
```

No model, no GPU, any Mac: `SAMANTHA_NO_LLM=1 ./.venv/bin/python app/chat.py` runs her built-in tools (math, units, dates, weather, disk, definitions, reminders that ask first) without loading a model.

<img src="web/shots/terminal.png" width="600" alt="Samantha in the terminal with no model loaded, answering 14 requests">

`./gate.sh` runs every check (tests, laws, docs coverage, workflows) before a commit.

## How it's built

| Folder | What's in it |
| --- | --- |
| `app/` | the assistant: picker, tools, chat, coding, MCP server |
| `gui/`, `ios/`, `install/` | the Mac app, the iPhone app, Windows and Linux |
| `training/` | how every model is trained, on Kaggle |
| `eval/` | the benches, the sealed tests and the project's laws |
| `web/`, `worker.js` | the site and [The Turing Book](https://turing.jaybulb.com/book/), a picture book that explains her to anyone |

## Docs

[Architecture](docs/ARCHITECTURE.md) · [Training](docs/TRAINING.md) · [Safety](docs/SAFETY.md) · [FAQ](docs/FAQ.md) · [Roadmap](docs/roadmap.md) · [Progress](docs/PROGRESS.md)

Named for Alan Turing, inspired by *Her*. Apache 2.0.
