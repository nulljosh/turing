"""Fix-a-bug tasks made by machine: small, correct modules with tests, each broken by one changed token.

A mutant is one operator, number or keyword swapped (< for <=, + for -, 1 for 0, and for or) in a seed module whose
tests pass. It becomes a task only when the tests catch it: the original passes, the mutant compiles and fails. That
gives many fix tasks in eval/app_bench.py's shape from a few hand-written seeds, for two uses:
    - a harder, wider fix tier than the hand-written six (python3 eval/app_bench.py --only mut_...)
    - harvest: the transcripts of mutants she fixes are training rows in her own `---` format (TRAINING-DATA.md rung 13)
The seeds were written 2026-12-09 for this and appear in no benchmark. A task's check is its seed's own tests, run
against her folder, so editing the tests never passes.

    python3 eval/mutants.py            # how many tasks each seed gives (runs the tests, never a model)
"""
import io
import os
import subprocess
import sys
import tempfile
import tokenize

SWAPS = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "+": "-", "-": "+", "*": "+",
         "//": "/", "%": "//", "and": "or", "or": "and", "True": "False", "False": "True", "0": "1", "1": "0", "2": "1"}
TIMEOUT = 20

SEEDS = {
    "textutil": ('''"""Text helpers."""


def word_count(text):
    """How many words text holds, split on any whitespace."""
    return len(text.split())


def truncate(text, limit):
    """text cut to at most limit characters, ending in "..." when it was cut."""
    if len(text) <= limit:
        return text
    return text[:limit - 3] + "..."


def initials(name):
    """The upper-case first letter of each word of name."""
    return "".join(w[0].upper() for w in name.split() if w)
''', '''import unittest

from textutil import initials, truncate, word_count


class TestText(unittest.TestCase):
    def test_word_count(self):
        self.assertEqual(word_count("a  b\\tc\\n"), 3)
        self.assertEqual(word_count(""), 0)

    def test_truncate(self):
        self.assertEqual(truncate("hello", 5), "hello")
        self.assertEqual(truncate("hello world", 8), "hello...")

    def test_initials(self):
        self.assertEqual(initials("ada  lovelace"), "AL")
'''),
    "numbers": ('''"""Number helpers."""


def clamp(x, low, high):
    """x kept between low and high."""
    if x < low:
        return low
    if x > high:
        return high
    return x


def is_prime(n):
    """Whether n is a prime number."""
    if n < 2:
        return False
    k = 2
    while k * k <= n:
        if n % k == 0:
            return False
        k += 1
    return True


def mean(xs):
    """The average of xs; 0 for no numbers."""
    if not xs:
        return 0
    return sum(xs) / len(xs)
''', '''import unittest

from numbers_ import clamp, is_prime, mean


class TestNumbers(unittest.TestCase):
    def test_clamp(self):
        self.assertEqual([clamp(x, 0, 10) for x in (-5, 0, 7, 10, 12)], [0, 0, 7, 10, 10])

    def test_is_prime(self):
        self.assertEqual([n for n in range(20) if is_prime(n)], [2, 3, 5, 7, 11, 13, 17, 19])
        self.assertTrue(is_prime(49) is False and is_prime(97))

    def test_mean(self):
        self.assertEqual(mean([1, 2, 3, 4]), 2.5)
        self.assertEqual(mean([]), 0)
'''),
    "lists": ('''"""List helpers."""


def chunk(xs, size):
    """xs in consecutive lists of size items; the last may be shorter."""
    return [xs[i:i + size] for i in range(0, len(xs), size)]


def dedupe(xs):
    """xs without repeats, first appearances kept in order."""
    seen, out = set(), []
    for x in xs:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out


def running_total(xs):
    """The sum of xs so far at each position."""
    out, total = [], 0
    for x in xs:
        total += x
        out.append(total)
    return out
''', '''import unittest

from lists import chunk, dedupe, running_total


class TestLists(unittest.TestCase):
    def test_chunk(self):
        self.assertEqual(chunk([1, 2, 3, 4, 5], 2), [[1, 2], [3, 4], [5]])
        self.assertEqual(chunk([], 3), [])

    def test_dedupe(self):
        self.assertEqual(dedupe([3, 1, 3, 2, 1]), [3, 1, 2])

    def test_running_total(self):
        self.assertEqual(running_total([1, 2, 3, -1]), [1, 3, 6, 5])
'''),
    "search": ('''"""Searching a sorted list."""


def find(xs, target):
    """The index of target in the sorted list xs, or -1."""
    low, high = 0, len(xs) - 1
    while low <= high:
        mid = (low + high) // 2
        if xs[mid] == target:
            return mid
        if xs[mid] < target:
            low = mid + 1
        else:
            high = mid - 1
    return -1
''', '''import unittest

from search import find


class TestFind(unittest.TestCase):
    def test_every_item(self):
        xs = [1, 3, 5, 7, 9, 11]
        self.assertEqual([find(xs, x) for x in xs], [0, 1, 2, 3, 4, 5])

    def test_missing(self):
        self.assertEqual([find([1, 3, 5], x) for x in (0, 2, 6)], [-1, -1, -1])
        self.assertEqual(find([], 4), -1)
'''),
    "grades": ('''"""Letter grades."""


def letter(score):
    """A for 90 and up, B for 80 and up, C for 70 and up, D for 60 and up, else F."""
    if score >= 90:
        return "A"
    if score >= 80:
        return "B"
    if score >= 70:
        return "C"
    if score >= 60:
        return "D"
    return "F"


def passed(scores):
    """How many scores are a D or better."""
    return sum(1 for s in scores if letter(s) != "F")
''', '''import unittest

from grades import letter, passed


class TestGrades(unittest.TestCase):
    def test_edges(self):
        self.assertEqual([letter(s) for s in (100, 90, 89, 80, 79, 70, 69, 60, 59, 0)],
                         ["A", "A", "B", "B", "C", "C", "D", "D", "F", "F"])

    def test_passed(self):
        self.assertEqual(passed([95, 59, 60, 12]), 2)
'''),
    "stack": ('''"""A stack."""


class Stack:
    """Last in, first out."""

    def __init__(self):
        self.items = []

    def push(self, x):
        """Put x on top."""
        self.items.append(x)

    def pop(self):
        """Take the top item off and return it; IndexError when empty."""
        if len(self.items) == 0:
            raise IndexError("pop from an empty stack")
        return self.items.pop()

    def peek(self):
        """The top item, left in place; None when empty."""
        return self.items[-1] if self.items else None

    def __len__(self):
        return len(self.items)
''', '''import unittest

from stack import Stack


class TestStack(unittest.TestCase):
    def test_order(self):
        s = Stack()
        for x in (1, 2, 3):
            s.push(x)
        self.assertEqual((s.peek(), len(s)), (3, 3))
        self.assertEqual([s.pop(), s.pop(), s.pop()], [3, 2, 1])

    def test_empty(self):
        s = Stack()
        self.assertIsNone(s.peek())
        with self.assertRaises(IndexError):
            s.pop()
'''),
}
MODULE_FILE = {"numbers": "numbers_.py"}  # "numbers" is a stdlib module: the seed's file takes another name


def module_file(seed):
    """The file name of a seed's module."""
    return MODULE_FILE.get(seed, f"{seed}.py")


def mutations(source):
    """Each one-token change of source as (line, before, after, new source), in order. Only the code is changed:
    strings, comments and docstrings never."""
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    lines = source.splitlines(True)
    out = []
    for t in tokens:
        if t.type in (tokenize.OP, tokenize.NAME, tokenize.NUMBER) and t.string in SWAPS:
            (row, col), (_, end) = t.start, t.end
            line = lines[row - 1]
            new_line = line[:col] + SWAPS[t.string] + line[end:]
            out.append((row, t.string, SWAPS[t.string], "".join(lines[:row - 1] + [new_line] + lines[row:])))
    return out


def tests_pass(files, test_name):
    """Whether the tests in test_name pass in a folder holding files (a scratch folder, removed after)."""
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        try:
            p = subprocess.run([sys.executable, "-m", "unittest", "-q", test_name[:-3]], cwd=d, capture_output=True,
                               text=True, timeout=TIMEOUT)
        except subprocess.TimeoutExpired:
            return False
        return p.returncode == 0


def check_script(test_source):
    """A bench check that runs a seed's own tests against her folder: exit 0 only when every one passes."""
    return test_source + '''

if __name__ == "__main__":
    import sys
    result = unittest.main(exit=False, argv=["check"]).result
    sys.exit(0 if result.wasSuccessful() and result.testsRun else 1)
'''


def tasks(seeds=None):
    """Every mutant the seed tests catch, as app bench fix tasks named mut_<seed>_<n> (tier "mutant")."""
    out = []
    for seed in seeds or sorted(SEEDS):
        source, tests = SEEDS[seed]
        mod, test_name = module_file(seed), f"test_{seed}.py"
        if not tests_pass({mod: source, test_name: tests}, test_name):
            raise AssertionError(f"seed {seed}: its own tests fail")
        for n, (row, before, after, mutant) in enumerate(mutations(source)):
            try:
                compile(mutant, mod, "exec")
            except SyntaxError:
                continue
            if tests_pass({mod: mutant, test_name: tests}, test_name):
                continue  # the tests do not catch it: no task
            out.append({"name": f"mut_{seed}_{n}", "kind": "fix", "tier": "mutant",
                        "request": f"python3 -m unittest fails in this folder. Find the bug in {mod} and fix it.",
                        "files": {mod: mutant, test_name: tests}, "check": check_script(tests),
                        "bug": f"line {row}: {after} should be {before}"})
    return out


if __name__ == "__main__":
    found = tasks()
    for seed in sorted(SEEDS):
        print(f"{seed}: {sum(t['name'].startswith(f'mut_{seed}_') for t in found)} tasks")
    print(f"mutants: {len(found)} tasks from {len(SEEDS)} seeds")
