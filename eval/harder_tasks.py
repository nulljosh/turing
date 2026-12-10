"""The app bench's third tier, "harder" (written 2026-12-09, before any model saw it): work across files, a real CSV,
a flag added to a Node program, two bugs in one function, and a rename through a whole project.

Same form as eval/app_tasks.py (name, kind, tier, request, files, check). Not in the default bench until the shipped
coder passes the basic six (the loop's S+); run it with code.yml set=harder or app_bench.py --only <name>.
"""

HARDER_INVENTORY = {
    "name": "harder_inventory",
    "kind": "fix",
    "tier": "harder",
    "request": "python3 -m unittest fails. The bug may be in either file: fix the code, not the tests.",
    "files": {
        "inventory.py": '''"""Stock counts for a small shop."""


class Stock:
    """How many of each item are on the shelf."""

    def __init__(self):
        """Start empty."""
        self.counts = {}

    def add(self, item, n):
        """Put n more of item on the shelf."""
        self.counts[item] = self.counts.get(item, 0) + n

    def remove(self, item, n):
        """Take n of item off the shelf; ValueError when there are not that many."""
        self.counts[item] = self.counts.get(item, 0) - n
''',
        "report.py": '''"""Reports on a Stock."""


def low_stock(stock, threshold):
    """The items with threshold or fewer left, sorted by name."""
    return sorted(item for item, n in stock.counts.items() if n < threshold)
''',
        "test_report.py": '''import unittest

from inventory import Stock
from report import low_stock


class TestReport(unittest.TestCase):
    def test_low_stock_includes_the_threshold(self):
        s = Stock()
        s.add("pens", 3)
        s.add("tape", 10)
        s.add("glue", 1)
        self.assertEqual(low_stock(s, 3), ["glue", "pens"])

    def test_cannot_remove_more_than_there_is(self):
        s = Stock()
        s.add("pens", 2)
        with self.assertRaises(ValueError):
            s.remove("pens", 3)
        self.assertEqual(s.counts["pens"], 2)


if __name__ == "__main__":
    unittest.main()
''',
    },
    "check": '''from inventory import Stock
from report import low_stock
s = Stock(); s.add("pens", 3); s.add("tape", 10); s.add("glue", 1); s.add("ink", 4)
assert low_stock(s, 3) == ["glue", "pens"], low_stock(s, 3)
assert low_stock(s, 0) == []
s.remove("tape", 10); assert s.counts["tape"] == 0 and low_stock(s, 0) == ["tape"]
for item, n in (("pens", 4), ("nothing", 1)):
    try:
        s.remove(item, n)
    except ValueError:
        pass
    else:
        raise AssertionError(("no ValueError", item))
assert s.counts["pens"] == 3 and s.counts.get("nothing", 0) == 0
''',
}

HARDER_CSV = {
    "name": "harder_csv",
    "kind": "app",
    "tier": "harder",
    "request": ("Write csvsum.py: `python3 csvsum.py sales.csv amount` reads the CSV file (its first row names the "
                "columns) and prints the total, the mean and the largest value of the column `amount`, with two "
                "decimals, like `total 12.50 mean 4.17 max 6.00`. A column that is not in the file prints "
                "`No column: amount` and exits with code 1."),
    "files": {},
    "check": '''import subprocess, sys
open("s.csv", "w").write('item,amount,qty\\n"pen, blue",1.25,4\\nbook,12,1\\nmug,6.5,2\\n')
p = subprocess.run([sys.executable, "csvsum.py", "s.csv", "amount"], capture_output=True, text=True, timeout=20)
assert p.returncode == 0, p.stderr[-500:]
assert p.stdout.split() == ["total", "19.75", "mean", "6.58", "max", "12.00"], p.stdout
p = subprocess.run([sys.executable, "csvsum.py", "s.csv", "qty"], capture_output=True, text=True, timeout=20)
assert p.stdout.split() == ["total", "7.00", "mean", "2.33", "max", "4.00"], p.stdout
p = subprocess.run([sys.executable, "csvsum.py", "s.csv", "price"], capture_output=True, text=True, timeout=20)
assert p.returncode == 1 and "No column: price" in p.stdout + p.stderr, (p.returncode, p.stdout, p.stderr)
''',
}

HARDER_JSON = {
    "name": "harder_json",
    "kind": "fix",
    "tier": "harder",
    "request": ("Add a --json flag to range.js: `node range.js --json 3 9 4` prints `{\"min\":3,\"max\":9,\"count\":3}` "
                "instead of the text. The flag can come before or after the numbers. Without it the program must "
                "print exactly what it does now."),
    "files": {
        "range.js": '''// Print the smallest and largest of the numbers given as arguments.
const nums = process.argv.slice(2).map(Number);
if (nums.length === 0 || nums.some(Number.isNaN)) {
  console.log('Usage: node range.js NUMBER...');
  process.exit(1);
}
console.log(`min ${Math.min(...nums)} max ${Math.max(...nums)}`);
''',
    },
    "check": '''import json, subprocess
def run(*args):
    p = subprocess.run(["node", "range.js", *args], capture_output=True, text=True, timeout=20)
    return p.returncode, p.stdout.strip()
assert run("3", "9", "4") == (0, "min 3 max 9"), run("3", "9", "4")
assert run("-2.5", "7") == (0, "min -2.5 max 7"), run("-2.5", "7")
assert run()[0] == 1 and run("x")[0] == 1
for args in (("--json", "3", "9", "4"), ("3", "9", "4", "--json"), ("3", "--json", "9", "4")):
    code, out = run(*args)
    assert code == 0 and json.loads(out) == {"min": 3, "max": 9, "count": 3}, (args, out)
''',
}

HARDER_DUE = {
    "name": "harder_due",
    "kind": "fix",
    "tier": "harder",
    "request": "test_due.py fails. Fix due.py.",
    "files": {
        "due.py": '''"""How long until something is due."""
from datetime import datetime


def days_left(due, today):
    """Whole days from today to due, both "YYYY-MM-DD"; negative once it is overdue."""
    start = datetime.strptime(today, "%Y-%d-%m")
    end = datetime.strptime(due, "%Y-%d-%m")
    return (end - start).seconds // 86400
''',
        "test_due.py": '''import unittest

from due import days_left


class TestDue(unittest.TestCase):
    def test_same_month(self):
        self.assertEqual(days_left("2026-03-20", "2026-03-05"), 15)

    def test_across_a_month(self):
        self.assertEqual(days_left("2026-02-02", "2026-01-30"), 3)

    def test_overdue(self):
        self.assertEqual(days_left("2026-01-01", "2026-01-04"), -3)


if __name__ == "__main__":
    unittest.main()
''',
    },
    "check": '''from due import days_left
assert days_left("2026-03-20", "2026-03-05") == 15
assert days_left("2026-02-02", "2026-01-30") == 3
assert days_left("2026-01-01", "2026-01-04") == -3
assert days_left("2027-01-01", "2026-01-01") == 365
assert days_left("2026-12-31", "2026-12-31") == 0
''',
}

HARDER_RENAME = {
    "name": "harder_rename",
    "kind": "fix",
    "tier": "harder",
    "request": ("Rename the function calc in mathutil.py to average, everywhere it is used, tests too. Every test "
                "must still pass and `python3 app.py` must print the same as now."),
    "files": {
        "mathutil.py": '''"""Number helpers."""


def calc(values):
    """The mean of values; 0 for none."""
    return sum(values) / len(values) if values else 0


def spread(values):
    """Largest minus smallest; 0 for none."""
    return max(values) - min(values) if values else 0
''',
        "app.py": '''"""Print a summary of the week's temperatures."""
from mathutil import calc, spread

WEEK = [12, 15, 11, 18, 16, 14, 13]

if __name__ == "__main__":
    print(f"mean {calc(WEEK):.1f} spread {spread(WEEK)}")
''',
        "test_mathutil.py": '''import unittest

from mathutil import calc, spread


class TestMath(unittest.TestCase):
    def test_calc(self):
        self.assertEqual(calc([2, 4, 9]), 5)
        self.assertEqual(calc([]), 0)

    def test_spread(self):
        self.assertEqual(spread([3, 9, 4]), 6)


if __name__ == "__main__":
    unittest.main()
''',
    },
    "check": '''import os, re, subprocess, sys
from mathutil import average, spread
import mathutil
assert not hasattr(mathutil, "calc"), "calc is still there"
assert average([2, 4, 9]) == 5 and average([]) == 0 and spread([3, 9, 4]) == 6
for name in ("app.py", "test_mathutil.py", "mathutil.py"):
    assert not re.search(r"\\\\bcalc\\\\b", open(name).read()), name
assert "average" in open("test_mathutil.py").read()
p = subprocess.run([sys.executable, "app.py"], capture_output=True, text=True, timeout=20)
assert p.stdout.strip() == "mean 14.1 spread 7", p.stdout
p = subprocess.run([sys.executable, "-m", "unittest"], capture_output=True, text=True, timeout=60)
assert p.returncode == 0 and "Ran 2 tests" in p.stderr, p.stderr[-500:]
''',
}

HARDER = [HARDER_INVENTORY, HARDER_CSV, HARDER_JSON, HARDER_DUE, HARDER_RENAME]
