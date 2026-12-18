"""Her coder's fix-a-bug rows, in the exact form `samantha code` (app/code_cli.py) speaks.

A row starts from a correct function and the asserts that check it (OpenCoder-LLM/opc-sft-stage2 educational_instruct,
MIT, keeps both, as `code` and `testcase`). One token is swapped (< for <=, + for -, 1 for 0, and for or); only a swap
the asserts catch makes a row. The project is two files, NAME.py and test_NAME.py, and the chat is what she sees in a
real session: code_cli's system prompt with both files shown, a request, and her ideal reply: one sentence naming the
bug, the whole fixed file in a --- block, then RUN python3 -m unittest. No teacher model: the right answer is the
code before the swap. eval/mutants.py makes its bench tasks with the same swaps.

Standard library only and no repo imports, because training/kaggle/track.py puts this file above the coder kernel on
Kaggle (with CODE_SYSTEM, code_cli's prompt, defined above it). Running dataset code is running someone else's code,
so it happens only on Kaggle or in CI (KAGGLE_KERNEL_RUN_TYPE or CI set); on this Mac only our own seed runs.

    python3 training/fix_rows.py --check
    python3 training/fix_rows.py --live 60     # CI only (.github/workflows/fixrows.yml): real rows, her base's tokenizer
"""
import ast
import io
import os
import random
import re
import subprocess
import sys
import tempfile
import tokenize

SWAPS = {"<": "<=", "<=": "<", ">": ">=", ">=": ">", "==": "!=", "!=": "==", "+": "-", "-": "+", "*": "+",
         "//": "/", "%": "//", "and": "or", "or": "and", "True": "False", "False": "True", "0": "1", "1": "0", "2": "1"}
FIX_REQUESTS = (
    "python3 -m unittest fails in this folder. Find the bug in {mod} and fix it.",
    "test_{name}.py fails. Fix {mod} so the tests pass.",
    "There is a bug in {entry}() in {mod}: the tests catch it. Please fix it.",
    "The tests fail. Fix the code, not the tests.",
)
BUILD_REQUESTS = (  # a build row: the folder holds only the tests, she writes the module (Qwen3-4B never closed a block)
    "{task}\n\nWrite it as {entry}() in {mod}; test_{name}.py has the tests.",
    "Write {mod} so test_{name}.py passes. {task}",
    "{task} Put {entry}() in {mod} and run the tests.",
)
BUILD_EVERY = 4  # every 4th row read is a build row, the rest fix rows
FIX_MAX_CODE = 1500  # characters: a longer function makes a row too long for a small model's training window
FIX_TIMEOUT = 20     # seconds for one test run of a function from the dataset
FIX_SOURCE = ("OpenCoder-LLM/opc-sft-stage2", "educational_instruct", 118_278)


def mutations(source):
    """Each one-token change of source as (line, before, after, new source), in order. Only code changes: strings,
    comments and docstrings never do."""
    lines = source.splitlines(True)
    out = []
    for t in tokenize.generate_tokens(io.StringIO(source).readline):
        if t.type in (tokenize.OP, tokenize.NAME, tokenize.NUMBER) and t.string in SWAPS:
            (row, col), (_, end) = t.start, t.end
            new_line = lines[row - 1][:col] + SWAPS[t.string] + lines[row - 1][end:]
            out.append((row, t.string, SWAPS[t.string], "".join(lines[:row - 1] + [new_line] + lines[row:])))
    return out


def tests_pass(files, test_name, timeout=FIX_TIMEOUT):
    """Whether the tests in test_name pass in a scratch folder holding files (removed after)."""
    with tempfile.TemporaryDirectory() as d:
        for name, text in files.items():
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        try:
            p = subprocess.run([sys.executable, "-m", "unittest", "-q", test_name[:-3]], cwd=d, capture_output=True,
                               text=True, timeout=timeout)
        except subprocess.TimeoutExpired:
            return False
        return p.returncode == 0


def may_run(allow=False):
    """Whether dataset code may run on this machine: Kaggle, CI, or our own seed."""
    return allow or bool(os.environ.get("KAGGLE_KERNEL_RUN_TYPE") or os.environ.get("CI"))


def asserts_of(testcase):
    """The assert lines of a testcase field: a Python list literal of strings, or one assert per line."""
    try:
        got = ast.literal_eval(testcase) if isinstance(testcase, str) else testcase
    except (ValueError, SyntaxError):
        got = str(testcase).splitlines()
    got = got if isinstance(got, (list, tuple)) else [got]
    return [a.strip() for a in got if isinstance(a, str) and a.strip().startswith("assert ")]


def test_source(name, asserts):
    """test_NAME.py: the asserts as one unittest case, importing everything from NAME.py."""
    body = "\n".join(f"        {a}" for a in asserts)
    cls = "Test" + "".join(w.title() for w in name.split("_"))
    return (f"import unittest\n\nfrom {name} import *\n\n\nclass {cls}(unittest.TestCase):\n    def test_cases(self):\n"
            f"{body}\n\n\nif __name__ == \"__main__\":\n    unittest.main()\n")


def system_for(system, name, files):
    """code_cli's system message for a folder holding files, their contents shown as she sees them."""
    shown = "\n\n".join(f"--- {path}\n{text.rstrip(chr(10))}\n---" for path, text in files.items())
    return (system.format(root=f"/Users/you/{name}", files="\n".join(files))
            + "\n\nTheir contents now, in the same form you write a file:\n\n" + shown)


def build_row(system, code, entry, testcase, task, rng, allow=False):
    """One build chat: a folder holding only test_NAME.py, the task, and her reply writing NAME.py whole and running the
    tests. None when the code fails its own tests, or the task is missing or long."""
    if not may_run(allow):
        raise PermissionError("dataset code runs only on Kaggle or in CI")
    asserts = asserts_of(testcase)
    if not asserts or not isinstance(code, str) or len(code) > FIX_MAX_CODE or not re.fullmatch(r"[A-Za-z_]\w*", entry or "") \
            or not isinstance(task, str) or not 20 <= len(task.strip()) <= 800:
        return None
    name = entry.lower()
    mod, test = f"{name}.py", f"test_{name}.py"
    tests, code = test_source(name, asserts), code.rstrip("\n") + "\n"
    if not tests_pass({mod: code, test: tests}, test):
        return None
    reply = f"--- {mod}\n{code.rstrip(chr(10))}\n---\nRUN python3 -m unittest"
    return [{"role": "system", "content": system_for(system, name, {test: tests})},
            {"role": "user", "content": rng.choice(BUILD_REQUESTS).format(task=task.strip(), mod=mod, name=name, entry=entry)},
            {"role": "assistant", "content": reply}]


def fix_row(system, code, entry, testcase, rng, allow=False):
    """One fix-a-bug chat for a function, or None when no swap is caught (or the original fails its own tests)."""
    if not may_run(allow):
        raise PermissionError("dataset code runs only on Kaggle or in CI")
    asserts = asserts_of(testcase)
    if not asserts or not isinstance(code, str) or len(code) > FIX_MAX_CODE or not re.fullmatch(r"[A-Za-z_]\w*", entry or ""):
        return None
    name = entry.lower()
    mod, test = f"{name}.py", f"test_{name}.py"
    tests, code = test_source(name, asserts), code.rstrip("\n") + "\n"
    if not tests_pass({mod: code, test: tests}, test):
        return None
    options = mutations(code)
    rng.shuffle(options)
    for line, before, after, broken in options[:6]:  # a few tries: most functions have a caught swap early
        try:
            compile(broken, mod, "exec")
        except SyntaxError:
            continue
        if tests_pass({mod: broken, test: tests}, test):
            continue
        reply = (f"The bug is on line {line} of {mod}: `{after}` should be `{before}`.\n\n"
                 f"--- {mod}\n{code.rstrip(chr(10))}\n---\nRUN python3 -m unittest")
        return [{"role": "system", "content": system_for(system, name, {mod: broken, test: tests})},
                {"role": "user", "content": rng.choice(FIX_REQUESTS).format(mod=mod, name=name, entry=entry)},
                {"role": "assistant", "content": reply}]
    return None


def fix_chats(system, seed, n, dirty=lambda text: False, builds=True):
    """Up to n fix-a-bug chats for this seed, from the far end of educational_instruct (the coder kernel's own slices
    of it start at the near end), minus rows dirty() flags (benchmark overlap). builds=False makes fix rows only: the dataset's terse
    code is then shown and repaired, never written from nothing. (chats, a report line)."""
    from concurrent.futures import ThreadPoolExecutor
    from datasets import load_dataset  # on Kaggle only
    repo, config, size = FIX_SOURCE
    span = n * 3  # rows read to find n that make a row: about a third fail their own tests or have no caught swap
    end = size - (seed * span) % max(size - span, 1)
    rows = [r for r in load_dataset(repo, config, split="train", streaming=True).skip(end - span).take(span)
            if not dirty(f"{r.get('instruction', '')}\n{r.get('code', '')}")]

    def one(i):
        """Row i's chat or None (every BUILD_EVERY-th a build row); a per-row seed keeps a round the same however the
        threads interleave."""
        r, rng = rows[i], random.Random(seed * 1_000_003 + i)
        try:
            if builds and i % BUILD_EVERY == BUILD_EVERY - 1:
                return build_row(system, r.get("code"), r.get("entry_point"), r.get("testcase"), r.get("instruction"), rng)
            return fix_row(system, r.get("code"), r.get("entry_point"), r.get("testcase"), rng)
        except Exception:  # one odd row never sinks the round
            return None
    with ThreadPoolExecutor(max_workers=8) as pool:  # each row is a few short test processes: threads overlap them
        chats = [c for c in pool.map(one, range(len(rows))) if c][:n]
    made = sum(not c[2]["content"].startswith("The bug is") for c in chats)
    return chats, f"fix[{end - span}:{end}] kept {len(chats)} of {len(rows)} clean rows ({made} build rows)"


def check():
    """Rows from our own seed, read back through code_cli's own parser: the reply writes the original file."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
    os.environ.setdefault("SAMANTHA_HEADLESS", "1")
    import code_cli
    rng = random.Random(0)
    code = 'def letter(score):\n    """A for 90 and up, else B."""\n    if score >= 90:\n        return "A"\n    return "B"\n'
    cases = '["assert letter(95) == \'A\'", "assert letter(90) == \'A\'", "assert letter(89) == \'B\'"]'
    chat = fix_row(code_cli.SYSTEM, code, "letter", cases, rng, allow=True)
    assert chat and [m["role"] for m in chat] == ["system", "user", "assistant"], chat
    assert chat[0]["content"].startswith("You are Samantha") and "--- test_letter.py\n" in chat[0]["content"]
    assert code_cli.edits_in(chat[2]["content"]) == [("letter.py", code.rstrip("\n"))]
    assert code_cli.actions_in(chat[2]["content"]) == ([], ["python3 -m unittest"])
    assert fix_row(code_cli.SYSTEM, code, "letter", "[]", rng, allow=True) is None  # no asserts, no row
    task = "Write a function that gives the letter grade for a score: A for 90 and up, else B."
    made = build_row(code_cli.SYSTEM, code, "letter", cases, task, rng, allow=True)
    assert "--- test_letter.py\n" in made[0]["content"] and "--- letter.py\n" not in made[0]["content"], made[0]
    assert task in made[1]["content"] and code_cli.edits_in(made[2]["content"]) == [("letter.py", code.rstrip("\n"))]
    assert code_cli.actions_in(made[2]["content"]) == ([], ["python3 -m unittest"])
    assert build_row(code_cli.SYSTEM, code, "letter", cases, "x", rng, allow=True) is None  # no real task, no row
    assert fix_row(code_cli.SYSTEM, "def f(:\n", "f", '["assert f() == 1"]', rng, allow=True) is None  # broken already
    assert mutations("x = a < b  # a < b\n") == [(1, "<", "<=", "x = a <= b  # a < b\n")]  # comments stay
    class Stream(list):
        """A stand-in for a streamed dataset: skip and take over our own seed rows."""
        def skip(self, k):
            """The rows after the first k."""
            return Stream(self[k:]) if k < len(self) else Stream(self)

        def take(self, k):
            """The first k rows."""
            return Stream(self[:k])
    fake = type(sys)("datasets")
    fake.load_dataset = lambda *a, **k: Stream([{"code": code, "entry_point": "letter", "testcase": cases, "instruction": task}] * 6)
    sys.modules["datasets"], ci = fake, os.environ.get("CI")
    os.environ["CI"] = "1"
    try:
        chats, line = fix_chats(code_cli.SYSTEM, 0, 4)  # rows 0-2 fix, row 3 a build
        assert len(chats) == 4 and line.startswith("fix[") and "kept 4 of" in line and "(1 build rows)" in line, line
        assert "(0 build rows)" in fix_chats(code_cli.SYSTEM, 0, 4, builds=False)[1]
        assert fix_chats(code_cli.SYSTEM, 0, 2, dirty=lambda text: True)[0] == []  # benchmark overlap: nothing kept
    finally:
        sys.modules.pop("datasets", None)
        os.environ.pop("CI") if ci is None else os.environ.update(CI=ci)
    saved = {k: os.environ.pop(k, None) for k in ("CI", "KAGGLE_KERNEL_RUN_TYPE")}
    try:
        fix_row(code_cli.SYSTEM, code, "letter", cases, rng)
        raise AssertionError("dataset code ran outside Kaggle and CI")
    except PermissionError:
        pass
    finally:
        os.environ.update({k: v for k, v in saved.items() if v is not None})
    print("fix_rows ok")


def live(n, base="Qwen/Qwen3-4B-Instruct-2507", maxlen=1536):
    """Make n rows from the real dataset (CI only) and say how many fit the kernel's MAXLEN in her base's chat template,
    so a Kaggle round never finds out on GPU time. Exit 1 when under half of the rows read make a row or fit."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
    os.environ.setdefault("SAMANTHA_HEADLESS", "1")
    import code_cli
    from transformers import AutoTokenizer
    tok = AutoTokenizer.from_pretrained(base)
    chats, line = fix_chats(code_cli.SYSTEM, 0, n)
    sizes = sorted(len(tok(tok.apply_chat_template(c, tokenize=False), add_special_tokens=False)["input_ids"]) for c in chats)
    fit = sum(x <= maxlen for x in sizes)
    print(line)
    print(f"tokens: min {sizes[0] if sizes else 0} median {sizes[len(sizes) // 2] if sizes else 0} max {sizes[-1] if sizes else 0}; "
          f"{fit} of {len(chats)} fit MAXLEN={maxlen}")
    if chats:
        print("--- one row's request and reply ---\n" + chats[0][1]["content"] + "\n\n" + chats[0][2]["content"][:1200])
    return 0 if len(chats) >= n // 2 and fit >= len(chats) // 2 else 1


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    elif "--live" in sys.argv:
        sys.exit(live(int(sys.argv[sys.argv.index("--live") + 1])))
