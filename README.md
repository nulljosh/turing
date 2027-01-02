<img src="web/icon-192.png" width="96" alt="The Turing icon: a tape of coloured cells and a head reading one, which together make a T">

# Turing

A small, private AI that lives on your computer and does things for you. You call her Samantha. Anything that writes, sends or deletes asks first.

[![test](https://github.com/nulljosh/turing/actions/workflows/test.yml/badge.svg)](https://github.com/nulljosh/turing/actions/workflows/test.yml)
[![release](https://img.shields.io/github/v/release/nulljosh/turing?label=release&color=111111)](https://github.com/nulljosh/turing/releases)
[![model](https://img.shields.io/badge/model-samantha--hands--1.5b-14508f?logo=huggingface&logoColor=white)](https://huggingface.co/trommatic/samantha-hands-1.5b-mlx)
[![license](https://img.shields.io/badge/license-Apache%202.0-14508f)](LICENSE)

[![Say the word. In a chat, Samantha is asked to build fireworks, a flight over mountains and a Rubik's cube, look up Alan Turing, find the latest Python, type in Notepad, and draw a fox and a reef. A window beside it shows her doing each one](docs/trailer.gif)](https://turing.jaybulb.com)

**[Try her in your browser](https://turing.jaybulb.com)**

## What she does

- **Uses websites and apps for you.** "Open python.org, click Downloads and tell me the latest version." You see the plan, say yes once, and she stops at the first surprise.
- **Runs your computer.** Apps, files, reminders, music, mail and notes: 218 tools, each one a plain Python function.
- **Works things out exactly.** Sums, units, dates and primes, and since 2026-12-27 cryptography: she reads a shifted message without its key, finds a discrete logarithm, and says whether a Diffie-Hellman prime is safe or weak and why. Arithmetic, not guesswork, and every answer says where the method stops working.
- **Writes code.** `samantha code` opens a coding terminal in a folder: she reads, edits and runs things, and shows every change first.
- **Takes commands in six languages.** English, Spanish, French, German, Portuguese and Italian. In the last five it is everyday commands, such as opening a page, the time, the weather or a reminder, and many short replies come back in your language. Longer conversation is best in English.
- **Stays with you.** Her models run on your computer and your files stay there. A question she looks up goes to DuckDuckGo or Wikipedia.

## Get it

**Mac:** [download the app](https://github.com/nulljosh/turing/releases/download/mac-app/SamanthaGUI.zip), unzip, open. macOS 13 or newer.

**Homebrew, on a Mac or Linux:** `brew install nulljosh/tap/turing`, then `samantha`.

**Linux:** `curl -fsSL https://raw.githubusercontent.com/nulljosh/turing/main/install/install.sh | sh`

**Windows:** `irm https://raw.githubusercontent.com/nulljosh/turing/main/install/install.ps1 | iex`

**Android:** [download the app](https://github.com/nulljosh/turing/releases/download/android-app/Samantha.apk), open it on your phone and allow the install.

**iPhone:** waiting for Apple's review. Until then, build it from `ios/` with Xcode.

**From source:** `python3 -m venv .venv && ./.venv/bin/pip install -r requirements.txt && ./.venv/bin/python app/chat.py`

Her model comes in three sizes and the installers pick the one that fits: from 500 MB of memory up to the full one at 4 GB. With `SAMANTHA_NO_LLM=1` in front she runs her built-in tools and no model, in about 35 MB.

## How good she is

On a Mac she picks the right tool for 94% of 420 sealed requests she never trained on, and her tools pass 307 of 307 checks. Every score, with the ones she misses, is in [Benchmarks](docs/BENCHMARKS.md).

## How it works

![Your words go to an exact router, then a small picker model, then a guard, then a tool. Anything that changes something waits for your yes.](docs/architecture.svg)

[Architecture](docs/ARCHITECTURE.md) · [Training](docs/TRAINING.md) · [Safety](docs/SAFETY.md) · [FAQ](docs/FAQ.md) · [Roadmap](docs/roadmap.md) · [Progress](docs/PROGRESS.md) · [The Turing Book](https://turing.jaybulb.com/book/)

Named for Alan Turing, inspired by *Her*. Apache 2.0.
