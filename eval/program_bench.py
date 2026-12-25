"""Whole programs, measured: about 200 public problems that ask for a complete program or a complete class.

Untrained, her coder passes about 7 in 10 single functions (HumanEval+, MBPP+, eval/js_bench.py) but 18 of 40 on the
sealed set, which is read once per candidate and never to choose a recipe. This dev set asks whether size is the
difference. Two parts: contests, the easier problems (rating up to 1400) in the valid and test splits of DeepMind's
code_contests (CC BY 4.0), a program that reads standard input; and classes, FudanSELab's ClassEval (MIT), a whole
Python class from its skeleton. The model alone, temperature 0, in coder40's form; every program runs behind her
sandbox's GUARD with coder40's time and memory caps. A problem counts only when its own reference answer passes here, so a
missing library or a contest with several right answers is left out, never scored as her mistake. Never trained on.

With --evo it asks EvoEval instead (Apache-2.0): about 500 functions made from HumanEval with harder, odder or longer
wording. The two sets above sit near a floor and the single functions near a ceiling; this one has room both ways.

    python3 eval/program_bench.py [--evo] --url URL --shard 0/12 --out DIR     # CI only: other people's and model-written code runs
    python3 eval/program_bench.py --score DIR [--model NAME]           # the PROGBENCH line
    python3 eval/program_bench.py --compare BEFORE AFTER               # task by task, with a sign test
    python3 eval/program_bench.py --check                              # no network, no model
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import coder40  # noqa: E402
import js_bench  # noqa: E402

ROWS_URL = "https://datasets-server.huggingface.co/rows?dataset={}&config=default&split={}&offset={}&length={}"
CONTESTS, CLASSES = "deepmind%2Fcode_contests", "FudanSELab%2FClassEval"
MAX_RATING = 1400
TESTS_MAX = 12  # inputs run per contest problem, the public ones first
PYTHON3 = 3     # code_contests' number for a Python 3 solution
ASK_CONTEST = "{}\n\nWrite a complete Python program that reads the input from standard input and prints the answer."
EVO = ("difficult", "creative", "combine", "subtle", "tool_use")
EVO_URL = "https://huggingface.co/datasets/evoeval/EvoEval_{}/resolve/main/test.jsonl"
EVO_ROW = 300_000  # bytes a row: a few problems carry megabytes of test input, too long for a script
ASK_FUNCTION = "Complete this function, with the imports it needs.\n\n```python\n{}\n```"
ASK_CLASS = "Write this whole Python class, every method filled in, with the imports it needs.\n\n```python\n{}\n```"


def rows(dataset, split, total, page):
    """Every row of one split from Hugging Face's rows API, retried; raises when it cannot be read."""
    for offset in range(0, total, page):
        for attempt in range(6):
            try:
                with urllib.request.urlopen(ROWS_URL.format(dataset, split, offset, page), timeout=120) as r:
                    got = json.load(r)["rows"]
                break
            except (OSError, ValueError, KeyError):
                if attempt == 5:
                    raise
                time.sleep(10 * (attempt + 1))
        yield from (x["row"] for x in got)


def evo_rows(part):
    """The problems of one EvoEval set, streamed, without the few that are too long; raises when it cannot be read."""
    for attempt in range(4):
        try:
            with urllib.request.urlopen(EVO_URL.format(part), timeout=120) as r:
                return [json.loads(line) for line in r if len(line) < EVO_ROW]
        except OSError:
            if attempt == 3:
                raise
            time.sleep(15 * (attempt + 1))


def evo_task(part, row):
    """One EvoEval problem as a task: its signature and docstring asked for, its own check run on the answer."""
    return {"id": f"{part}/{row['task_id']}", "ask": ASK_FUNCTION.format(row["prompt"].strip()),
            "test": f"{row['test']}\n\ncheck({row['entry_point']})\n", "good": [row["prompt"] + row["canonical_solution"]]}


def contest_task(row):
    """One contest problem as a task, or None: too hard, unrated, a picture in the text, or no two Python 3 answers."""
    good = [s for lang, s in zip(row["solutions"]["language"], row["solutions"]["solution"]) if lang == PYTHON3][:2]
    if not 0 < row["cf_rating"] <= MAX_RATING or "<image>" in row["description"] or len(good) < 2:
        return None
    cases = [c for part in ("public_tests", "private_tests") for c in zip(row[part]["input"], row[part]["output"])]
    return {"id": "contests/" + row["name"], "ask": ASK_CONTEST.format(row["description"].strip()), "cases": cases[:TESTS_MAX], "good": good}


def class_task(row):
    """One ClassEval problem as a task: its skeleton asked for, its unittest classes run on the answer."""
    return {"id": "classes/" + row["task_id"], "ask": ASK_CLASS.format(row["skeleton"].strip()),
            "test": row["test"] + "\n\nif __name__ == '__main__':\n    unittest.main()\n",
            "good": ["\n".join(row["import_statement"]) + "\n" + row["solution_code"]]}


def run(code, stdin=""):
    """(exit code, output) of a Python program behind her GUARD in a fresh folder; (None, "") when it ran out of time."""
    work = tempfile.mkdtemp(prefix="progbench-")
    try:
        with open(os.path.join(work, "answer.py"), "w") as f:
            f.write(coder40.guarded(code))
        env = {k: v for k, v in os.environ.items() if "proxy" not in k.lower()}
        env["HOME"], env["PYTHONDONTWRITEBYTECODE"] = work, "1"
        p = subprocess.run([sys.executable, "answer.py"], cwd=work, env=env, capture_output=True, text=True, input=stdin,
                           errors="replace", timeout=coder40.TEST_TIMEOUT, preexec_fn=coder40.tools_code._cap_memory)
        return p.returncode, p.stdout
    except (OSError, subprocess.TimeoutExpired, ValueError):
        return None, ""
    finally:
        shutil.rmtree(work, ignore_errors=True)


def passes(task, code):
    """Whether a program prints every expected answer (compared word by word), or a class or function passes its own test."""
    if "test" in task:
        return run(code + "\n\n" + task["test"])[0] == 0
    for given, wanted in task["cases"]:
        status, out = run(code, given)
        if status != 0 or out.split() != wanted.split():
            return False
    return bool(task["cases"])


def fair(task):
    """Whether the problem's own right answers pass here: two for a contest, so one with several right outputs drops out."""
    return all(passes(task, good) for good in task["good"])


def tasks_for(k, n, evo=False):
    """Shard k of n: the problems whose reference answers pass on this machine."""
    if evo:
        return [t for t in [evo_task(part, r) for part in EVO for r in evo_rows(part)][k::n] if fair(t)]
    every = [contest_task(r) for split, total in (("valid", 117), ("test", 165)) for r in rows(CONTESTS, split, total, 20)]
    every = [t for t in every if t] + [class_task(r) for r in rows(CLASSES, "test", 100, 50)]
    return [t for t in every[k::n] if fair(t)]


# a try, never for main: the same model asked to use words before code. First the sentence practice uses (training/practice.py's
# PLAN), in the usual 2,048 tokens; with -f think=2048 a longer one, with that much more room.
WORDS = ("\n\nFirst write a short plan, at most six lines of plain words. Then write the whole thing in one code block, with short comments, and finish it.",
         "\n\nFirst work it out in words, before any code: say what is really being asked, pick a method, follow it by hand on an example, and look for a case that breaks it. "
         "If it breaks, change the method. Do not think inside the code. When you are sure, write the whole thing in one code block, and finish it.")


def run_one(task, post=None):
    """Ask for one program and run its tests. The reply is kept: a dev set's failures are there to read."""
    chat = [{"role": "system", "content": coder40.SYSTEM}, {"role": "user", "content": task["ask"] + WORDS[bool(coder40.code_cli.THINK)]}]
    reply = coder40.code_cli.ask_model(chat, post) or ""
    if reply.startswith("(no local model answered"):
        sys.exit(f"the model server stopped answering at {task['id']}: no score")
    return {"id": task["id"], "passed": passes(task, coder40.code_of(reply, "python")), "reply": reply}


def load(folder):
    """{id: passed} from every shard file under folder."""
    out = {}
    for path in glob.glob(os.path.join(folder, "**", "prog-*.json"), recursive=True):
        with open(path) as f:
            out.update({r["id"]: r["passed"] for r in json.load(f)})
    return out


def score_line(results, model):
    """The PROGBENCH line: passes in all and per part. A missing shard shows as a smaller total."""
    part = lambda name: [ok for i, ok in results.items() if i.startswith(name + "/")]  # noqa: E731
    return (f"PROGBENCH model={model} total {sum(results.values())}/{len(results)} "
            + " ".join(f"{name} {sum(part(name))}/{len(part(name))}" for name in ("contests", "classes") + EVO if part(name)))


def check():
    """The runner and the filters on our own small problems."""
    row = {"name": "A. Sum", "description": "Add two numbers.", "cf_rating": 800,
           "solutions": {"language": [3, 2, 3], "solution": ["print(sum(map(int, input().split())))", "print 1", "a, b = map(int, input().split())\nprint(a + b)"]},
           "public_tests": {"input": ["1 2\n"], "output": ["3\n"]}, "private_tests": {"input": ["5 5\n"], "output": ["10\n"]}}
    task = contest_task(row)
    assert task["ask"].startswith("Add two numbers.") and len(task["cases"]) == 2 and fair(task), task
    assert not passes(task, "print(3)") and not passes(task, "import sys; sys.exit(1)") and not passes(task, "")
    assert contest_task(dict(row, cf_rating=2000)) is None and contest_task(dict(row, cf_rating=0)) is None
    assert contest_task(dict(row, description="See <image>.")) is None
    made = class_task({"task_id": "ClassEval_x", "skeleton": "class Box:\n    pass", "import_statement": ["import unittest"],
                       "solution_code": "class Box:\n    def size(self):\n        return 3",
                       "test": "import unittest\n\n\nclass BoxTest(unittest.TestCase):\n    def test_size(self):\n        self.assertEqual(Box().size(), 3)"})
    assert fair(made) and not passes(made, "class Box:\n    pass")
    assert score_line({"contests/a": True, "classes/b": False}, "m") == "PROGBENCH model=m total 1/2 contests 1/1 classes 0/1"
    row = {"task_id": "EvoEval/0", "prompt": 'def double(x):\n    """Twice x."""\n', "canonical_solution": "    return 2 * x\n",
           "entry_point": "double", "test": "def check(candidate):\n    assert candidate(4) == 8\n"}
    made = evo_task("subtle", row)
    assert fair(made) and not passes(made, "def double(x):\n    return x") and made["id"] == "subtle/EvoEval/0"
    assert score_line({"subtle/a": True}, "m") == "PROGBENCH model=m total 1/1 subtle 1/1"
    print("program_bench ok")


def main():
    """Score a shard, add shards up, compare two runs, or check."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--url", default=coder40.code_cli.LLM_URL)
    ap.add_argument("--model", default=coder40.code_cli.MODEL)
    ap.add_argument("--shard", default="0/1")
    ap.add_argument("--out", default="bench-out")
    ap.add_argument("--score", default="")
    ap.add_argument("--evo", action="store_true")
    ap.add_argument("--compare", nargs=2)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check()
    if a.score:
        return print(score_line(load(a.score), a.model))
    if a.compare:
        return print(js_bench.compare_line(load(a.compare[0]), load(a.compare[1])).replace("JSCOMPARE", "PROGCOMPARE"))
    if not os.environ.get("CI"):
        sys.exit("program_bench runs other people's and model-written code: only in CI (CI set). Not here.")
    coder40.code_cli.LLM_URL, coder40.code_cli.MODEL = a.url, a.model
    k, n = map(int, a.shard.split("/"))
    results = []
    for t in tasks_for(k, n, a.evo):
        results.append(run_one(t))
        print("PASS" if results[-1]["passed"] else "FAIL", t["id"], flush=True)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, f"prog-{k}.json"), "w") as f:
        json.dump(results, f, indent=1)
    print(f"shard {a.shard}: {sum(r['passed'] for r in results)}/{len(results)}")


if __name__ == "__main__":
    main()
