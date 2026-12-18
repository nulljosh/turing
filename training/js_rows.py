"""JavaScript practice from the Python tasks her coder already draws on (training/self_rows.py samples and tests them).

The sealed set's JavaScript was her weakest part untrained (4 of 10, against 14 of 30 in Python), and no round had any.
OpenCoder's tasks carry asserts like `assert f([1, 2], 3) == 4`. When both sides are plain values that mean the same in
both languages, the assert becomes a node one and the request asks for JavaScript. Anything that does not carry over is
dropped: floats (rounding), None, tuples and sets inside values, dictionaries without string keys, and requests that
lean on a Python word. No teacher model: she answers, node runs the asserts, only passing answers are learned.

Standard library only at import; training/kaggle/track.py puts this file above self_rows.py in the coder kernel.

    python3 training/js_rows.py --check
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

JS_TIMEOUT = 20
JS_SKIP = re.compile(r"\b(python|pythonic|tuples?|dict|dicts|dictionary|dictionaries|sets?|none|lambda|generator|decorator|"
                     r"comprehension|numpy|pandas|itertools|collections|kwargs|class|bytes|complex|float|floats)\b", re.I)


def js_value(value):
    """A Python literal as JavaScript source, or None when it does not mean the same there."""
    if isinstance(value, (bool, str)):
        return json.dumps(value)
    if isinstance(value, int):
        return str(value) if abs(value) < 2 ** 53 else None
    if isinstance(value, list):
        parts = [js_value(v) for v in value]
        return None if None in parts else "[" + ", ".join(parts) + "]"
    if isinstance(value, dict) and all(isinstance(k, str) for k in value):
        parts = [js_value(v) for v in value.values()]
        return None if None in parts else "{" + ", ".join(f"{json.dumps(k)}: {v}" for k, v in zip(value, parts)) + "}"
    return None


def js_assert(line, entry):
    """`assert entry(args) == value` as a node assert, or None for any other shape."""
    try:
        test = ast.parse(line.strip()).body[0].test
        if not (isinstance(test, ast.Compare) and len(test.ops) == 1 and isinstance(test.ops[0], ast.Eq)):
            return None
        call = test.left
        if not (isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == entry and not call.keywords):
            return None
        parts = [js_value(ast.literal_eval(a)) for a in [*call.args, test.comparators[0]]]
    except (SyntaxError, ValueError, AttributeError, IndexError, TypeError, RecursionError):
        return None
    return None if None in parts else f"assert.deepStrictEqual({entry}({', '.join(parts[:-1])}), {parts[-1]});"


def js_task(task, entry, asserts):
    """(request, node asserts) for one Python task, or None when it does not carry over whole."""
    task = re.sub(r"\b(a|in) python (function|program|code)\b", r"\1 JavaScript \2", task, flags=re.I)
    task = re.sub(r"\bpython (function|program|code)\b", r"JavaScript \1", task, flags=re.I)
    if JS_SKIP.search(task) or "```" in task or not re.fullmatch(r"[A-Za-z_]\w*", entry or ""):
        return None
    tests = [js_assert(a, entry) for a in asserts]
    if len(tests) < 2 or None in tests:  # one assert is too easy to pass by luck
        return None
    if "javascript" not in task.lower():
        task += "\n\nWrite it in JavaScript."
    return task, "const assert = require('node:assert');\n" + "\n".join(tests) + "\n"


def node_path():
    """Where node is: on the machine, or in the nodejs-wheel-binaries package the coder kernel installs. None without it."""
    found = shutil.which("node")
    if found:
        return found
    try:
        import nodejs_wheel
    except ImportError:
        return None
    path = os.path.join(os.path.dirname(nodejs_wheel.__file__), "bin", "node")
    return path if os.path.exists(path) else None


def js_passes(code, tests, node=None):
    """Whether code passes the node asserts in a scratch folder, removed after."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "answer.cjs")
        with open(path, "w") as f:
            f.write(re.sub(r"^export (default )?(?=(async )?function|const|let|class)", "", code or "", flags=re.M) + "\n" + tests)
        try:
            return subprocess.run([node or node_path(), "--max-old-space-size=256", path], cwd=d, capture_output=True,
                                  stdin=subprocess.DEVNULL, timeout=JS_TIMEOUT).returncode == 0
        except subprocess.TimeoutExpired:
            return False


def js_check():
    """Our own small cases; the node half only where node is."""
    assert js_assert("assert f([1, 'a'], True) == {'k': -2}", "f") == 'assert.deepStrictEqual(f([1, "a"], true), {"k": -2});'
    for odd in ("assert f(1.5) == 2", "assert f(1) == None", "assert f((1, 2)) == 3", "assert f({1: 2}) == 3", "assert f(1)",
                "assert g(1) == 1", "assert f(x) == 1", "assert abs(f(1) - 2) < 1", "assert f(1) == 2 == 2", "not code ("):
        assert js_assert(odd, "f") is None, odd
    asserts = ["assert twice(3) == 6", "assert twice(0) == 0"]
    task, tests = js_task("Write a python function to double a number.", "twice", asserts)
    assert task == "Write a JavaScript function to double a number." and tests.count("deepStrictEqual") == 2, task
    assert js_task("Double a number.", "twice", asserts)[0].endswith("Write it in JavaScript.")
    assert js_task("Return a tuple of both.", "twice", asserts) is None and js_task("Double a number.", "twice", asserts[:1]) is None
    if node_path():
        assert js_passes("function twice(n) { return n * 2; }", tests) and js_passes("const twice = n => n * 2;", tests)
        assert not js_passes("function twice(n) { return n + 2; }", tests) and not js_passes(None, tests)
    print("js_rows ok" + ("" if node_path() else " (no node here: its runs skipped)"))


if __name__ == "__main__":
    js_check() if "--check" in sys.argv else sys.exit(__doc__)
