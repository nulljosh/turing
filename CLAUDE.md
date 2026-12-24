# Turing

Turing is the project. Samantha is its first model, a small on-device assistant. A future model gets a new name, never "Samantha-2". Resuming the `/loop`? Read `docs/LOOP-HANDOFF.md` first: what is running, what is next, the restart prompt.

## This Mac
8 GB of RAM; loading a model froze it twice. Never train here and never start llama.cpp, Ollama or MLX here: training runs on Kaggle, the benches on GitHub. Every model load goes through `app/ram_guard.py`. Local checks are `./gate.sh` (never `--full`), `python3 tests/test_x.py` from the root, and `--check` modes. One subagent at a time.

## Layout
- `app/`: her code (router `tools.py`, `tools_*`, `harness.py`, `chat.py`, `voice.py`, and `code_cli.py` for `samantha code`).
- `gui/`: the Mac app (its Swift helpers in `gui/helpers/`). `ios/`: the iPhone app. `install/`: Windows, Linux and the `samantha` launcher. `web/` + `worker.js`: turing.jaybulb.com.
- `training/`: data and Kaggle. `eval/`: benches, laws, blind sets. `scripts/`: stats, publishing and the painter. `brand/`: the logo and icon sources.
- Markdown lives in `docs/`; only README.md and CLAUDE.md sit at the root. No AGENTS.md.

## Never
- Read `eval/sealed/` or train on it. CI scores it, once per candidate.
- Commit `data/`, `models/` or adapters. Print or commit `KAGGLE_API_TOKEN`.
- Loosen a bar in `docs/roadmap.md` after it is written.

## Rules the checks enforce
- `eval/laws.py`: anything that writes, sends or deletes is in `WRITES` and asks first. Hidden tools stay in `NOT_FOR_MODELS`. Every `app/` and `scripts/` file has a row in `docs/ARCHITECTURE.md`. No em dashes in docs people read. No Python file over `MAX_LINES` (lower it after a split, never raise it).
- `scripts/stats.py --check`: every function and class has a docstring. `eval/util_diff.py`: every utility has a JavaScript twin in `web/samantha.js`.
- A new tool needs a docstring, a route, its JS twin, a `util_diff` case and an ARCHITECTURE row. A broken tool is a reply in chat, never a crash.

## Shipping
- Work on main, `./gate.sh` before a push, commit subjects start with the area (`picker: ...`, `site: ...`). Check every workflow after a push and fix a red one first. A check that can't run yet skips green, never red.
- Patch for a fix, minor for a new ability, major when a roadmap family's bars all pass. A release: bump `VERSION`, run `python3 scripts/stats.py`, add one line (newest first) to `docs/PROGRESS.md`, commit `Release vX.Y.Z: what shipped`. `release.yml` tags it; `deploy.yml` deploys and checks the live `/stats.json`.
- Keep in step: the landing, README, `docs/BENCHMARKS.md`, `docs/ARCHITECTURE.md`, `docs/TRAINING.md` (at minors), the Hugging Face card (`./scripts/hf_publish.sh`).
- The Mac download: take the `mac-app` artifact of the apps.yml run, `GUI_APP=<Samantha.app> ./gui/package.sh`, then `gh release upload mac-app gui/dist/SamanthaGUI.zip --clobber`.

## Training
`train.yml` runs one Kaggle round a day, the track set by weekday (about 30 GPU hours a week, 2 sessions at once). By hand: `gh workflow run train.yml --ref main -f track=coder|practice|picker|agent`, with `-f again=true` for a second one that day. Scores land on the `train-log` branch. Details in `docs/TRAINING.md`.

## Site
Tokens at the top of `web/landing.css`. Five flat colours, one per section (cobalt, violet, teal, pink, sky), white text on each, on deep navy or white: no beige, no gradients. Every section keeps its `<h2>`, stats come from `stats.json`, `eval/a11y.py` stays clean. Every paid call spends from the Worker's daily `Budget`.
