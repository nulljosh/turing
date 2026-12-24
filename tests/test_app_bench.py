"""eval/app_bench.py with a fake model, never a real one: a right fix passes, a no-op and edited tests fail, every app
task's check fails on an empty folder and passes on a reference answer, and it refuses to run outside CI."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import app_bench as b
import app_tasks

T = {t["name"]: t for t in app_tasks.TASKS}
assert len(T) == len(app_tasks.TASKS) and {t["kind"] for t in app_tasks.TASKS} == {"fix", "app"}


def scripted(*replies):
    """A fake model that answers in order, then says it is done."""
    it = iter(replies)
    return lambda body: next(it, "Done.")


FIXED_MEDIAN = T["fix_median"]["files"]["stats.py"].replace("s[n // 2] + s[n // 2 + 1]", "s[n // 2 - 1] + s[n // 2]")
right = b.run_task(T["fix_median"], post=scripted("READ stats.py\nRUN python3 -m unittest",
                                                  f"--- stats.py\n{FIXED_MEDIAN.rstrip()}\n---\nRUN python3 -m unittest",
                                                  "Fixed the even-length median."))
assert right["passed"] and right["writes"] == 1 and right["runs"] == 3, right["why"]  # the tests run first for her, then her 2
assert "exit 0" in right["messages"][-2]["content"], right["messages"][-2]

nothing = b.run_task(T["fix_median"], post=scripted("I could not find a bug."))
assert not nothing["passed"] and nothing["writes"] == 0

# editing the tests to pass is not a fix: the check holds the original asserts
cheat = b.run_task(T["fix_median"], post=scripted("--- test_stats.py\nimport unittest\n---"))
assert not cheat["passed"]

# a crashed harness is a failed task with its reason, never a crashed bench
def boom(body):
    """A model call that blows up inside the harness."""
    raise KeyError("choices")
crash = b.run_task(T["fix_cart"], post=boom)
assert not crash["passed"]

REFERENCE = {  # a known-good answer per app task, so each check is proven to accept a real solution
    "app_todo": '''import json, os, sys
F = "todo.json"
items = json.load(open(F)) if os.path.exists(F) else []
cmd, rest = sys.argv[1], sys.argv[2:]
if cmd == "add":
    items.append(" ".join(rest))
elif cmd == "done":
    items.pop(int(rest[0]) - 1)
elif cmd == "list":
    for i, t in enumerate(items, 1):
        print(f"{i}. {t}")
json.dump(items, open(F, "w"))''',
    "app_wordfreq": '''import re, sys
from collections import Counter
for w, n in Counter(re.findall(r"[a-z']+", sys.stdin.read().lower())).most_common(3):
    print(w, n)''',
    "app_temp": '''import sys
v, u = float(sys.argv[1]), sys.argv[2].upper()
print(f"{v * 9 / 5 + 32:.1f} F" if u == "C" else f"{(v - 32) * 5 / 9:.1f} C")''',
}
REFERENCE["hard_guess"] = '''import os, random, sys
secret, n = int(os.environ.get("SECRET") or random.randint(1, 100)), 0
for line in sys.stdin:
    try:
        g = int(line)
    except ValueError:
        print("Enter a number")
        continue
    n += 1
    if g < secret:
        print("Too low")
    elif g > secret:
        print("Too high")
    else:
        print(f"Correct in {n} guesses")
        break'''
REFERENCE["hard_wc"] = '''const fs = require("fs");
const f = process.argv[2];
if (!fs.existsSync(f)) { console.log("No such file: " + f); process.exit(1); }
const t = fs.readFileSync(f, "utf8");
console.log((t.match(/\\n/g) || []).length, t.split(/\\s+/).filter(Boolean).length, t.length);'''
FILE = {"app_todo": "todo.py", "app_wordfreq": "wordfreq.py", "app_temp": "temp.py", "hard_guess": "guess.py", "hard_wc": "counter.js"}
HAS_NODE = shutil.which("node") is not None
FIXES = {  # a known-good fix per hard fix task: the check fails on the files as given and passes on the fix
    "hard_config": ("config.py", T["hard_config"]["files"]["config.py"].replace(
        '''        key, value = line.split("=")''',
        '''        if not line.strip() or line.strip().startswith("#"):
            continue
        key, value = line.split("=", 1)''')),
    "hard_flags": ("sortlines.py", '''import sys
lines = sorted(sys.stdin.read().splitlines(), reverse="--reverse" in sys.argv)
if "--unique" in sys.argv:
    lines = list(dict.fromkeys(lines))
print("\\n".join(lines))'''),
    "hard_bank": ("bank.py", '''class Account:
    def __init__(self, cents=0):
        self.cents = cents
    def deposit(self, cents):
        if cents < 0:
            raise ValueError("negative")
        self.cents += cents
    def withdraw(self, cents):
        if cents < 0 or cents > self.cents:
            raise ValueError("no")
        self.cents -= cents
        return self.cents'''),
}
for name, (path, code) in FIXES.items():
    assert not b.run_task(T[name], post=scripted("Done."))["passed"], name
    r = b.run_task(T[name], post=scripted(f"--- {path}\n{code}\n---"))
    assert r["passed"], (name, r["why"])
for name, code in REFERENCE.items():
    if FILE[name].endswith(".js") and not HAS_NODE:
        continue
    assert not b.run_task(T[name], post=scripted("Done."))["passed"], name
    r = b.run_task(T[name], post=scripted(f"--- {FILE[name]}\n{code}\n---"))
    assert r["passed"], (name, r["why"])
assert {t["name"] for t in app_tasks.TASKS if t["kind"] == "app"} == set(REFERENCE)
assert {t["name"] for t in app_tasks.HARD if t["kind"] == "fix"} == set(FIXES)

line = b.score_line([right, nothing, {"kind": "app", "passed": True}], "fake")
assert line == "APPBENCH model=fake fix 1/2 app 1/1 total 2/3", line
line = b.score_line([right, {"kind": "app", "tier": "hard", "passed": False}], "fake")
assert line.endswith("total 1/2 basic 1/1 hard 0/1"), line
line = b.score_line([right, {"kind": "fix", "tier": "mutant", "passed": True}, {"kind": "fix", "tier": "hard", "passed": True}], "fake")
assert line.endswith("basic 1/1 hard 1/1 mutant 1/1"), line

# repeats: a task passes when most of its runs do, and the line counts every run
two_of_three = b.repeated(T["fix_median"], 3, post=scripted("Done."))
assert two_of_three["repeat"] == 3 and two_of_three["wins"] == 0 and not two_of_three["passed"] and len(two_of_three["tries"]) == 3
fake = [{"kind": "fix", "passed": True, "wins": 2, "repeat": 3}, {"kind": "app", "passed": False, "wins": 1, "repeat": 3}]
assert b.score_line(fake, "m") == "APPBENCH model=m fix 1/1 app 0/1 total 1/2 runs 3/6", b.score_line(fake, "m")

# mutants (eval/mutants.py): one seed's tasks, each check failing on the mutant and passing on the seed it came from
import mutants  # noqa: E402
assert mutants.mutations("x = a < b  # a < b\n") == [(1, "<", "<=", "x = a <= b  # a < b\n")]  # comments stay
found = mutants.tasks(["grades"])
assert found and all(t["tier"] == "mutant" and t["name"].startswith("mut_grades_") for t in found)
seed_source = mutants.SEEDS["grades"][0]
for t in found[:2]:
    assert not b.run_task(t, post=scripted("Done."))["passed"], t["name"]
    assert b.run_task(t, post=scripted(f"--- grades.py\n{seed_source.rstrip()}\n---"))["passed"], (t["name"], t["bug"])

box = tempfile.mkdtemp()
for r in (right, nothing):
    json.dump({k: v for k, v in r.items()}, open(os.path.join(box, r["name"] + "-" + str(r["passed"]) + ".json"), "w"))
out = io.StringIO()
with contextlib.redirect_stdout(out):
    assert b.main(["--score", box, "--model", "fake"]) == 0
assert out.getvalue().strip().endswith("APPBENCH model=fake fix 1/2 app 0/0 total 1/2"), out.getvalue()

env = dict(os.environ)
os.environ.pop("CI", None)
try:
    assert b.main(["--url", "http://127.0.0.1:9/none"]) == 2
finally:
    os.environ.clear()
    os.environ.update(env)
b.repeated(T["fix_median"], 2, post=lambda body: "Done.")
assert b.code_cli.SEED == 2000, b.code_cli.SEED  # the second run samples from seed 2000 on
b.code_cli.SEED = None
# one runner a run (code.yml --run k): run k samples from seed 1000 * k, and --score adds a task's runs up as repeated
r2 = b.one_run(T["fix_median"], 2, post=lambda body: "Done.")
assert r2["run"] == 2 and b.code_cli.SEED == 2000
b.code_cli.SEED = None
split = tempfile.mkdtemp()
for k, ok in ((1, True), (2, False), (3, True)):
    json.dump({**r2, "run": k, "passed": ok}, open(os.path.join(split, f"fix_median.run{k}.json"), "w"))
json.dump({**r2, "name": "mut-x", "tier": "mutant", "passed": True}, open(os.path.join(split, "mut-x.json"), "w"))
with contextlib.redirect_stdout(io.StringIO()) as shown:
    assert b.print_score(split, "m") == 0
assert "PASS fix_median (fix) won 2/3" in shown.getvalue() and " runs 3/4 " in shown.getvalue(), shown.getvalue()
shutil.rmtree(split)
left = tempfile.mkdtemp()  # what she leaves behind is judged, never a crash that loses the result
os.symlink("nowhere", os.path.join(left, "link"))
assert b.judge(left, "import os\nassert os.path.islink('link')\n")[0] is True
open(os.path.join(left, "shut.txt"), "w").close()
os.chmod(os.path.join(left, "shut.txt"), 0)
assert os.access(os.path.join(left, "shut.txt"), os.R_OK) or b.judge(left, "pass")[0] is False
shutil.rmtree(left)
print("app_bench ok")
