"""Her JavaScript, measured: 558 small public problems, each with its own tests, for choosing a coder recipe.

The sealed set has only 10 JavaScript tasks and is read once per candidate, so it cannot steer training. This dev set
can: MultiPL-E's JavaScript HumanEval (161) and MBPP (397), MIT, from Hugging Face. A problem goes to the model alone
at temperature 0 (no harness, no tries), in coder40's form; the reply's function and the problem's own asserts run under
node in a scratch folder, with coder40's time and heap caps. These problems are never trained on: they are the Python
benchmarks translated, and the coder kernel's 10-word filter drops rows that overlap those.

    python3 eval/js_bench.py --url URL --shard 0/12 --out DIR     # CI only: model-written code runs here
    python3 eval/js_bench.py --score DIR [--model NAME]           # add the shards up into the JSBENCH line
    python3 eval/js_bench.py --compare BEFORE AFTER               # task by task: won, lost, and how likely by luck
    python3 eval/js_bench.py --check                              # no network, no model
"""
import argparse
import glob
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coder40  # noqa: E402

ROWS_URL = "https://datasets-server.huggingface.co/rows?dataset=nuprl%2FMultiPL-E&config={}&split=test&offset={}&length=100"
SETS = {"humaneval-js": 161, "mbpp-js": 397}
ASK = "Complete this JavaScript function. Answer with the whole function.\n\n```javascript\n{}\n}}\n```"


def fetch(config, size, tries=6):
    """Every problem of one set, in order, from Hugging Face's rows API; raises when the count is not the known size."""
    rows = []
    while len(rows) < size:
        for attempt in range(tries):
            try:
                with urllib.request.urlopen(ROWS_URL.format(config, len(rows)), timeout=60) as r:
                    got = [x["row"] for x in json.load(r)["rows"]]
                break
            except (OSError, ValueError):
                if attempt == tries - 1:
                    raise
                time.sleep(10 * (attempt + 1))
        if not got:
            break
        rows += got
    if len(rows) != size:
        raise ValueError(f"{config}: {len(rows)} problems, not {size}")
    return [{"id": f"{config}/{r['name']}", "prompt": r["prompt"], "tests": r["tests"]} for r in rows]


def passes(code, tests):
    """Whether code passes the problem's asserts under node: a fresh folder, HOME there, coder40's time and heap caps."""
    work = tempfile.mkdtemp(prefix="jsbench-")
    try:
        path = os.path.join(work, "answer.cjs")  # the asserts use require, so an export keyword is dropped
        with open(path, "w") as f:
            f.write(re.sub(r"^export (default )?(?=(async )?function|const|let|class)", "", code, flags=re.M) + "\n" + tests + "\n")
        env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
        env["HOME"] = work
        return subprocess.run(["node", "--max-old-space-size=256", path], cwd=work, env=env, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=coder40.TEST_TIMEOUT).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False
    finally:
        shutil.rmtree(work, ignore_errors=True)


def run_one(task, post=None):
    """Ask for one problem and run its tests. The reply is kept: this is a dev set, and its failures are there to read."""
    chat = [{"role": "system", "content": coder40.SYSTEM}, {"role": "user", "content": ASK.format(task["prompt"].rstrip())}]
    reply = coder40.code_cli.ask_model(chat, post) or ""
    if reply.startswith("(no local model answered"):
        sys.exit(f"the model server stopped answering at {task['id']}: no score")  # never counted as her wrong answer
    return {"id": task["id"], "passed": passes(coder40.code_of(reply, "javascript"), task["tests"]), "reply": reply}


def load(folder):
    """{id: passed} from every shard file under folder."""
    out = {}
    for path in glob.glob(os.path.join(folder, "**", "js-*.json"), recursive=True):
        with open(path) as f:
            out.update({r["id"]: r["passed"] for r in json.load(f)})
    return out


def score_line(results, model):
    """The JSBENCH line: passes in all and per set. A missing shard shows as a smaller total."""
    part = lambda name: [ok for i, ok in results.items() if i.startswith(name + "/")]  # noqa: E731
    sets = " ".join(f"{name} {sum(part(name))}/{len(part(name))}" for name in SETS)
    short = "" if len(results) == sum(SETS.values()) else f" INCOMPLETE, {sum(SETS.values())} expected"
    return f"JSBENCH model={model} total {sum(results.values())}/{len(results)} {sets}{short}"


def compare_line(before, after):
    """Both runs on the problems they share: what was won, what was lost, and the two-sided sign test's p."""
    both = before.keys() & after.keys()
    won = sum(after[i] and not before[i] for i in both)
    lost = sum(before[i] and not after[i] for i in both)
    n = won + lost
    p = min(1.0, 2 * sum(math.comb(n, i) for i in range(min(won, lost) + 1)) / 2 ** n)
    return f"JSCOMPARE {sum(before[i] for i in both)} to {sum(after[i] for i in both)} of {len(both)}, won {won}, lost {lost}, p={p:.3f}"


def check():
    """The runner, the sharding and the arithmetic on made-up problems."""
    tests = "const assert = require('node:assert');\nassert.deepEqual(twice(3), 6);"
    if shutil.which("node"):
        assert passes("function twice(n) { return n * 2; }", tests) and passes("export function twice(n) { return n * 2; }", tests)
        assert not passes("function twice(n) { return n + 2; }", tests) and not passes("", tests)
    a = {"humaneval-js/a": True, "humaneval-js/b": False, "mbpp-js/c": False}
    b = {"humaneval-js/a": True, "humaneval-js/b": True, "mbpp-js/c": False}
    assert score_line(a, "m").startswith("JSBENCH model=m total 1/3 humaneval-js 1/2 mbpp-js 0/1 INCOMPLETE")
    assert compare_line(a, b) == "JSCOMPARE 1 to 2 of 3, won 1, lost 0, p=1.000"
    assert "p=0.002" in compare_line({str(i): False for i in range(10)}, {str(i): True for i in range(10)})
    assert ASK.format("function f(x){").endswith("function f(x){\n}\n```")
    print("js_bench ok")


def main():
    """Score a shard, add shards up, compare two runs, or check."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=coder40.code_cli.LLM_URL)
    ap.add_argument("--model", default=coder40.code_cli.MODEL)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--out", default="bench-out")
    ap.add_argument("--score", default="")
    ap.add_argument("--compare", nargs=2)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check()
    if a.score:
        return print(score_line(load(a.score), a.model))
    if a.compare:
        return print(compare_line(load(a.compare[0]), load(a.compare[1])))
    if not os.environ.get("CI"):
        sys.exit("js_bench runs model-written code: only in CI (CI set). Not here.")
    coder40.code_cli.LLM_URL, coder40.code_cli.MODEL = a.url, a.model
    k, n = map(int, a.shard.split("/"))
    tasks = [t for config, size in SETS.items() for t in fetch(config, size)][k::n]
    results = []
    for t in tasks:
        results.append(run_one(t))
        print("PASS" if results[-1]["passed"] else "FAIL", t["id"], flush=True)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"js-{k}.json"), "w") as f:
        json.dump(results, f, indent=1)
    print(f"shard {a.shard}: {sum(r['passed'] for r in results)}/{len(results)}")


if __name__ == "__main__":
    main()
