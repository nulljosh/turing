# Turing

Turing is the project. Samantha is its first model, a small on-device assistant. A future model gets a new name, never "Samantha-2".

## This Mac
8 GB of RAM. Loading a model froze it twice (2026-12-08). Never train here, and never start llama.cpp, Ollama or MLX here: training runs on Kaggle. Every model load goes through `app/ram_guard.py`. Local checks are `./gate.sh` (never `--full`), unit tests and `--check` modes. Run one subagent at a time.

## Layout
- `app/`: her code (router `tools.py`, `tools_*`, `harness.py`, `chat.py`, `voice.py`).
- `eval/`: checks and blind sets. `eval/sealed/` is never read before its scored run and never trained on.
- `scripts/`: stats and publishing. `tests/`: run `python3 tests/test_x.py` from the root.
- `training/`: data and Kaggle.
- `web/` + `worker.js`: turing.jaybulb.com. `gui/`: the Mac app. `install/`: Windows, Linux and the `samantha` launcher.
- Markdown lives in `docs/`. Only README.md and CLAUDE.md sit at the root. No AGENTS.md, no loose files. Never commit `data/`, `models/` or adapters.

## Talking to Joshua
TL;DR, as short as possible. Speak up when something is done, broken, or needs him.

## Shipping
Work on main. Run `./gate.sh` before a push. Semver is honest: patch for a fix, minor for a new ability, major when a roadmap family's bars all pass. Commit subjects start with the area they touch (`picker: ...`, `site: ...`). A release: bump `VERSION`, run `python3 scripts/stats.py`, add one line (newest first) to `docs/PROGRESS.md`, commit `Release vX.Y.Z: what shipped`. `release.yml` tags it and `deploy.yml` deploys the site and checks the live `/stats.json`. Check every workflow after a push and fix a red one first. A check that can't run yet skips green, never red.

## Rules the checks enforce
- `eval/laws.py`: anything that writes, sends or deletes is in `WRITES` and asks first. Hidden tools stay in `NOT_FOR_MODELS`. Every `app/` and `scripts/` file has a row in `docs/ARCHITECTURE.md`. No em dashes in docs people read. No Python file over `MAX_LINES` (lower it after a split, never raise it).
- `scripts/stats.py --check`: every function and class has a docstring.
- `eval/util_diff.py`: every utility has a JavaScript twin in `web/samantha.js`.
- A new tool needs a docstring, a route, its JS twin, a `util_diff` case and an ARCHITECTURE row.
- A broken tool is a reply in chat, never a crash.

## Training
`.github/workflows/train.yml` runs `training/kaggle/rotate.py` every 6 hours: one Kaggle round a day, the track set by weekday (coder 3 days, picker 2, tools 2; free T4, about 30 GPU hours a week, 2 sessions at once). `training/kaggle/refresh_data.py` refreshes the dataset first, and `nightly.py` logs each round, its hard-set score and the best round to the `train-log` branch. Details in `docs/TRAINING.md`. The token is the `KAGGLE_API_TOKEN` secret; never print or commit it.

## Site
Tokens at the top of `web/landing.css`. One accent, silver (#d3d6db dark, #3a3d44 light): no reds, oranges or yellows. Every section keeps its `<h2>`. Stats come from `stats.json`, and `eval/a11y.py` must stay clean. Every model run and voice character spends from the Worker's daily `Budget`; a new paid call must too.

## After a ship
Keep these in step: the landing, README, `docs/TRAINING.md` (at minors), `docs/ARCHITECTURE.md`, and the Hugging Face card (`./scripts/hf_publish.sh`). The Mac download is the `mac-app` release: `./gui/package.sh`, then `gh release upload mac-app gui/dist/SamanthaGUI.zip --clobber`.

## The loop
`docs/LOOP-HANDOFF.md` holds the live `/loop` and its restart prompt. Read it before resuming.
