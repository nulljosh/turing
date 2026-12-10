<img src="web/logo.svg" width="80" alt="Samantha's logo">

[![test](https://github.com/nulljosh/turing/actions/workflows/test.yml/badge.svg)](https://github.com/nulljosh/turing/actions/workflows/test.yml)
[![deploy](https://github.com/nulljosh/turing/actions/workflows/deploy.yml/badge.svg)](https://github.com/nulljosh/turing/actions/workflows/deploy.yml)
[![train](https://github.com/nulljosh/turing/actions/workflows/train.yml/badge.svg)](https://github.com/nulljosh/turing/actions/workflows/train.yml)
[![release](https://img.shields.io/github/v/release/nulljosh/turing?label=release&color=2a2c31)](https://github.com/nulljosh/turing/releases)
[![license](https://img.shields.io/badge/license-Apache%202.0-2a2c31)](LICENSE)
[![macOS](https://img.shields.io/badge/macOS-13%2B-2a2c31?logo=apple)](https://github.com/nulljosh/turing/releases)
[![weights](https://img.shields.io/badge/weights-Hugging%20Face-2a2c31?logo=huggingface)](https://huggingface.co/trommatic/samantha-hands-1.5b-mlx)

**Samantha.** A small, private AI that lives on your Mac and does things for you. Anything that writes, sends or deletes asks first.

## What she does

- **Runs your Mac.** Opens apps, types, sets reminders, plays music, finds files, reads your mail and notes: 169 tools, each picked by a tiny model trained for that one job.
- **Stays on your Mac.** The models run locally. Nothing you say leaves the machine unless you ask for the web.
- **Asks first.** Anything that writes, sends or deletes waits for a yes. If she doesn't know, she says so.
- **Learns in the open.** Every model trains on free cloud GPUs (Kaggle) from scripts in this repo, is scored on sealed tests it never trains on, and ships only when it beats the last one.

## How she's measured

| Check | Score |
| --- | --- |
| Actions eval | 295 / 295 |
| Project eval | 29 / 29 |
| Knowledge sweep | 62 / 65 (was 47) |
| Confidently wrong answers | 0 (was 18) |
| Picker on unseen requests | 75% (was 6%) |
| Coding bench: fix a bug or build an app | 6 to 7 / 11, each passing 2 of 3 runs (was 1 / 6) |
| Multi-step task | 5.3 s (was minutes) |
| Memory for the hands model | 3.5 GB (was 7.6) |

From `web/stats.json`, rebuilt on every release by `scripts/stats.py`.

## Get it

Download `SamanthaGUI.zip` from [Releases](https://github.com/nulljosh/turing/releases), unzip, open. From source:

```sh
python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt
./.venv/bin/python app/chat.py
```

No model, no GPU, any Mac: `SAMANTHA_NO_LLM=1 ./.venv/bin/python app/chat.py` runs her built-in tools (math, units, dates, weather, disk, definitions, reminders that ask first) without loading a model.

<img src="web/shots/terminal.png" width="600" alt="Samantha in the terminal with no model loaded, answering 14 requests">

`./gate.sh` runs every check (tests, laws, docs coverage, workflows) before a commit.

## How it's built

- `app/`: the assistant (picker, tools, chat, MCP server).
- `gui/`, `swift/`, `ios/`: the Mac app, native helpers, the phone bridge.
- `training/`: how every model is trained; `training/kaggle/rotate.py` runs one Kaggle round a day.
- `eval/`: sealed tests and the project's laws.
- `web/`: the site and [The Turing Book](https://turing.jaybulb.com/book/), a picture book that explains her to anyone.

## Docs

[Architecture](docs/ARCHITECTURE.md) · [Training](docs/TRAINING.md) · [Safety](docs/SAFETY.md) · [FAQ](docs/FAQ.md) · [Roadmap](docs/roadmap.md) · [Progress](docs/PROGRESS.md)

Named for Alan Turing, inspired by *Her*. Apache 2.0.
