"""What a debugger would show her: the values inside the project's own functions while a failing unittest ran.

`samantha code` (app/code_cli.py) calls this after a test run that ends in an AssertionError: the failing test runs
again in a subprocess with a line tracer, and each return from a project function (never a test file) is reported
with its line, its locals and the values of the plain parts of its return expression. fix_median (2026-12-09) read
`3.5 != 2.5` nine times and never saw that s[n // 2] is 3 and s[n // 2 + 1] is 4.
"""
import os
import re
import subprocess
import sys

TRACE_TIMEOUT = 30
RETURNS_SHOWN = 3

# Runs in the project folder as `python3 -c TRACER TEST_ID`. Only reads: it prints what it saw, writes nothing.
TRACER = r'''
import ast, linecache, os, reprlib, sys, unittest
root = os.path.realpath(os.getcwd())
sys.path.insert(0, root)
r = reprlib.Repr()
r.maxlist = r.maxdict = r.maxset = r.maxtuple = 8
r.maxstring = r.maxother = 60
seen = []

def parts(frame, line):
    """name = value for the plain parts of a return expression: subscripts, attributes and arithmetic, never a call."""
    text = line.strip()
    if not text.startswith("return "):
        return []
    try:
        tree = ast.parse(text[7:], mode="eval")
    except SyntaxError:
        return []
    nodes = [n for n in ast.walk(tree.body) if isinstance(n, (ast.Subscript, ast.BinOp, ast.Attribute))
             and not any(isinstance(m, (ast.Call, ast.Lambda, ast.NamedExpr)) for m in ast.walk(n))]
    nodes.sort(key=lambda n: (not isinstance(n, ast.Subscript), len(ast.unparse(n))))
    out = []
    for n in nodes:
        src = ast.unparse(n)
        if n is tree.body or any(o.startswith(src + " = ") for o in out):
            continue
        try:
            out.append(f"{src} = {r.repr(eval(src, frame.f_globals, dict(frame.f_locals)))}")
        except Exception:
            pass
    return out[:6]

def held(frame):
    """The frame's locals, and self's fields when it is a method."""
    out = []
    for k, v in frame.f_locals.items():
        if k == "self" and hasattr(v, "__dict__"):
            out += [f"self.{a} = {r.repr(b)}" for a, b in vars(v).items()]
        elif not k.startswith("__"):
            out.append(f"{k} = {r.repr(v)}")
    return ", ".join(out)[:300]

def local(frame, event, arg):
    if event == "return":
        line = linecache.getline(frame.f_code.co_filename, frame.f_lineno)
        name = os.path.relpath(frame.f_code.co_filename, root)
        said = parts(frame, line)
        seen.append(f"{name} line {frame.f_lineno}, in {frame.f_code.co_name}, returned {r.repr(arg)}: `{line.strip()}`"
                    + (f" with {held(frame)}" if held(frame) else "") + (f"; there {', '.join(said)}" if said else ""))
    return local

def tracer(frame, event, arg):
    f = os.path.realpath(frame.f_code.co_filename)
    if event == "call" and f.startswith(root + os.sep) and os.path.isfile(f) and not os.path.basename(f).startswith("test"):
        return local
    return None

suite = unittest.defaultTestLoader.loadTestsFromName(sys.argv[1])
sys.settrace(tracer)
unittest.TextTestRunner(stream=open(os.devnull, "w")).run(suite)
sys.settrace(None)
print("\n".join(seen[-%d:]))
''' % RETURNS_SHOWN


def failing_tests(out):
    """The unittest ids of the tests that failed on an assertion (FAIL:, not ERROR:), newest Python's form or older."""
    ids = []
    for name, where in re.findall(r"^FAIL: (\w+) \(([\w.]+)\)", out, re.M):
        ids.append(where if where.endswith("." + name) else f"{where}.{name}")
    return list(dict.fromkeys(ids))


def trace(root, out):
    """The note for her after a unittest run's output: what the project's functions returned in the first failing
    test, or "" when nothing failed on an assertion or nothing in the project was called."""
    ids = failing_tests(out)
    if not ids or "AssertionError" not in out:
        return ""
    try:
        p = subprocess.run([sys.executable, "-c", TRACER, ids[0]], cwd=root, capture_output=True, text=True,
                           stdin=subprocess.DEVNULL, timeout=TRACE_TIMEOUT,
                           env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
    except (OSError, subprocess.TimeoutExpired):
        return ""
    seen = p.stdout.strip()
    if p.returncode or not seen:
        return ""
    return f"\n(Traced {ids[0]}; what your code returned, last call last:\n{seen})"
