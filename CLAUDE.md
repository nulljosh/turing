# Turing

Turing is the project. Samantha is its first model, a small on-device assistant; a future model gets a new name.

## The loop
`docs/LOOP-HANDOFF.md` says where things stand, what is next and how to start it again. Read it before resuming the `/loop`, and rewrite it before stopping one.

## The shared iMac
8 GB of RAM, and loading a model froze it twice. Never train here, never start llama.cpp, Ollama or MLX. Training runs on Kaggle, benches on GitHub. Local checks: `./gate.sh` (never `--full`) and `python3 tests/test_x.py` from the root.

## Where things are
- `app/` her code: router `tools.py`, tools in `tools_*`, `harness.py`, `chat.py`, `code_cli.py`. `docs/ARCHITECTURE.md` has a row for every file.
- `gui/` Mac app, `ios/` iPhone app, `install/` Windows, Linux and the `samantha` command, `web/` + `worker.js` the site.
- `training/` data and Kaggle, `eval/` benches and laws, `scripts/` stats and publishing, `brand/` logo and icon.
- `workshop/` experiments by Claude, not her. Each writes its page into `web/play/`.
- Markdown goes in `docs/`. Only README.md and CLAUDE.md sit at the root.

## Never
- Read `eval/sealed/` or train on it.
- Commit `data/`, `models/`, adapters or `KAGGLE_API_TOKEN`.
- Loosen a bar in `docs/roadmap.md`, or raise `MAX_LINES`: split the file.

## Adding a tool
Docstring, route, its JavaScript twin in `web/samantha.js`, a case in `eval/util_diff.py`, a row in `docs/ARCHITECTURE.md`. If it writes, sends or deletes, it goes in `WRITES` and asks first. A broken tool is a reply in chat, never a crash. `eval/laws.py` and `scripts/stats.py --check` enforce this.

## Shipping
- Work on main. Commit subjects start with the area (`picker: ...`, `site: ...`). Watch every workflow after a push and fix a red one first.
- A release: bump `VERSION` (patch for a fix, minor for an ability, major when a roadmap family's bars all pass), run `python3 scripts/stats.py`, add a line to the top of `docs/PROGRESS.md`, commit `Release vX.Y.Z: what shipped` (one short plain sentence: it is the whole GitHub release note). GitHub tags and deploys it. Then `./scripts/hf_publish.sh` and `./scripts/brew_publish.sh`.
- Keep in step: landing, README, `docs/BENCHMARKS.md`, `docs/ARCHITECTURE.md`.
- App builds come from `store.yml`: `gui/package.sh` signs the Mac download, `scripts/appstore-ios.sh` the iPhone app, `scripts/appstore-mac.sh` the Mac App Store app.
- Training: `train.yml` runs one Kaggle round a day. By hand: `gh workflow run train.yml --ref main -f track=coder|practice|picker|agent`. Details in `docs/TRAINING.md`.

## Look
Black and white everywhere, light and dark (Joshua, 2026-12-24). The only colour is the small tape cells and the icon. No beige, no gradients, no coloured buttons or bubbles. Pictures of the apps on the site are real recordings, as GIFs. Tokens: `web/landing.css`, `ios/App/Theme.swift`, `Look` in `gui/SamanthaGUI.swift`.
