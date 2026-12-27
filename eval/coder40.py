"""11.0 bar 2: score a coder on the sealed set eval/sealed/coder40, once, in a throwaway CI runner.

The set (40 tasks, 30 Python and 10 JavaScript) was written blind and is never read before its scored run. This
scorer opens it only when it runs, and prints task ids and pass or fail, never a prompt or a test. Each prompt goes to
the model alone (no harness, no tries, temperature 0); the reply's code is saved as answer.py or answer.mjs and the
task's own test runs on it, as its README says: exit 0 is a pass. Bar 2 says every answer runs in her own sandbox, so
each test runs the way app/tools_code.py runs her scripts: a fresh folder (a copy of the set and the answer), HOME
there, no proxies, her 20 second cap, and a Python answer starts with her GUARD (no network) under her memory cap.
Node keeps the folder, the time cap and a 256 MB heap (its address space outgrows her RLIMIT_AS).

    python3 eval/coder40.py --url URL [--model NAME] [--set DIR] [--shard 0/8] [--out DIR] [--sandboxed]
    python3 eval/coder40.py --score DIR [--model NAME]    # the CODER40 line from every shard's file

Model-written code runs here, so like eval/app_bench.py it refuses to run outside CI (CI set) or --sandboxed. Bar 2:
at least 28 of 40, and more than the untrained Phi-4-mini and the untrained Qwen3-4B on the same set.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "app"))
import code_cli  # noqa: E402
import tools_code  # noqa: E402

SET = os.path.join(HERE, "sealed", "coder40")
TEST_TIMEOUT = tools_code.TIMEOUT  # her sandbox's cap
SYSTEM = ("You are a careful programmer. Answer with the complete program or module in one fenced code block: "
          "everything the task asks for, and nothing that needs input it did not mention.")
EXT = {"python": ".py", "javascript": ".mjs"}
LANGS = {"python": ("python", "py", "python3"), "javascript": ("javascript", "js", "mjs", "node")}


def code_of(reply, lang):
    """The answer's code: the longest fenced block in the task's language (or with no language), else the whole
    reply when it has no fence at all."""
    blocks = [(info.strip().lower(), body) for info, body in re.findall(r"```([^\n]*)\n(.*?)```", reply, re.S)]
    fits = [body for info, body in blocks if not info or info.split()[0] in LANGS[lang]]
    if fits:
        return max(fits, key=len)
    return reply if not blocks else max((b for _, b in blocks), key=len)


def guarded(code):
    """A Python answer behind her sandbox's GUARD, any `from __future__` lines kept first, where Python needs them."""
    lines = code.splitlines()
    future = [ln for ln in lines if ln.startswith("from __future__")]
    rest = [ln for ln in lines if not ln.startswith("from __future__")]
    return "\n".join(future + [tools_code.GUARD, ""] + rest) + "\n"


def sandboxed(task, folder, code):
    """Run the task's test on code in her sandbox (see the module docstring). True on exit 0."""
    work = tempfile.mkdtemp(prefix="coder40-")
    py = task["lang"] == "python"
    try:
        shutil.copytree(folder, os.path.join(work, "set"), ignore=shutil.ignore_patterns("__pycache__"))
        answer = os.path.join(work, "answer" + EXT[task["lang"]])
        with open(answer, "w") as f:
            f.write(guarded(code) if py else code)
        env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
        env["HOME"], env["PYTHONDONTWRITEBYTECODE"] = work, "1"
        runner = [sys.executable] if py else ["node", "--max-old-space-size=256"]
        p = subprocess.run(runner + [task["test"], answer], cwd=os.path.join(work, "set"), env=env, capture_output=True,
                           text=True, stdin=subprocess.DEVNULL, timeout=TEST_TIMEOUT,
                           preexec_fn=tools_code._cap_memory if py else None)
        return p.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
    finally:
        shutil.rmtree(work, ignore_errors=True)


def run_one(task, folder, post=None):
    """One task: ask, then run its test on the answer in her sandbox. A dict with id, lang and passed only (no task text)."""
    reply = code_cli.ask_model([{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["prompt"]}], post)
    return {"id": task["id"], "lang": task["lang"], "passed": sandboxed(task, folder, code_of(reply, task["lang"]))}


def score_line(results, model):
    """The CODER40 line: passes in all and per language."""
    def part(lang):
        """passed/total for one language."""
        rows = [r for r in results if r["lang"] == lang]
        return f"{sum(r['passed'] for r in rows)}/{len(rows)}"
    return f"CODER40 model={model} total {sum(r['passed'] for r in results)}/{len(results)} python {part('python')} javascript {part('javascript')}"


def main(argv=None, post=None):
    """Score the set, write ids and passes to --out, print the CODER40 line. Exit 2 outside a sandbox."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=code_cli.LLM_URL)
    ap.add_argument("--model", default=code_cli.MODEL)
    ap.add_argument("--set", default=SET, help="the set's folder (tests use a made-up one)")
    ap.add_argument("--shard", default="0/1", help="every n-th task from the k-th: a model that reasons first is too slow for one runner")
    ap.add_argument("--out", default="")
    ap.add_argument("--score", default="", help="add up the shards in this folder instead")
    ap.add_argument("--sandboxed", action="store_true", help="this machine is a throwaway box: run model-written code here")
    a = ap.parse_args(argv)
    if a.score:
        found = sorted(glob.glob(os.path.join(a.score, "coder40-*.json")))
        print(score_line([r for path in found for r in json.load(open(path))["results"]], a.model))
        return 0
    if not (os.environ.get("CI") or a.sandboxed):
        print("coder40 runs model-written code: only in CI (CI set) or a throwaway box (--sandboxed). Not here.")
        return 2
    code_cli.LLM_URL, code_cli.MODEL = a.url, a.model
    folder = os.path.abspath(a.set)
    with open(os.path.join(folder, "tasks.jsonl")) as f:
        tasks = [json.loads(line) for line in f if line.strip()]
    k, n = map(int, a.shard.split("/"))
    tasks, results = tasks[k::n], []
    for t in tasks:
        results.append(run_one(t, folder, post))
        print(f"{'PASS' if results[-1]['passed'] else 'FAIL'} {t['id']} ({t['lang']})", flush=True)
    line = score_line(results, a.model)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, f"coder40-{k}.json"), "w") as f:
            json.dump({"line": line, "results": results}, f, indent=1)
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
