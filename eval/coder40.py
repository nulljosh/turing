"""11.0 bar 2: score a coder on the sealed set eval/sealed/coder40, once, in a throwaway CI runner.

The set (40 tasks, 30 Python and 10 JavaScript) was written blind and is never read before its scored run. This
scorer opens it only when it runs, and prints task ids and pass or fail, never a prompt or a test. Each prompt goes to
the model alone (no harness, no tries, temperature 0); the reply's code is saved as answer.py or answer.mjs and the
task's own test runs on it from the set's folder, as its README says: exit 0 is a pass.

    python3 eval/coder40.py --url URL [--model NAME] [--set DIR] [--out DIR] [--sandboxed]

Model-written code runs here, so like eval/app_bench.py it refuses to run outside CI (CI set) or --sandboxed. Bar 2:
at least 28 of 40, and more than the untrained Phi-4-mini and the untrained Qwen3-4B on the same set.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "app"))
import code_cli  # noqa: E402

SET = os.path.join(HERE, "sealed", "coder40")
TEST_TIMEOUT = 60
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


def run_one(task, folder, post=None):
    """One task: ask, save the answer, run its test. A dict with id, lang and passed only (no task text)."""
    reply = code_cli.ask_model([{"role": "system", "content": SYSTEM}, {"role": "user", "content": task["prompt"]}], post)
    work = tempfile.mkdtemp(prefix="coder40-")
    answer = os.path.join(work, "answer" + EXT[task["lang"]])
    with open(answer, "w") as f:
        f.write(code_of(reply, task["lang"]))
    runner = [sys.executable] if task["lang"] == "python" else ["node"]
    try:
        p = subprocess.run(runner + [task["test"], answer], cwd=folder, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=TEST_TIMEOUT)
        passed = p.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        passed = False
    return {"id": task["id"], "lang": task["lang"], "passed": passed}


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
    ap.add_argument("--out", default="")
    ap.add_argument("--sandboxed", action="store_true", help="this machine is a throwaway box: run model-written code here")
    a = ap.parse_args(argv)
    if not (os.environ.get("CI") or a.sandboxed):
        print("coder40 runs model-written code: only in CI (CI set) or a throwaway box (--sandboxed). Not here.")
        return 2
    code_cli.LLM_URL, code_cli.MODEL = a.url, a.model
    folder = os.path.abspath(a.set)
    with open(os.path.join(folder, "tasks.jsonl")) as f:
        tasks = [json.loads(line) for line in f if line.strip()]
    results = []
    for t in tasks:
        results.append(run_one(t, folder, post))
        print(f"{'PASS' if results[-1]['passed'] else 'FAIL'} {t['id']} ({t['lang']})", flush=True)
    line = score_line(results, a.model)
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        with open(os.path.join(a.out, "coder40.json"), "w") as f:
            json.dump({"line": line, "results": results}, f, indent=1)
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
