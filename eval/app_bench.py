"""Can she code? The app bench: `samantha code` (app/code_cli.py) on small fix-a-bug and build-an-app tasks, headless.

Each task in eval/app_tasks.py starts as a folder of files and one request. A code_cli.Session works on it exactly as in
the terminal (READ, RUN and whole-file edits, at most code_cli.ROUNDS model turns), with every write and command said
yes to. Then the task's own check, which she never sees, runs on a copy of the finished folder: exit 0 is a pass.

Model-written code and commands run here, so the bench only runs in a throwaway CI runner (`CI` set) or with
--sandboxed. It never starts a model: on this Mac every model load goes through app/ram_guard.py and is refused (8 GB
froze twice). .github/workflows/code.yml serves the GGUF with llama.cpp on the runner and points --url at it.

    python3 eval/app_bench.py --url URL [--model NAME] [--only a,b] [--out DIR] [--sandboxed]
    python3 eval/app_bench.py --score DIR    (add up results already written, no model)

Prints one line per task, then the score line, e.g.:
    APPBENCH model=coder fix 2/3 app 1/3 total 3/6
"""
import argparse
import json
import os
import shutil
import re
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "app"))
import app_tasks  # noqa: E402
import harder_tasks  # noqa: E402
import terminal_tasks  # noqa: E402
import code_cli  # noqa: E402

CHECK_TIMEOUT = 90


def lay_out(folder, files):
    """Write a task's starting files into folder."""
    for rel, text in files.items():
        path = os.path.join(folder, rel)
        os.makedirs(os.path.dirname(path) or folder, exist_ok=True)
        with open(path, "w") as f:
            f.write(text)


def judge(work, check):
    """Run check (Python source) against a copy of the finished folder. (passed, last lines of its output)."""
    box = tempfile.mkdtemp(prefix="judge-")
    try:
        try:  # links stay links, so one that points nowhere is for the check to judge
            shutil.copytree(work, os.path.join(box, "w"), symlinks=True, ignore=shutil.ignore_patterns("__pycache__"))
        except (OSError, shutil.Error) as e:  # she left something nobody can read: a failed task, never a lost result
            return False, f"the finished folder could not be read: {type(e).__name__}"
        script = os.path.join(box, "check.py")
        with open(script, "w") as f:
            f.write(check)
        try:
            w = os.path.join(box, "w")  # the check imports her modules from the finished folder, its working folder
            p = subprocess.run([sys.executable, script], cwd=w, capture_output=True, text=True, timeout=CHECK_TIMEOUT,
                               env={**os.environ, "PYTHONPATH": w})
            return p.returncode == 0, (p.stdout + p.stderr)[-1500:]
        except subprocess.TimeoutExpired:
            return False, f"check stopped after {CHECK_TIMEOUT} seconds"
    finally:
        shutil.rmtree(box, ignore_errors=True)


def run_task(task, post=None, log=None):
    """One task, start to judged. A dict: name, kind, passed, seconds, turns, writes, runs, why, messages, said."""
    work = tempfile.mkdtemp(prefix=f"{task['name']}-")
    said, asked = [], []
    lay_out(work, task["files"])
    start = time.time()
    s = code_cli.Session(work, confirm=lambda q: asked.append(q) or True, say=said.append, post=post)
    try:
        s.ask(task["request"])
        crashed = ""
    except Exception as e:  # a crash in the harness is a failed task with its reason, and the bench goes on
        crashed = f"harness crashed: {type(e).__name__}: {e}"
    passed, why = judge(work, task["check"])
    if crashed:
        passed, why = False, crashed
    out = {"name": task["name"], "kind": task["kind"], "tier": task.get("tier", "basic"), "passed": passed, "seconds": round(time.time() - start, 1),
           "turns": sum(1 for m in s.messages if m["role"] == "assistant"),
           "writes": sum(1 for q in asked if q.startswith("Write ")), "runs": sum(1 for q in asked if q.startswith("Run: ")),
           "why": why.strip(), "messages": s.messages, "said": said}
    shutil.rmtree(work, ignore_errors=True)
    if log:
        log(f"{'PASS' if passed else 'FAIL'} {task['name']} ({task['kind']}) {out['seconds']}s turns={out['turns']} "
            f"writes={out['writes']} runs={out['runs']}" + ("" if passed else f" | {out['why'][-200:]!r}"))
    return out


def score_line(results, model):
    """The APPBENCH line: passes per kind and in total, and per tier once the hard tier is in."""
    def part(kind):
        """passed/total for one kind."""
        rows = [r for r in results if r["kind"] == kind]
        return f"{sum(r['passed'] for r in rows)}/{len(rows)}"
    line = f"APPBENCH model={model} fix {part('fix')} app {part('app')} total {sum(r['passed'] for r in results)}/{len(results)}"
    if any(r.get("repeat") for r in results):  # "runs 21/33": every single run, beside the majority score
        line += f" runs {sum(r.get('wins', int(r['passed'])) for r in results)}/{sum(r.get('repeat', 1) for r in results)}"
    tiers = sorted({r.get("tier", "basic") for r in results}, key=lambda t: (t != "basic", t != "hard", t))
    if tiers != ["basic"]:  # more than the basic six, each tier said apart: "basic 6/6 hard 2/5 mutant 30/41"
        for tier in tiers:
            rows = [r for r in results if r.get("tier", "basic") == tier]
            line += f" {tier} {sum(r['passed'] for r in rows)}/{len(rows)}"
    return line


def one_run(task, k, post=None, log=None):
    """Run k (from 1) of a repeated task: it samples from seeds 1000 * k on, so the same harness and model repeat it,
    whether the runs go one after another (repeated) or one runner each (code.yml, --run k)."""
    code_cli.SEED, code_cli.DRAWS[0] = 1000 * k, 0
    return {**run_task(task, post=post, log=log), "run": k}


def repeated(task, n, post=None, log=None):
    """A task run n times, as one result: passed when most runs pass (a tie fails), every run's transcript kept under
    "tries". A 3B model sampling its fixes swings two or three tasks between single runs (4, 8 and 6 of 11 on one
    harness, 2026-12-09), so a single run cannot say whether a change helped."""
    runs = [one_run(task, i + 1, post=post, log=log) for i in range(n)]
    return runs[0] if n == 1 else combined(runs)


def combined(runs):
    """Several runs of one task as one result: passed when most pass, the first passing run's transcript on top."""
    n = len(runs)
    wins = sum(r["passed"] for r in runs)
    best = next((r for r in runs if r["passed"]), runs[0])
    return {**best, "passed": wins * 2 > n, "wins": wins, "repeat": n,
            "seconds": round(sum(r["seconds"] for r in runs), 1), "tries": runs}


def print_score(folder, model):
    """The score line for the task results in folder (one runner per task writes one each, code.yml adds them up)."""
    results, runs = [], {}
    for name in sorted(os.listdir(folder)):
        if name.endswith(".json"):
            with open(os.path.join(folder, name)) as f:
                r = json.load(f)
            if re.search(r"\.run\d+\.json$", name):  # one runner a run (--run k): the runs of a task meet here
                runs.setdefault(r["name"], []).append(r)
            else:
                results.append(r)
    results += [combined(sorted(rs, key=lambda r: r["run"])) for rs in runs.values()]
    results.sort(key=lambda r: r["name"])
    for r in results:
        wins = f" won {r['wins']}/{r['repeat']}" if r.get("repeat") else ""
        print(f"{'PASS' if r['passed'] else 'FAIL'} {r['name']} ({r['kind']}){wins} {r['seconds']}s turns={r['turns']} writes={r['writes']} runs={r['runs']}")
    print(score_line(results, model))
    return 0 if results else 1


def main(argv=None):
    """Run the tasks, write each transcript to --out, print the score line. Exit 0 unless the bench itself broke."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=code_cli.LLM_URL)
    ap.add_argument("--model", default=code_cli.MODEL)
    ap.add_argument("--only", default="", help="comma-separated task names")
    ap.add_argument("--out", default="")
    ap.add_argument("--sandboxed", action="store_true", help="this machine is a throwaway box: run model-written code here")
    ap.add_argument("--score", default="", help="only add up the task results (*.json) already in this folder")
    ap.add_argument("--repeat", type=int, default=1, help="run each task this many times; it passes when most runs do")
    ap.add_argument("--run", type=int, default=0, help="only run K of a repeated task (one runner a run; --score adds them)")
    ap.add_argument("--mutants", default="", help="run eval/mutants.py's tasks instead: comma-separated seeds, or all")
    a = ap.parse_args(argv)
    if a.score:
        return print_score(a.score, a.model)
    if not (os.environ.get("CI") or a.sandboxed):
        print("The app bench runs model-written code: only in CI (CI set) or a throwaway box (--sandboxed). Not here.")
        return 2
    code_cli.LLM_URL, code_cli.MODEL = a.url, a.model
    names = {n.strip() for n in a.only.split(",") if n.strip()}
    if a.mutants:
        import mutants  # eval/mutants.py: runs each seed's tests to find the mutants they catch
        tasks = mutants.tasks(None if a.mutants == "all" else [m.strip() for m in a.mutants.split(",")])
    else:
        tasks = app_tasks.TASKS + (harder_tasks.HARDER + terminal_tasks.TERMINAL if names else [])  # these two only by name
    tasks = [t for t in tasks if not names or t["name"] in names]
    say = lambda line: print(line, flush=True)  # noqa: E731
    results = [one_run(t, a.run, log=say) if a.run else repeated(t, a.repeat, log=say) for t in tasks]
    if a.out:
        os.makedirs(a.out, exist_ok=True)
        for r in results:
            with open(os.path.join(a.out, f"{r['name']}" + (f".run{r['run']}" if a.run else "") + ".json"), "w") as f:
                json.dump(r, f, indent=1)
    line = score_line(results, a.model)
    if a.out:
        with open(os.path.join(a.out, "score.txt"), "w") as f:
            f.write(line + "\n")
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
