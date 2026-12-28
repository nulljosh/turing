"""Run a training track on Kaggle (the coder or the tool and terminal head), the way nightly.py runs the picker.

Each call: if the track's kernel is busy, do nothing. Otherwise log the finished round's score lines (the kernel prints
lines starting with its PREFIX: CODER or AGENT) as one line in eval/kaggle-TRACK.log, then, on the track's day, push
the next round with a new seed. A refused push (quota, or Kaggle's 2 GPU sessions) is a note the next call replaces.
`rotate.py` runs it from `.github/workflows/train.yml`; the log lives on the train-log branch.

    python3 training/kaggle/track.py coder     # needs KAGGLE_API_TOKEN
    python3 training/kaggle/track.py --check   # self-check, no network
"""
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
TRACKS = {"coder": "CODER", "practice": "PRACTICE", "score": "SCORE", "agent": "AGENT", "talk": "TALK"}
PARTS = {  # files from training/ put above a track's kernel, in this order: each uses names from the ones before it
    "coder": ("fix_rows.py", "js_rows.py", "self_rows.py", "lang_rows.py", "tongue_rows.py", "practice.py", "heldout.py", "looped.py"),
    "practice": ("fix_rows.py", "js_rows.py", "self_rows.py", "lang_rows.py", "tongue_rows.py", "practice.py", "shell_practice.py", "llama_gpu.py"),
    "score": ("js_rows.py", "llama_gpu.py"),
    "agent": ("../eval/bfcl.py", "shell_rows.py"),
    "talk": ("talk_rows.py",),
}
GGUF = "https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF/resolve/main/Nanbeige4.3-3B-Q4_K_M.gguf"
SETTINGS = {  # {track: {name: value}} baked above its kernel: a Kaggle script kernel has no environment of its own
    # Joshua said yes to this base on 2026-12-25 (docs/LOOP-HANDOFF.md): it reasons before it answers
    "practice": {"BASE": "Nanbeige/Nanbeige4.3-3B", "GGUF": GGUF, "THINK": 4096, "TASKS": 3500, "TRIES": 3, "PRACTICE_MIN": 420},
    "score": {"GGUF": GGUF, "THINK": "4096 8192", "WHO": "base"},
    "coder": {"BASE": "Nanbeige/Nanbeige4.3-3B", "REVISION": "1839e48bbb22c1991b1b7ff53122a26d981fc82d", "THINK": 4096, "MICRO": 1, "BUDGET_MIN": 420, "LR": "5e-5",
              "OWN_ROWS": 2000},  # bar 3 had room with 3000 (0.397 a byte against 0.524), so more of the round is her own answers
}
REFUSED = " (next round refused, retrying)"


def kaggle(*args):
    """Run the kaggle CLI, return its stdout ('' on failure, after printing what Kaggle said)."""
    done = subprocess.run(["kaggle", *args], capture_output=True, text=True, timeout=600)
    if done.returncode:
        print("kaggle", args[0], args[1], "failed:", (done.stdout + done.stderr).strip()[-400:])
    return done.stdout if done.returncode == 0 else ""


def log_path(track):
    """Where a track's rounds are logged."""
    return os.path.join(ROOT, "eval", f"kaggle-{track}.log")


def summary(text, prefix):
    """The kernel's score lines folded into one log field: 'base ... | tuned ... | train ...', or 'no scores'."""
    found = re.findall(rf"{prefix} ((?:base|tuned|train|rows|heldout|self)[^\\\"\n]*)", text)
    seen = []
    for f in found:
        f = f.strip()
        if f not in seen:
            seen.append(f)
    return " | ".join(seen) or "no scores"


def resume(lines):
    """(lines, retry): a last line marked REFUSED is unmarked and its push retried, never logged twice."""
    if lines and lines[-1].endswith(REFUSED):
        return lines[:-1] + [lines[-1][: -len(REFUSED)]], True
    return lines, False


def head(track, seed):
    """The lines put above the kernel: Kaggle script kernels have no environment of their own."""
    return "import os\n" + "".join(f'os.environ.setdefault("{k}", "{v}")\n' for k, v in {"SEED": seed, "TRACK": track, **SETTINGS.get(track, {})}.items())


def bundle(track, seed):
    """The one script Kaggle runs: the head, CODE_SYSTEM (app/code_cli.py's prompt word for word), the track's PARTS (each
    up to its __main__ block), then the kernel itself."""
    text = head(track, seed)
    if track in PARTS:
        sys.path.insert(0, os.path.join(ROOT, "app"))
        os.environ.setdefault("SAMANTHA_HEADLESS", "1")
        import code_cli
        import plank_card
        text += f"CODE_SYSTEM = {code_cli.SYSTEM!r}\nHANDS = {code_cli.HANDS!r}\nPLANK_CARD = {plank_card.CARD!r}\n"
        if track == "practice":  # it runs her commands as `samantha code` does
            import code_pipes
            text += f"PIPES = {open(code_pipes.__file__).read()!r}\nimport os\nimport re\nimport shlex\n"
            text += inspect.getsource(code_pipes.shell_signs) + "\n\n" + inspect.getsource(code_pipes.line_of) + "\n\n"
        for part in PARTS[track]:
            text += open(os.path.join(ROOT, "training", part)).read().split('\nif __name__ == "__main__":')[0] + "\n\n"
    return text + open(os.path.join(HERE, track, "kernel.py")).read()


def launch(track, seed):
    """Push the track's kernel with this seed baked in; returns the CLI's output."""
    src = os.path.join(HERE, track)
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "kernel.py"), "w") as f:
            f.write(bundle(track, seed))
        shutil.copy(os.path.join(src, "kernel-metadata.json"), d)
        return kaggle("kernels", "push", "-p", d)


def read_outputs(folder):
    """Every .log and .json file Kaggle wrote under folder, subfolders included, as one text. The coder's output holds
    its adapter folder too (coder-adapter/), which open() cannot read: 2026-12-09, coder round 1 never got logged."""
    return "".join(open(os.path.join(root, f), errors="replace").read()
                   for root, _, files in sorted(os.walk(folder)) for f in sorted(files) if f.endswith((".log", ".json")))


def plain(text):
    """The words of a Kaggle .log, which is a JSON list of {"data": ...} pieces; other text comes back as it is."""
    return "".join(json.loads(f'"{d}"') for d in re.findall(r'"data":\s*"((?:[^"\\]|\\.)*)"', text)) or text


def main(track, may_launch=True, beside=False):
    """Log the track's finished round if one is waiting, then push the next when may_launch (rotate.py: its day).
    Never pushes over a running kernel unless beside is set (a round asked for by hand: the running one finishes as its
    own Kaggle version, its scores stay there, and the log follows the new one). Prints one line saying which; returns True only when a round was pushed."""
    meta = json.load(open(os.path.join(HERE, track, "kernel-metadata.json")))
    kernel = meta["id"]
    path = log_path(track)
    lines, retry = resume(open(path).read().splitlines() if os.path.exists(path) else [])
    if retry:
        lines = lines[:-1]  # a refused push is only a note: the retry replaces it
    status = kaggle("kernels", "status", kernel)
    running = bool(re.search(r"RUNNING|QUEUED", status))
    if "ERROR" in status:  # the end of its log, every time we look, until the next round replaces it
        with tempfile.TemporaryDirectory() as d:
            kaggle("kernels", "output", kernel, "-p", d, "-o", "--file-pattern", r".*\.log$")
            print(f"{track} failed on Kaggle, and this is how it ended:\n{plain(read_outputs(d))[-6000:]}")
    if "QUEUED" in status:  # it may be waiting for a notebook it reads from
        for source in meta.get("kernel_sources", []):
            print(f"{track} reads {source}:", kaggle("kernels", "status", source).strip())
    if running and not (beside and may_launch):
        return print(f"{track} busy:", status.strip())
    now = time.strftime("%Y-%m-%d %H:%M", time.gmtime())
    logged = False
    if not running and lines and " launched " in lines[-1]:  # the round it pushed has finished
        if not status:
            return print(f"{track}: no answer from Kaggle (token or network), nothing logged")
        with tempfile.TemporaryDirectory() as d:
            kaggle("kernels", "output", kernel, "-p", d, "-o", "--file-pattern", r".*\.(log|json)$")
            text = read_outputs(d)
        lines.append(f"{now} {'error' if 'ERROR' in status else 'complete'} {summary(text, TRACKS[track])}")
        logged = True
        print(lines[-1])
        print("\n".join(re.findall(r"(?:base|tuned) confusion \(gold, said\):[^\n]{0,600}", plain(text))))  # where a tools round goes wrong
    if may_launch:
        seed = 200 + sum(" launched " in line for line in lines)
        pushed = launch(track, seed).strip()
        found = re.search(r"[Vv]ersion (\d+)", pushed)
        ok = "successfully pushed" in pushed
        lines.append(f"{now} launched seed={seed} v={found.group(1) if found else '?'}" if ok else f"{now} push refused seed={seed}{REFUSED}")
        print(lines[-1], "->", pushed[:120])
    elif not logged:
        return print(f"{track}: nothing finished, not its day")
    with open(path, "w") as f:
        f.write("\n".join(lines) + "\n")
    return may_launch and ok


def demo():
    """Self-check of the log parsing, the retry rule and the kernel head, no network."""
    log = '{"data": "CODER rows=6000 seed=201 base=microsoft/Phi-4-mini-instruct\\n"}{"data": "CODER base humaneval+ 41.5% mbpp+ 52.0% n=164/378\\n"}' \
          '{"data": "CODER tuned humaneval+ 45.1% mbpp+ 53.3% n=164/378\\n"}'
    got = summary(log, "CODER")
    assert got.startswith("rows=6000") and "base humaneval+ 41.5%" in got and "tuned humaneval+ 45.1%" in got, got
    assert summary("nothing", "AGENT") == "no scores"
    assert plain('[{"stream_name":"stderr","time":1.2,"data":"no \\"GPU\\"\\n"},{"data":"end"}]') == 'no "GPU"\nend' and plain("x") == "x"
    with tempfile.TemporaryDirectory() as d:  # a kernel's output with a folder in it, as the coder's has
        os.makedirs(os.path.join(d, "coder-adapter"))
        open(os.path.join(d, "coder-adapter", "adapter_config.json"), "w").write("{}")
        open(os.path.join(d, "coder.log"), "w").write(log)
        assert "tuned humaneval+ 45.1%" in summary(read_outputs(d), "CODER")
    a = "2026-12-09 08:00 push refused seed=201" + REFUSED
    assert resume([a]) == (["2026-12-09 08:00 push refused seed=201"], True) and resume(["x"]) == (["x"], False)
    assert 'setdefault("SEED", "205")' in head("coder", 205)
    script = bundle("coder", 205)  # one file that compiles, with her prompt and the row maker above the kernel
    compile(script, "kernel.py", "exec")
    assert "CODE_SYSTEM = 'You are Samantha" in script and "def fix_chats(" in script and "def self_check(" in script and "def self_chats(" in script
    drill = bundle("practice", 205)
    compile(drill, "kernel.py", "exec")
    assert "def practice_chats(" in script and "def load_tasks(" in drill and "WORKER = " in drill and "def heldout(" not in drill
    assert script.index("def fix_chats(") < script.index("def self_check(") and "fix_rows ok" in script
    scorer = bundle("score", 205)
    compile(scorer, "kernel.py", "exec")
    assert scorer.index("def on_cards(") < scorer.index("def questions(") and scorer.count('if __name__ == "__main__":') == 1
    tools = bundle("agent", 205)
    compile(tools, "kernel.py", "exec")
    assert tools.index("def match_one(") < tools.index("def decide(") and tools.count('if __name__ == "__main__":') == 1
    talk = bundle("talk", 205)
    compile(talk, "kernel.py", "exec")
    assert talk.index("def field_rows(") < talk.index("def lesson(") and talk.count('if __name__ == "__main__":') == 1
    for t in TRACKS:
        meta = json.load(open(os.path.join(HERE, t, "kernel-metadata.json"))) if os.path.exists(os.path.join(HERE, t, "kernel-metadata.json")) else None
        assert meta is None or (meta["is_private"] and meta["enable_gpu"] and meta["code_file"] == "kernel.py"), t
    print("track ok")


if __name__ == "__main__":
    if "--check" in sys.argv or len(sys.argv) < 2:
        demo()
    elif sys.argv[1] in TRACKS:
        main(sys.argv[1])
    else:
        sys.exit(f"unknown track {sys.argv[1]}: one of {', '.join(TRACKS)}")
