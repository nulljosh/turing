"""eval/app_bench.py with a fake model, never a real one: a right fix passes, a no-op and edited tests fail, every app
task's check fails on an empty folder and passes on a reference answer, and it refuses to run outside CI."""
import contextlib
import io
import json
import os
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
assert right["passed"] and right["writes"] == 1 and right["runs"] == 2, right["why"]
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
FILE = {"app_todo": "todo.py", "app_wordfreq": "wordfreq.py", "app_temp": "temp.py"}
for name, code in REFERENCE.items():
    assert not b.run_task(T[name], post=scripted("Done."))["passed"], name
    r = b.run_task(T[name], post=scripted(f"--- {FILE[name]}\n{code}\n---"))
    assert r["passed"], (name, r["why"])
assert {t["name"] for t in app_tasks.TASKS if t["kind"] == "app"} == set(REFERENCE)

line = b.score_line([right, nothing, {"kind": "app", "passed": True}], "fake")
assert line == "APPBENCH model=fake fix 1/2 app 1/1 total 2/3", line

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
print("app_bench ok")
