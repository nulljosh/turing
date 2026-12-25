"""eval/coder40.py on a made-up set in the sealed set's format (never the sealed set): a right answer passes, a wrong
one fails, code comes out of a fence, the network is off in her sandbox, and it refuses to run outside a sandbox."""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import coder40 as c  # noqa: E402

fake = tempfile.mkdtemp()
os.makedirs(os.path.join(fake, "tests"))
tasks = [{"id": "f01", "lang": "python", "prompt": "Write add(a, b).", "entry": "add", "test": "tests/f01_test.py"},
         {"id": "f02", "lang": "javascript", "prompt": "Export double(n).", "entry": "double", "test": "tests/f02_test.mjs"},
         {"id": "f03", "lang": "python", "prompt": "Write sub(a, b).", "entry": "sub", "test": "tests/f03_test.py"},
         {"id": "f04", "lang": "python", "prompt": "Write add(a, b) online.", "entry": "add", "test": "tests/f01_test.py"},
         {"id": "f05", "lang": "python", "prompt": "Write add(a, b), annotated.", "entry": "add", "test": "tests/f01_test.py"}]
with open(os.path.join(fake, "tasks.jsonl"), "w") as f:
    f.write("\n".join(json.dumps(t) for t in tasks) + "\n")
open(os.path.join(fake, "tests", "f01_test.py"), "w").write(
    "import importlib.util, sys\ns = importlib.util.spec_from_file_location('a', sys.argv[1]); m = importlib.util.module_from_spec(s)\n"
    "s.loader.exec_module(m)\nassert m.add(2, 3) == 5\n")
open(os.path.join(fake, "tests", "f02_test.mjs"), "w").write(
    "import { pathToFileURL } from 'url';\nconst m = await import(pathToFileURL(process.argv[2]).href);\n"
    "if (m.double(4) !== 8) process.exit(1);\n")
open(os.path.join(fake, "tests", "f03_test.py"), "w").write(
    "import importlib.util, sys\ns = importlib.util.spec_from_file_location('a', sys.argv[1]); m = importlib.util.module_from_spec(s)\n"
    "s.loader.exec_module(m)\nassert m.sub(5, 3) == 2\n")
answers = {"Write add(a, b).": "Here it is:\n```python\ndef add(a, b):\n    return a + b\n```\n",
           "Export double(n).": "```js\nexport function double(n) { return n * 2; }\n```",
           "Write sub(a, b).": "```python\ndef sub(a, b):\n    return a + b\n```",
           # right only when her sandbox's GUARD has blocked the network (localhost resolves anywhere else)
           "Write add(a, b) online.": "```python\nimport socket\ntry:\n    socket.getaddrinfo('localhost', 80)\n    on = False\n"
                                      "except OSError as e:\n    on = 'sandbox' in str(e)\ndef add(a, b):\n    return a + b if on else 0\n```",
           "Write add(a, b), annotated.": "```python\nfrom __future__ import annotations\ndef add(a: int, b: int) -> int:\n    return a + b\n```"}
post = lambda body: answers[json.loads(body)["messages"][1]["content"]]  # noqa: E731
assert c.code_of("Text\n```\nx = 1\n```\nand\n```bash\nrun it\n```", "python") == "x = 1\n"
assert c.code_of("def f():\n    return 1", "python") == "def f():\n    return 1"
env = dict(os.environ)
os.environ.pop("CI", None)
try:
    assert c.main(["--set", fake], post=post) == 2  # never outside a sandbox
finally:
    os.environ.clear()
    os.environ.update(env)
out = tempfile.mkdtemp()
assert c.main(["--set", fake, "--sandboxed", "--model", "m", "--out", out], post=post) == 0
done = json.load(open(os.path.join(out, "coder40-0.json")))
want = {"f01": True, "f02": bool(shutil.which("node")), "f03": False, "f04": True, "f05": True}
assert {r["id"]: r["passed"] for r in done["results"]} == want, done
assert done["line"].startswith("CODER40 model=m total "), done["line"]
assert all(set(r) == {"id", "lang", "passed"} for r in done["results"])  # ids and passes only, never task text
for k in (0, 1):  # in two parts: the same tasks, each asked once, and the parts add up to the same line
    assert c.main(["--set", fake, "--sandboxed", "--shard", f"{k}/2", "--out", out], post=post) == 0
parts = [json.load(open(os.path.join(out, f"coder40-{k}.json")))["results"] for k in (0, 1)]
assert [[r["id"] for r in part] for part in parts] == [["f01", "f03", "f05"], ["f02", "f04"]], parts
said = io.StringIO()
with contextlib.redirect_stdout(said):
    assert c.main(["--score", out, "--model", "m"]) == 0
assert said.getvalue().strip() == done["line"], (said.getvalue(), done["line"])
shutil.rmtree(fake)
shutil.rmtree(out)
print("coder40 ok")
