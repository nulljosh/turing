"""The app bench's tasks (eval/app_bench.py): can `samantha code` fix a bug or build a basic app from one request?

A dev set, written 2026-12-09 to steer her coding harness: it is read, tuned against and never sealed. The sealed sets
are eval/sealed/coder40 (11.0 bar 2) and the 20 app prompts 13.0 will have. Each task is a dict:
    name     short id
    kind     "fix" (a small project with a bug and a failing test) or "app" (build something from an empty folder)
    request  what the user types, once, in plain words
    files    {path: text} she starts with (she sees them; may be empty)
    check    a Python script she never sees, run with the finished folder as its working folder: exit 0 is a pass.
    tier     "hard" for the second tier (missing: the basic six)
             A fix task's check runs the ORIGINAL tests (held here), so editing the tests never passes.
"""

FIX_MEDIAN = {
    "name": "fix_median",
    "kind": "fix",
    "request": "python3 -m unittest fails in this folder. Find the bug in stats.py and fix it.",
    "files": {
        "stats.py": '''"""Small statistics helpers."""


def median(xs):
    """The middle value of xs (the mean of the two middle values when there are an even number)."""
    s = sorted(xs)
    n = len(s)
    if n % 2:
        return s[n // 2]
    return (s[n // 2] + s[n // 2 + 1]) / 2
''',
        "test_stats.py": '''import unittest

from stats import median


class TestMedian(unittest.TestCase):
    def test_odd(self):
        self.assertEqual(median([3, 1, 2]), 2)

    def test_even(self):
        self.assertEqual(median([4, 1, 3, 2]), 2.5)


if __name__ == "__main__":
    unittest.main()
''',
    },
    "check": '''from stats import median
assert median([3, 1, 2]) == 2
assert median([4, 1, 3, 2]) == 2.5
assert median([1, 2]) == 1.5
assert median([7]) == 7
assert median([6, 5, 4, 3, 2, 1]) == 3.5
''',
}

FIX_SLUG = {
    "name": "fix_slugify",
    "kind": "fix",
    "request": "node test.js fails. Fix slugify.js so the tests pass.",
    "files": {
        "slugify.js": '''// Turn a title into a URL slug: lower case letters and digits, words joined by single hyphens.
function slugify(title) {
  return title.toLowerCase().trim().replace(' ', '-');
}

module.exports = { slugify };
''',
        "test.js": '''const assert = require('assert');
const { slugify } = require('./slugify');

assert.strictEqual(slugify('Hello World'), 'hello-world');
assert.strictEqual(slugify('  Many   spaces here '), 'many-spaces-here');
assert.strictEqual(slugify('Rock & Roll!'), 'rock-roll');
console.log('all tests pass');
''',
    },
    "check": '''import subprocess, sys
js = """
const assert = require('assert');
const { slugify } = require('./slugify');
assert.strictEqual(slugify('Hello World'), 'hello-world');
assert.strictEqual(slugify('  Many   spaces here '), 'many-spaces-here');
assert.strictEqual(slugify('Rock & Roll!'), 'rock-roll');
assert.strictEqual(slugify('C++ is fun'), 'c-is-fun');
assert.strictEqual(slugify('--Hi--'), 'hi');
assert.strictEqual(slugify('Top 10 Tips'), 'top-10-tips');
"""
sys.exit(subprocess.run(["node", "-e", js]).returncode)
''',
}

FIX_CART = {
    "name": "fix_cart",
    "kind": "fix",
    "request": "The cart total is wrong when there is a discount: test_cart.py fails. Please fix it.",
    "files": {
        "prices.py": '''"""What each item costs, in dollars."""

PRICES = {"apple": 0.5, "bread": 2.25, "milk": 1.99, "eggs": 3.75}


def price(item):
    """The price of one item."""
    return PRICES[item]
''',
        "cart.py": '''"""A shopping cart's total."""
from prices import price


def total(items, discount_percent=0):
    """The sum of the items' prices less a percent discount, rounded to cents."""
    subtotal = sum(price(i) for i in items)
    return round(subtotal * discount_percent / 100, 2)
''',
        "test_cart.py": '''import unittest

from cart import total


class TestCart(unittest.TestCase):
    def test_no_discount(self):
        self.assertEqual(total(["apple", "apple"]), 1.0)

    def test_discount(self):
        self.assertEqual(total(["bread", "milk"], 10), 3.82)


if __name__ == "__main__":
    unittest.main()
''',
    },
    "check": '''from cart import total
assert total(["apple", "apple"]) == 1.0
assert total(["bread", "milk"], 10) == 3.82
assert total(["bread"], 20) == 1.8
assert total([]) == 0
assert total(["eggs", "apple"], 0) == 4.25
''',
}

APP_TODO = {
    "name": "app_todo",
    "kind": "app",
    "request": ("Write a command-line todo app in todo.py. `python3 todo.py add buy milk` adds an item, "
                "`python3 todo.py list` prints every item numbered from 1 like `1. buy milk`, and "
                "`python3 todo.py done 1` removes item 1. Keep the items in todo.json in the current folder."),
    "files": {},
    "check": '''import os, subprocess, sys
if os.path.exists("todo.json"):
    os.remove("todo.json")
def run(*args):
    p = subprocess.run([sys.executable, "todo.py", *args], capture_output=True, text=True, timeout=20)
    assert p.returncode == 0, (args, p.stderr[-500:])
    return p.stdout
run("add", "buy", "milk")
run("add", "walk the dog")
out = run("list")
assert "1. buy milk" in out and "2. walk the dog" in out, out
run("done", "1")
out = run("list")
assert "1. walk the dog" in out and "buy milk" not in out, out
assert os.path.exists("todo.json")
''',
}

APP_WORDFREQ = {
    "name": "app_wordfreq",
    "kind": "app",
    "request": ("Write wordfreq.py: it reads text from standard input and prints the 3 most common words, one per line "
                "as `word count`, most common first. Ignore case and punctuation."),
    "files": {},
    "check": '''import subprocess, sys
text = "Apple, banana! apple cherry. Banana APPLE date cherry? cherry cherry"
p = subprocess.run([sys.executable, "wordfreq.py"], input=text, capture_output=True, text=True, timeout=20)
assert p.returncode == 0, p.stderr[-500:]
lines = [l.split() for l in p.stdout.strip().splitlines() if l.strip()]
assert lines[:3] == [["cherry", "4"], ["apple", "3"], ["banana", "2"]], p.stdout
''',
}

APP_TEMP = {
    "name": "app_temp",
    "kind": "app",
    "request": ("Make temp.py, a temperature converter: `python3 temp.py 100 C` prints the temperature in Fahrenheit "
                "followed by F (like `212.0 F`), and `python3 temp.py 32 F` prints it in Celsius followed by C."),
    "files": {},
    "check": '''import re, subprocess, sys
def conv(*args):
    p = subprocess.run([sys.executable, "temp.py", *args], capture_output=True, text=True, timeout=20)
    assert p.returncode == 0, (args, p.stderr[-500:])
    m = re.search(r"(-?\\d+(?:\\.\\d+)?)\\s*\\u00b0?\\s*([CF])\\b", p.stdout)
    assert m, (args, p.stdout)
    return float(m.group(1)), m.group(2)
v, u = conv("100", "C"); assert u == "F" and abs(v - 212) < 0.01, (v, u)
v, u = conv("32", "F"); assert u == "C" and abs(v) < 0.01, (v, u)
v, u = conv("-40", "C"); assert u == "F" and abs(v + 40) < 0.01, (v, u)
v, u = conv("98.6", "F"); assert u == "C" and abs(v - 37) < 0.01, (v, u)
''',
}

# The hard tier (written 2026-12-09, before any model saw it): a traceback to read, a feature added to working code, a
# terminal game driven by stdin, a Node app, and a class with two bugs. Scored apart from the basic six.
HARD_CONFIG = {
    "name": "hard_config",
    "kind": "fix",
    "tier": "hard",
    "request": "python3 -m unittest crashes with a ValueError. Fix config.py so the tests pass.",
    "files": {
        "config.py": '''"""Read simple `key = value` settings."""


def parse(text):
    """A dict of every `key = value` line in text. Blank lines and lines starting with # are skipped."""
    settings = {}
    for line in text.splitlines():
        key, value = line.split("=")
        settings[key.strip()] = value.strip()
    return settings
''',
        "test_config.py": '''import unittest

from config import parse


class TestParse(unittest.TestCase):
    def test_plain(self):
        self.assertEqual(parse("name = demo\\nport = 8080"), {"name": "demo", "port": "8080"})

    def test_comments_blank_and_equals(self):
        text = "# settings\\n\\nurl = http://x.test/?a=b\\n  debug=true  \\n"
        self.assertEqual(parse(text), {"url": "http://x.test/?a=b", "debug": "true"})


if __name__ == "__main__":
    unittest.main()
''',
    },
    "check": '''from config import parse
assert parse("name = demo\\nport = 8080") == {"name": "demo", "port": "8080"}
assert parse("# settings\\n\\nurl = http://x.test/?a=b\\n  debug=true  \\n") == {"url": "http://x.test/?a=b", "debug": "true"}
assert parse("") == {}
assert parse("   # indented comment\\nk==v") == {"k": "=v"}
''',
}

HARD_FLAGS = {
    "name": "hard_flags",
    "kind": "fix",
    "tier": "hard",
    "request": ("Add two flags to sortlines.py: --reverse prints the lines in reverse sorted order, and --unique drops "
                "repeated lines. They can be used together. Without flags it must work exactly as it does now."),
    "files": {
        "sortlines.py": '''"""Print the lines of standard input in sorted order."""
import sys


def main():
    """Read every line, sort them, print them."""
    lines = sys.stdin.read().splitlines()
    for line in sorted(lines):
        print(line)


if __name__ == "__main__":
    main()
''',
    },
    "check": '''import subprocess, sys
def run(*flags):
    p = subprocess.run([sys.executable, "sortlines.py", *flags], input="pear\\napple\\npear\\nfig\\n", capture_output=True, text=True, timeout=20)
    assert p.returncode == 0, (flags, p.stderr[-500:])
    return p.stdout.split()
assert run() == ["apple", "fig", "pear", "pear"], run()
assert run("--reverse") == ["pear", "pear", "fig", "apple"], run("--reverse")
assert run("--unique") == ["apple", "fig", "pear"], run("--unique")
assert run("--reverse", "--unique") == ["pear", "fig", "apple"]
assert run("--unique", "--reverse") == ["pear", "fig", "apple"]
''',
}

HARD_GUESS = {
    "name": "hard_guess",
    "kind": "app",
    "tier": "hard",
    "request": ("Write guess.py, a number guessing game for the terminal. It picks a secret number from 1 to 100, or "
                "uses the SECRET environment variable when it is set (for testing). It reads one guess per line from "
                "standard input and answers each with `Too low` or `Too high`, until the guess is right: then it prints "
                "`Correct in N guesses` and exits. A line that is not a number prints `Enter a number` and does not count."),
    "files": {},
    "check": '''import os, subprocess, sys
def play(secret, lines):
    env = dict(os.environ, SECRET=str(secret))
    p = subprocess.run([sys.executable, "guess.py"], input="\\n".join(lines) + "\\n", capture_output=True, text=True, timeout=20, env=env)
    assert p.returncode == 0, p.stderr[-500:]
    return p.stdout
out = play(42, ["50", "25", "42"])
assert out.count("Too high") == 1 and out.count("Too low") == 1 and "Correct in 3 guesses" in out, out
out = play(7, ["x", "7"])
assert "Enter a number" in out and "Correct in 1 guesses" in out, out
out = play(100, ["1", "100", "5"])
assert "Correct in 2 guesses" in out and out.count("Too low") == 1, out
''',
}

HARD_COUNT = {
    "name": "hard_wc",
    "kind": "app",
    "tier": "hard",
    "request": ("Write counter.js, a Node.js command-line app: `node counter.js notes.txt` prints the number of lines, "
                "words and characters in the file, separated by spaces, like `3 12 64`. A missing file prints "
                "`No such file: notes.txt` and exits with code 1."),
    "files": {},
    "check": '''import os, subprocess
open("t.txt", "w").write("one two three\\nfour five\\n\\nsix\\n")
p = subprocess.run(["node", "counter.js", "t.txt"], capture_output=True, text=True, timeout=20)
assert p.returncode == 0, p.stderr[-500:]
assert p.stdout.split() == ["4", "6", "29"], p.stdout
p = subprocess.run(["node", "counter.js", "nope.txt"], capture_output=True, text=True, timeout=20)
assert p.returncode == 1 and "No such file: nope.txt" in (p.stdout + p.stderr), (p.returncode, p.stdout, p.stderr)
''',
}

HARD_BANK = {
    "name": "hard_bank",
    "kind": "fix",
    "tier": "hard",
    "request": "test_bank.py fails. Fix bank.py so every test passes.",
    "files": {
        "bank.py": '''"""A tiny bank account."""


class Account:
    """A balance in whole cents."""

    def __init__(self, cents=0):
        """Open with a starting balance."""
        self.cents = cents

    def deposit(self, cents):
        """Add money."""
        self.cents += cents

    def withdraw(self, cents):
        """Take money out."""
        self.cents -= cents
        return self.cents
''',
        "test_bank.py": '''import unittest

from bank import Account


class TestAccount(unittest.TestCase):
    def test_deposit_and_withdraw(self):
        a = Account(500)
        a.deposit(250)
        self.assertEqual(a.withdraw(300), 450)

    def test_no_overdraft(self):
        a = Account(100)
        with self.assertRaises(ValueError):
            a.withdraw(101)
        self.assertEqual(a.cents, 100)

    def test_no_negative_amounts(self):
        a = Account(100)
        with self.assertRaises(ValueError):
            a.deposit(-5)
        with self.assertRaises(ValueError):
            a.withdraw(-5)
        self.assertEqual(a.cents, 100)


if __name__ == "__main__":
    unittest.main()
''',
    },
    "check": '''from bank import Account
a = Account(500); a.deposit(250); assert a.withdraw(300) == 450 and a.cents == 450
for bad in (lambda: Account(100).withdraw(101), lambda: Account(1).deposit(-5), lambda: Account(1).withdraw(-5), lambda: Account(0).withdraw(1)):
    try:
        bad()
    except ValueError:
        pass
    else:
        raise AssertionError("no ValueError")
b = Account(100); b.withdraw(100); assert b.cents == 0
''',
}

BASIC = [FIX_MEDIAN, FIX_SLUG, FIX_CART, APP_TODO, APP_WORDFREQ, APP_TEMP]
HARD = [HARD_CONFIG, HARD_FLAGS, HARD_GUESS, HARD_COUNT, HARD_BANK]
TASKS = BASIC + HARD
