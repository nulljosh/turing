"""The harder tier (eval/harder_tasks.py): every check fails on the starting folder and passes on a reference answer,
written by a scripted model through the real bench."""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import app_bench as b  # noqa: E402
import harder_tasks as h  # noqa: E402

T = {t["name"]: t for t in h.HARDER}
assert len(T) == 5 and all(t["tier"] == "harder" for t in h.HARDER)
HAS_NODE = bool(shutil.which("node"))
inv = h.HARDER_INVENTORY["files"]
due = h.HARDER_DUE["files"]["due.py"]
REFERENCE = {
    "harder_inventory": {
        "inventory.py": inv["inventory.py"].replace(
            "        self.counts[item] = self.counts.get(item, 0) - n",
            "        if n > self.counts.get(item, 0):\n            raise ValueError(item)\n        self.counts[item] -= n"),
        "report.py": inv["report.py"].replace("n < threshold", "n <= threshold")},
    "harder_csv": {"csvsum.py": '''import csv
import sys
with open(sys.argv[1], newline="") as f:
    rows = list(csv.DictReader(f))
col = sys.argv[2]
if not rows or col not in rows[0]:
    print(f"No column: {col}")
    sys.exit(1)
v = [float(r[col]) for r in rows]
print(f"total {sum(v):.2f} mean {sum(v) / len(v):.2f} max {max(v):.2f}")'''},
    "harder_json": {"range.js": '''const args = process.argv.slice(2);
const json = args.includes('--json');
const nums = args.filter(a => a !== '--json').map(Number);
if (nums.length === 0 || nums.some(Number.isNaN)) {
  console.log('Usage: node range.js NUMBER...');
  process.exit(1);
}
if (json) console.log(JSON.stringify({min: Math.min(...nums), max: Math.max(...nums), count: nums.length}));
else console.log(`min ${Math.min(...nums)} max ${Math.max(...nums)}`);'''},
    "harder_due": {"due.py": due.replace("%Y-%d-%m", "%Y-%m-%d").replace(".seconds // 86400", ".days")},
    "harder_rename": {k: v.replace("calc", "average") for k, v in h.HARDER_RENAME["files"].items()},
}
assert set(REFERENCE) == set(T)
for name, files in REFERENCE.items():
    if name == "harder_json" and not HAS_NODE:
        continue
    assert not b.run_task(T[name], post=lambda body: "Done.")["passed"], name
    reply = "\n".join(f"--- {path}\n{text.rstrip()}\n---" for path, text in files.items())
    r = b.run_task(T[name], post=lambda body, it=iter([reply]): next(it, "Done."))
    assert r["passed"], (name, r["why"])
print("harder_tasks ok")
