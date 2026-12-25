#!/usr/bin/env python3
"""Her coder's dev scores on Kaggle's two T4s: every JavaScript, whole-program and EvoEval problem, in under an hour.

GitHub's machines write two or three words a second, so there a model that reasons takes four hours over a third of the
problems (.github/workflows/code.yml). This asks the same questions with the same scripts (eval/js_bench.py and
eval/program_bench.py, cloned from main), llama.cpp version, 4-bit file and thinking budget, 24 at a time on each GPU
(training/llama_gpu.py, put above this file by track.py). The sealed sets stay on GitHub: nothing here reads them.

    gh workflow run train.yml -f track=score      # track.py's SETTINGS say what to score

Settings: GGUF, a link to the 4-bit file; THINK, the budgets to try ("4096", or "4096 8192"); WHO, "base", "tuned" (the
coder kernel's newest adapter over that file) or both; SETS, any of "js prog evo"; EVERY, 1 for all problems, 4 for a quarter.
Output: WHO-THINK/js-0.json, prog-0.json and evo/prog-0.json, which the two scripts' --compare reads, and lines starting
with SCORE. Needs a GPU, so only --check runs anywhere else:

    python3 training/kaggle/score/kernel.py --check
"""
import glob
import json
import os
import random
import subprocess
import sys
import threading
import time

GGUF = os.environ.get("GGUF", "")
THINK = [int(n) for n in os.environ.get("THINK", "4096").split()]
WHO, SETS = os.environ.get("WHO", "base tuned").split(), os.environ.get("SETS", "js prog evo").split()
EVERY = int(os.environ.get("EVERY", "1"))
WORK, REPO = os.environ.get("WORK", "/kaggle/working"), os.environ.get("REPO", "/tmp/turing")


def benches():
    """(js_bench, program_bench) from a fresh clone of main, their tests held to one a core."""
    if not os.path.isdir(REPO):
        subprocess.run(["git", "clone", "-q", "--depth", "1", "https://github.com/nulljosh/turing", REPO], check=True, timeout=600)
    os.environ.update(CI="1", SAMANTHA_HEADLESS="1")
    sys.path.insert(0, os.path.join(REPO, "eval"))
    import js_bench
    import program_bench
    turn = threading.Semaphore(os.cpu_count() or 4)

    def in_turn(test):
        """A test that waits for a free core: thirty at once would run into their own time limits."""
        def run(*a):
            """The test, once a core is free."""
            with turn:
                return test(*a)
        return run
    for bench in (js_bench, program_bench):
        bench.passes = in_turn(bench.passes)
    return js_bench, program_bench


def questions(js, prog):
    """{set: (bench, its problems)}. The program sets first run every reference answer, a few at a time."""
    from concurrent.futures import ThreadPoolExecutor
    out = {}
    if "js" in SETS:
        out["js"] = js, [t for config, size in js.SETS.items() for t in js.fetch(config, size)][::EVERY]
    for name in ("prog", "evo"):
        if name in SETS:
            with ThreadPoolExecutor(4) as pool:
                out[name] = prog, [t for part in pool.map(lambda k: prog.tasks_for(k * EVERY, 4 * EVERY, name == "evo"), range(4)) for t in part]
    return out


def seats(think):
    """Answers at once on a card: 24 with 4096 tokens to think, fewer with more, so they fit its memory."""
    return min(24, 24 * 5120 // (think + 1024))


def poster(address, note):
    """ask_model's post for one server: a server that died is waited for, twice. note gets the reply's length in tokens and
    whether its thinking had to be ended."""
    def post(body):
        """The reply to one request, its reasoning left out."""
        for left in (2, 1, 0):
            try:
                got = call(address, "/v1/chat/completions", json.loads(body))  # noqa: F821, llama_gpu.py
                said = got["choices"][0]["message"]
                note.update(tokens=got["usage"]["completion_tokens"], cut=(said.get("reasoning_content") or "").rstrip().endswith(WRAP_UP))  # noqa: F821
                return said["content"] or ""
            except (OSError, ValueError, KeyError):
                if not left or not up(address, 300):  # noqa: F821
                    raise
    return post


def lora():
    """The coder kernel's newest adapter as a GGUF LoRA, made by llama.cpp's own converter."""
    from huggingface_hub import snapshot_download
    adapter = os.path.dirname(glob.glob("/kaggle/input/**/coder-adapter/adapter_config.json", recursive=True)[0])
    with open(os.path.join(adapter, "adapter_config.json")) as f:
        # its settings without the list of its weight files: with that list there, the converter opens them
        base = snapshot_download(json.load(f)["base_model_name_or_path"], allow_patterns=["*.json"], ignore_patterns=["*.index.json"])
    unpack(f"https://github.com/ggml-org/llama.cpp/archive/refs/tags/{LLAMA}.tar.gz", "/tmp/src")  # noqa: F821
    subprocess.run([sys.executable, "/tmp/src/convert_lora_to_gguf.py", adapter, "--base", base, "--outtype", "f16", "--outfile", "/tmp/lora.gguf"],
                   check=True, timeout=900, env=dict(os.environ, PYTHONPATH="/tmp/src/gguf-py"))
    return "/tmp/lora.gguf"


def score(name, think, asked, at):
    """Ask every question of one model, keep the replies, print a line a set. Returns {problem: passed}."""
    import coder40
    coder40.code_cli.THINK = think
    began, all_ = time.time(), [(what, bench, t) for what, (bench, tasks) in asked.items() for t in tasks]
    random.Random(1).shuffle(all_)  # the long programs among the short functions

    def ask(job, address):
        """(its set, the problem's row, with the reply's length in it)."""
        note = {}
        return job[0], {**job[1].run_one(job[2], poster(address, note)), **note}
    got = on_cards(at, seats(think), ask, all_)  # noqa: F821
    for what, (bench, tasks) in asked.items():
        folder = os.path.join(WORK, name, "evo" if what == "evo" else "")
        os.makedirs(folder, exist_ok=True)
        rows = [r for w, r in got if w == what]
        with open(os.path.join(folder, f"{'js' if what == 'js' else 'prog'}-0.json"), "w") as f:
            json.dump(rows, f, indent=1)
        cut = [r["passed"] for r in rows if r["cut"]]
        print(f"SCORE {name.split('-')[0]} think={think} {what} {sum(r['passed'] for r in rows)}/{len(rows)} "
              + bench.score_line({r["id"]: r["passed"] for r in rows}, name).partition(" total ")[2].partition(" ")[2]
              + f"; {sum(r['tokens'] for r in rows) / max(1, len(rows)):.0f} tokens a reply, {len(cut)} out of thinking time, {sum(cut)} of those right", flush=True)
    print(f"{name} took {(time.time() - began) / 60:.0f} min", flush=True)
    return {r["id"]: r["passed"] for _, r in got}


def main():
    """Every model asked for, at every budget, on every GPU here; then the tuned one against its base, problem by problem."""
    cards = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.count("GPU ")
    if not cards:
        sys.exit("No GPU. On Kaggle: Accelerator: GPU T4 x2.")
    began = time.time()
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "nodejs-wheel-binaries==22.20.0"], check=True, timeout=600)
    os.environ["PATH"] += os.pathsep + os.path.dirname(node_path())  # noqa: F821, js_rows.py
    js, prog = benches()
    asked = questions(js, prog)
    print("asked", {k: len(t) for k, (_, t) in asked.items()}, f"ready after {(time.time() - began) / 60:.1f} min", flush=True)
    exe, model = get_llama(GGUF)  # noqa: F821
    done = {}
    for who in WHO:
        extra = ("--lora", lora()) if who == "tuned" else ()
        for think in THINK:
            at = start_cards(exe, model, cards, seats(think), think, *extra)  # noqa: F821
            done[who, think] = score(f"{who}-{think}", think, asked, at)
            stop_cards()  # noqa: F821
    for think in THINK:
        if ("base", think) in done and ("tuned", think) in done:
            print(f"SCORE tuned against base, think={think}: {js.compare_line(done['base', think], done['tuned', think])}", flush=True)


def self_check():
    """The pure parts, no model and no network."""
    seen, note = [], {}
    globals().update(WRAP_UP="Time.", up=lambda at, s: True, call=lambda at, path, body: seen.append(at) or {
        "choices": [{"message": {"content": body["messages"], "reasoning_content": "hm Time.\n"}}], "usage": {"completion_tokens": 7}})
    assert poster("card 1", note)(b'{"messages": "hi"}') == "hi" and seen == ["card 1"] and note == {"tokens": 7, "cut": True}
    assert (seats(0), seats(4096), seats(8192)) == (24, 24, 13)
    print("score kernel ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else main()
