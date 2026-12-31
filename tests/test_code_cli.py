"""app/code_cli.py with a fake model: reads, a diffed write on yes, a refused write, a run, /undo, and no path escapes."""
import json
import os
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import code_cli as c

home = os.path.realpath(tempfile.mkdtemp())
root = os.path.join(home, "proj")
os.makedirs(root)
open(os.path.join(root, "app.py"), "w").write("print('hi')\n")
open(os.path.join(root, ".env"), "w").write("KEY=secret\n")

replies = iter(["READ app.py\nREAD .env\nREAD ../../etc/passwd",
                "--- app.py\nprint('hello')\n---\n--- ../evil.py\nx\n---\nRUN python3 app.py",
                "Changed the greeting to hello."])
sent = []
def post(body):
    """The fake model: records what it was sent, answers in order."""
    sent.append(json.loads(body))
    return next(replies)

said, asked = [], []
s = c.Session(root, confirm=lambda q: asked.append(q) or True, say=said.append, post=post)
assert ".env" not in s.files and "app.py" in s.files, s.files
# secret names she never lists, reads or searches, in a folder or by their ending; plain code with a like name is not one
for name in ("secrets/prod.json", "credentials/aws.json", "config/secrets/db.yml", "prod.env", "env.local", "conf/env.production",
             "terraform.tfvars", "android/app.keystore", "release.jks", "service-account.json", "keys/serviceAccountKey.json",
             ".env", "secrets.json", "config/secrets.yml", "id_rsa", "cert.pem"):
    assert c.SECRET.search(name) and not c.safe(root, name), name
for name in ("app.py", "migrations/env.py", "environment.py", "src/env.d.ts", "service_account.py", "docs/keystore.md", "secretary.py"):
    assert not c.SECRET.search(name), name
out = s.ask("say hello instead")
assert out == "Changed the greeting to hello.", out
results = sent[1]["messages"][-1]["content"]
assert "print('hi')" in results and "KEY=secret" not in results and "not readable here" in results, results
assert open(os.path.join(root, "app.py")).read() == "print('hello')\n"
assert not os.path.exists(os.path.join(home, "evil.py"))
assert any(q.startswith("Write app.py") for q in asked) and any(q.startswith("Run: python3 app.py") for q in asked), asked
assert "exit 0" in sent[2]["messages"][-1]["content"] and "hello" in sent[2]["messages"][-1]["content"]
assert any(t.startswith("--- a/app.py") for t in said), said
assert s.undo_last() == "Put back the last write." and open(os.path.join(root, "app.py")).read() == "print('hi')\n"

# a no writes nothing and runs nothing
s2 = c.Session(root, confirm=lambda q: False, say=lambda t: None, post=lambda b: "--- new.py\nx = 1\n---\nRUN touch made")
s2.ask("make a file")
assert not os.path.exists(os.path.join(root, "new.py")) and not os.path.exists(os.path.join(root, "made"))

# a dead server is a reply, never a crash
def down(body):
    """A server that is not there."""
    raise OSError("connection refused")
assert "no local model answered" in c.ask_model([{"role": "user", "content": "hi"}], down)
# a base's own tool tags read as her own lines; inside a file they are text
tag = "<tool_call>\n<function=%s>\n<parameter=%s>\n%s\n</parameter>\n</function>\n</tool_call>"
assert c.plain(tag % ("run_command", "command", "node test.js")) == "RUN node test.js"
assert c.plain(tag % ("READ", "path", "a.py")) == "READ a.py"
assert c.plain('<function_calls>\n<invoke name="RUN">\n<parameter name="command">ls</parameter>\n</invoke>\n</function_calls>') == "RUN ls"
assert c.edits_in(c.plain('<tool_call>\n<function=write_file>\n<parameter=path>\na.py\n</parameter>\n<parameter=content>\nprint(1)\n</parameter>\n</function>\n</tool_call>'))
kept = "--- doc.md\n" + tag % ("RUN", "command", "rm a") + "\n---"
assert c.plain(kept) == kept
assert c.plain(tag % ("RUN", "command", "cat > a <<E\nx\nE")).startswith("<function=RUN>")
assert c.main([home + "/nope"]) == 1
# the shapes a small model writes instead of the --- form: fences inside a block, a named fence, backticked commands
assert c.edits_in("--- `todo.py`\n```python\nprint(1)\n```\n---") == [("todo.py", "print(1)")]
# what she says after her closing ``` stays out of the file, a README keeps its fences, and the prompt's own example is no file (app_todo, 2026-12-31)
assert c.edits_in("--- todo.py\n```python\nprint(1)\n```\n\nNow let me test it.\nRUN python3 todo.py\n---") == [("todo.py", "print(1)")]
assert c.edits_in("--- README.md\n# Hi\n```bash\nls\n```\nmore\n---") == [("README.md", "# Hi\n```bash\nls\n```\nmore")]
assert c.edits_in("--- path/to/file\nwhole file content\n---") == []
assert c.edits_in(c.plain("--- path/to/file\n--- draw.js\nlet a = 1;\n---")) == [("draw.js", "let a = 1;")]
# a fence with no name beside it whose code opens with its own (half her demos, 2026-12-31), never a comment that only mentions a file
assert c.edits_in("```js\n// draw.js \u2014 a red train\nlet a = 1;\n```\nIt runs.") == [("draw.js", "// draw.js \u2014 a red train\nlet a = 1;")]
assert c.edits_in("```python\n# todo.py\nprint(1)\n```") == [("todo.py", "# todo.py\nprint(1)")]
assert c.edits_in("```python\n# todo.py must exist first\nprint(1)\n```") == [] and c.edits_in("```js\n// run draw.js\nlet a;\n```") == []
assert c.edits_in("Here it is.\n\n**todo.py**\n```python\nprint(2)\n```\nRUN `python3 todo.py`") == [("todo.py", "print(2)")]
assert c.edits_in("```python wordfreq.py\nimport sys\n```") == [("wordfreq.py", "import sys")]
assert c.edits_in("Try this:\n```python\nprint(3)\n```") == []  # a fence that names no file is never a write
assert c.actions_in("**todo.py**\n```python\nRUN rm -rf x\n```\nRUN: `python3 -m unittest`\n- READ `stats.py`") == (["stats.py"], ["python3 -m unittest"])
assert c.actions_in("--- Dockerfile\nRUN make\n---") == ([], [])  # a RUN inside a file being written is content, not a command
# the exact shapes Qwen2.5-Coder-3B wrote on the app bench's first run (2026-12-09)
assert c.edits_in("RUN node test.js\n---\nslugify.js\nfunction s() {}\n---\nChanged it.") == [("slugify.js", "function s() {}")]
assert c.edits_in("1. **Create the `todo.py` file:**\n\n```python\nimport json\n```\n\n2. Run it:\n```bash\npython3 todo.py list\n```") == [("todo.py", "import json")]
assert c.edits_in("### prices.py\n```python\nA = 1\n```\n\n### cart.py\n```python\nB = 2\n```") == [("prices.py", "A = 1"), ("cart.py", "B = 2")]
assert c.edits_in("Run the tests in test_cart.py:\n```bash\npython3 -m unittest\n```") == []  # a shell fence is never a write
assert c.edits_in("### notes.md\n```python\nx = 1\n```") == []  # the language does not fit the name
assert c.edits_in("```python\nimport re\n```", hint="wordfreq.py") == [("wordfreq.py", "import re")]
assert c.edits_in("```python\na\n```\n```python\nbb\n```", hint="wordfreq.py") == [("wordfreq.py", "bb")]  # the longest
small = c.Session(root, confirm=lambda q: True, say=lambda t: None, post=lambda b: "")
assert "Their contents now" in small.messages[0]["content"] and "print('hi')" in small.messages[0]["content"]
assert "KEY=secret" not in small.messages[0]["content"]
# run 2 (2026-12-09): a RUN left inside the block, a bare script run, the longest fence when the request names one file
assert c.edits_in("--- stats.py\nx = 1\n\nRUN python3 -m unittest\n---") == [("stats.py", "x = 1")]
assert c.actions_in("--- stats.py\nx = 1\nRUN python3 -m unittest\n---") == ([], ["python3 -m unittest"])
assert c.edits_in("Here:\n```python\nprint(1)\n```\nOr:\n```python\nimport sys\nprint(sys.argv)\n```", hint="todo.py") == [("todo.py", "import sys\nprint(sys.argv)")]
assert "--- app.py\nprint('hi')\n---" in small.messages[0]["content"]
open(os.path.join(root, "hi.py"), "w").write("print('ran')\n")
assert "ran" in c.Session(root, confirm=lambda q: True, say=lambda t: None).run("hi.py")
# run 3 (2026-12-09): the program file among several names, a no-op write said out loud, repeats and unrun changes nudged
assert c.request_file("Write todo.py ... keep the items in todo.json") == "todo.py"
assert c.request_file("node test.js fails. Fix slugify.js") is None and c.request_file("make notes.json") == "notes.json"
said3, replies3 = [], iter(["--- app.py\nprint('hi')\n---", "--- app.py\nprint('hi')\n---", "Done."])
s3 = c.Session(root, confirm=lambda q: True, say=said3.append, post=lambda b: next(replies3))
s3.ask("tidy app.py")
log3 = "\n".join(m["content"] for m in s3.messages if m["role"] == "user")
assert "unchanged" in log3 and "exactly the same reply" in log3, log3
s4 = c.Session(root, confirm=lambda q: True, say=lambda t: None, post=lambda b, it=iter(["--- app.py\nprint('yo')\n---", "Done."]): next(it))
s4.ask("say yo")
assert "Nothing was run after that change" in s4.messages[3]["content"], s4.messages[3]["content"]
many = "\n".join(f"RUN echo {i}" for i in range(20))
s5 = c.Session(root, confirm=lambda q: True, say=lambda t: None, post=lambda b, it=iter([many, "Done."]): next(it))
s5.ask("echo")
assert "12 more commands not run" in s5.messages[3]["content"]
# run 4 (2026-12-09): shell fences run, existing tests locked, the tests run for her after a change she never ran
assert c.shell_runs("Run:\n```bash\n$ python3 -m unittest\n```") == ["python3 -m unittest"]
assert c.shell_runs("```sh\necho hi | python3 wf.py\ncd /\nrm -rf x\n```") == []  # pipes, cd and non-dev commands never run
assert c.shell_runs("```python\npython3 x.py\n```") == [] and c.is_test("test_bank.py") and c.is_test("tests/a.py")
assert not c.is_test("bank.py") and not c.is_test("contest.py")
lock = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(lock, "bank.py"), "w").write("X = 1\n")
open(os.path.join(lock, "test_bank.py"), "w").write("import unittest\nfrom bank import X\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(X, 2)\n")
assert c.test_command(lock) == "python3 -m unittest"
replies6 = iter(["--- test_bank.py\nprint('gone')\n---", "--- bank.py\nX = 2\n---", "Done."])
s6 = c.Session(lock, confirm=lambda q: True, say=lambda t: None, post=lambda b: next(replies6))
s6.ask("fix bank.py so the check passes")
log6 = [m["content"] for m in s6.messages if m["role"] == "user"]
assert "tests stay as they are" in log6[1] and "import unittest" in open(os.path.join(lock, "test_bank.py")).read()
assert "RUN python3 -m unittest: exit 0" in log6[2], log6[2]  # her change, run for her
shutil.rmtree(lock)
# run 5-7 (2026-12-09): stuck in a loop with a failing test, she samples fixes from a clean context, each checked in a
# scratch copy; the first that passes goes through the usual diff and yes, and the tests run on it for real
stuck = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(stuck, "bank.py"), "w").write("X = 1\n")
open(os.path.join(stuck, "test_bank.py"), "w").write("import unittest\nfrom bank import X\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(X, 2)\n")
seen7, asked7 = [], []
replies7 = iter(["--- bank.py\nX = 3\n---", "--- bank.py\nX = 3\n---", "--- bank.py\nX = 4\n---",
                 "--- test_bank.py\nX = 0\n---", "--- bank.py\nX = 2\n---", "Done."])
def post7(body):
    """The scripted model: records each request body, answers with the next reply."""
    seen7.append(json.loads(body))
    return next(replies7)
def yes7(question):
    """Say yes to everything, and note each question."""
    asked7.append(question)
    return True
s7 = c.Session(stuck, confirm=yes7, say=lambda t: None, post=post7)
s7.ask("fix bank.py")
assert len(seen7[2]["messages"]) == 2 and "still fails" in seen7[2]["messages"][1]["content"], seen7[2]["messages"]
assert seen7[2]["temperature"] == 0.8 and "X = 3" in seen7[2]["messages"][0]["content"]
assert any("scratch copy" in q for q in asked7) and "self.assertEqual(X, 2)" in open(os.path.join(stuck, "test_bank.py")).read()
assert open(os.path.join(stuck, "bank.py")).read() == "X = 2\n"
assert "RUN python3 -m unittest: exit 0" in s7.messages[-2]["content"], s7.messages[-2]["content"]
assert not [d for d in os.listdir(tempfile.gettempdir()) if d.startswith("samantha-try-")]  # scratch copies cleaned up
shutil.rmtree(stuck)
ex = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(ex, "todo.py"), "w").write("")
assert c.example_runs("`python3 todo.py add buy milk` adds, `python3 todo.py list` lists, `ls | wc` and `python3 gone.py`", ex) \
    == ["python3 todo.py add buy milk", "python3 todo.py list"]
shutil.rmtree(ex)
# run 6 (2026-12-09): a unittest rule line she echoed back became a file named "-----"
rule = "-" * 70
assert c.edits_in(f"FAIL: test_even\n{rule}\nTraceback\n{rule}\nRan 2 tests") == []
# Qwen3-4B (2026-12-09): a whole app in a block whose closing --- never came
assert c.edits_in("--- temp.py\nimport sys\nprint(sys.argv)\n") == [("temp.py", "import sys\nprint(sys.argv)")]
assert c.edits_in("--- a.py\nx = 1\n---\nThen:\n--- b.py\ny = 2") == [("a.py", "x = 1"), ("b.py", "y = 2")]
# run 8 (2026-12-09): result lines she echoed back ran as "node test.js: exit 0"
assert c.actions_in("RUN node test.js: exit 0\nRUN node counter.js notes.txt: exit 1: exit 1\nRUN python3 -m unittest") == \
    ([], ["node test.js", "node counter.js notes.txt", "python3 -m unittest"])
argv_dir = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(argv_dir, "todo.py"), "w").write("import sys\nsys.exit(len(sys.argv) != 3)\n")
said_argv = c.Session(argv_dir, confirm=lambda q: True, say=lambda t: None).run("python3 todo.py add buy milk")
assert "sys.argv was ['todo.py', 'add', 'buy', 'milk']: 4 items" in said_argv, said_argv
shutil.rmtree(argv_dir)
# run 9 (2026-12-09): "the tests fail" runs them for her before her first reply, which sees the error
pre = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(pre, "bank.py"), "w").write("X = 1\n")
open(os.path.join(pre, "test_bank.py"), "w").write("import unittest\nfrom bank import X\n\n\nclass T(unittest.TestCase):\n    def test_x(self):\n        self.assertEqual(X, 2)\n")
seen9 = []
s9 = c.Session(pre, confirm=lambda q: True, say=lambda t: None, post=lambda b: (seen9.append(json.loads(b)), "Done.")[1])
s9.ask("test_bank.py fails, fix it")
first9 = seen9[0]["messages"][-1]["content"]
assert first9.startswith("test_bank.py fails, fix it") and "The tests, run just now" in first9 and "exit 1" in first9, first9
shutil.rmtree(pre)
# run 10 (2026-12-09): a request's "like `X`" is the output its command must show, numbers alone are a format
assert c.expected_outputs("`python3 todo.py add buy milk` adds, `python3 todo.py list` prints them like `1. buy milk`.") == \
    {"python3 todo.py list": "1. buy milk"}
assert c.expected_outputs("`node wc.js a.txt` prints counts like `3 12 64`. Plain like `x`.") == {}
todo = tempfile.mkdtemp(dir=os.path.expanduser("~"))
req = "Write todo.py: `python3 todo.py add buy milk` adds, `python3 todo.py list` prints like `1. buy milk`."
half = "import sys, json, os\nf = 'todo.json'\nitems = json.load(open(f)) if os.path.exists(f) else []\n" \
       "if sys.argv[1] == 'add':\n    items.append(sys.argv[2])\n    json.dump(items, open(f, 'w'))\n" \
       "else:\n    print('\\n'.join(f'{i}. {x}' for i, x in enumerate(items, 1)))\n"
assert c.passes(todo, [("todo.py", half)], req)[0] is False  # stores "buy": runs fine, wrong output
assert c.passes(todo, [("todo.py", half.replace("sys.argv[2]", "' '.join(sys.argv[2:])"))], req)[0] is True
bodies10 = []
s10 = c.Session(todo, confirm=lambda q: True, say=lambda t: None,
                post=lambda b, it=iter([f"--- todo.py\n{half}---", "Done."]): (bodies10.append(b), next(it, "Done."))[1])
s10.ask(req)
assert "It did not." in json.loads(bodies10[1])["messages"][-1]["content"], bodies10[1]
assert len(bodies10) > 2, "she said done with a wrong output: her tries start instead of the session ending"
fixed10 = half.replace("sys.argv[2]", "' '.join(sys.argv[2:])")
os.remove(os.path.join(todo, "todo.json"))
s11 = c.Session(todo, confirm=lambda q: True, say=lambda t: None,
                post=lambda b, it=iter([f"--- todo.py\n{half}---", "--- todo.py\n" + half + "# again\n---", f"--- todo.py\n{fixed10}---", "Done."]): next(it))
s11.ask(req)  # wrong output twice: her tries start, and the one that prints `1. buy milk` wins
assert "' '.join(sys.argv[2:])" in open(os.path.join(todo, "todo.py")).read()
shutil.rmtree(todo)
# run 11 (2026-12-09): her whole todo.py sat in a fence indented under a numbered step, and nothing was written
step = ("1. **Create the `todo.py` file**:\n   ```python\n   import sys\n\n   def main():\n       print(sys.argv)\n   ```\n\n"
        "2. **Create the `todo.json` file**:\n   ```json\n   []\n   ```\n")
assert c.edits_in(step, "todo.py") == [("todo.py", "import sys\n\ndef main():\n    print(sys.argv)"), ("todo.json", "[]")], c.edits_in(step, "todo.py")
assert c.shell_runs("Run it:\n  ```bash\n  python3 todo.py list\n  ```") == ["python3 todo.py list"]
assert c.edits_in("--- sort.py\nimport sys\nprint(1)\n```\n---") == [("sort.py", "import sys\nprint(1)")]  # half a fence
# run 12 (2026-12-09): a test file she wrote herself this request stays hers to fix; the user's stay locked
own = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(own, "sortlines.py"), "w").write("print(1)\n")
s12 = c.Session(own, confirm=lambda q: True, say=lambda t: None,
                post=lambda b, it=iter(["--- test_sortlines.py\nimport unittest\nraise SystemExit(3)\n---",
                                        "--- test_sortlines.py\nimport unittest\n---", "Done."]): next(it))
s12.ask("add a --reverse flag to sortlines.py")
assert open(os.path.join(own, "test_sortlines.py")).read().rstrip() == "import unittest", "her own test stayed locked"
shutil.rmtree(own)
# a seeded bench run: sampled replies draw SEED, SEED + 1, ...; a greedy one sends no seed
sent = []
c.SEED, c.DRAWS[0] = 1000, 0
for t in (0.8, 0, 0.7):
    c.ask_model([], post=lambda body: (sent.append(json.loads(body)), "ok")[1], temperature=t)
c.SEED = None
assert [x.get("seed") for x in sent] == [1000, None, 1001], sent
# run 13 (2026-12-09): her todo.py printed its own usage for `add buy milk` three tries running; say which test sent it
src = 'import sys\nif len(sys.argv) < 2:\n    print("Usage: todo.py add <item> | list")\nif len(sys.argv) != 3:\n    print("Usage: todo.py add <item>")\n    sys.exit(1)\n'
where = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(where, "todo.py"), "w").write(src)
said = c.Session(where, confirm=lambda q: True, say=lambda t: None, post=None).run("python3 todo.py add buy milk")
assert said.endswith("(That message is printed by todo.py line 5, under line 4: `if len(sys.argv) != 3:`, and len(sys.argv) "
                     "is 4 here)"), said
assert c.printed_where(where, ["python3", "todo.py"], "Traceback (most recent call last):\nUsage: todo.py add <item>") == ""
shutil.rmtree(where)
# run 13: `node counter.js notes.txt` with no notes.txt printed `No such file: notes.txt`, exactly as asked, and was
# called a failure; she then read argv[1] (her own script) to make it "pass"
wc = "Write counter.js: `node counter.js notes.txt` prints counts. A missing file prints `No such file: notes.txt` and exits 1."
assert c.asked_for(wc, "No such file: notes.txt\n") and not c.asked_for(wc, "Usage: counter.js FILE\n")
assert not c.asked_for(wc, "No such file: notes.txt\nTraceback (most recent call last):\n")
js = tempfile.mkdtemp(dir=os.path.expanduser("~"))
counter = "const fs = require('fs');\nconst f = process.argv[2];\nif (!fs.existsSync(f)) { console.log('No such file: ' + f); process.exit(1); }\nconsole.log('1 1 1');"
seen13 = []
s13 = c.Session(js, confirm=lambda q: True, say=lambda t: None,
                post=lambda b, it=iter([f"--- counter.js\n{counter}\n---", "Done."]): (seen13.append(json.loads(b)), next(it))[1])
assert s13.ask(wc) == "Done." and len(seen13) == 2, len(seen13)
assert "not a failure" in seen13[1]["messages"][-1]["content"]
shutil.rmtree(js)
# run 13 (hard_flags): adding --reverse she dropped the plain sort, and nothing she could run would show it
flags = tempfile.mkdtemp(dir=os.path.expanduser("~"))
plain = 'import sys\nfor line in sorted(sys.stdin.read().splitlines()):\n    print(line)\n'
open(os.path.join(flags, "sortlines.py"), "w").write(plain)
broke = 'import sys\nlines = sys.stdin.read().splitlines()\nif "--reverse" in sys.argv:\n    lines.sort(reverse=True)\nprint("\\n".join(lines))'
seen14 = []
s14 = c.Session(flags, confirm=lambda q: True, say=lambda t: None,
                post=lambda b, it=iter([f"--- sortlines.py\n{broke}\n---", "Done."]): (seen14.append(json.loads(b)), next(it))[1])
s14.ask("Add --reverse to sortlines.py. Without flags it must work exactly as it does now.")
told = seen14[1]["messages"][-1]["content"]
assert "no flags, before your change: alpha | alpha | bravo | charlie | delta" in told, told
assert "(NOT the same as before)" in told and "--reverse, now: delta | charlie | bravo | alpha | alpha" in told, told
assert "Nothing was run" not in told and "must still print what it printed before" in told
# run 14: she read that and said it worked; a changed default now fails, and a try that keeps it wins
open(os.path.join(flags, "sortlines.py"), "w").write(plain)
kept = 'import sys\nprint("\\n".join(sorted(sys.stdin.read().splitlines(), reverse="--reverse" in sys.argv)))'
s15 = c.Session(flags, confirm=lambda q: True, say=lambda t: None,
                post=lambda b, it=iter([f"--- sortlines.py\n{broke}\n---", "It works.", f"--- sortlines.py\n{kept}\n---"]): next(it, "Done."))
s15.ask("Add --reverse to sortlines.py. Without flags it must work exactly as it does now.")
assert open(os.path.join(flags, "sortlines.py")).read().strip() == kept
shutil.rmtree(flags)
# run 13 (fix_slugify): node's internal frames buried the one line that shows the input; quote it as Python would
trace = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(trace, "test.js"), "w").write("const assert = require('assert');\nassert.strictEqual(' a '.trim() + 'x', 'b');\n")
noisy = (f"node:assert:152\n  throw new AssertionError(obj);\n  ^\n\nAssertionError [ERR_ASSERTION]: Expected values\n\n"
         f"    at Object.<anonymous> ({os.path.realpath(trace)}/test.js:2:8)\n    at Module._compile (node:internal/modules/cjs/loader:1929:14)\n"
         "    at node:internal/main/run_main_module:33:47 {\n  generatedMessage: true,\n  code: 'ERR_ASSERTION'\n}\n\nNode.js v24\n")
tidy = c.tidy_trace(os.path.realpath(trace), noisy)
assert "node:internal" not in tidy and "generatedMessage" not in tidy and "throw new" not in tidy, tidy
assert tidy.endswith("(test.js line 2: `assert.strictEqual(' a '.trim() + 'x', 'b');`)\n"), tidy
assert c.tidy_trace(trace, "Traceback (most recent call last):\n") == "Traceback (most recent call last):\n"
shutil.rmtree(trace)
# run 14 (fix_median): "```python", "--- stats.py", the file, "```", then prose and a made-up RUN result, no closing ---
told14 = "Fixed:\n\n```python\n--- stats.py\ndef median(xs):\n    return 1\n```\n\nNow, let's run it.\n\nRUN python3 -m unittest: exit 0\nAll tests passed!"
assert c.edits_in(told14) == [("stats.py", "def median(xs):\n    return 1")], c.edits_in(told14)
assert c.actions_in(told14) == ([], ["python3 -m unittest"]), c.actions_in(told14)
assert c.edits_in("--- a.py\n```python\nx = 1\n```\n---") == [("a.py", "x = 1")]  # a fence of its own, unfence's job
# run 14 (fix_median): `3.5 != 2.5` nine times, never seeing s[n // 2] is 3; a failing unittest run now shows its values
med = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(med, "stats.py"), "w").write("def median(xs):\n    s = sorted(xs)\n    n = len(s)\n    return (s[n // 2] + s[n // 2 + 1]) / 2\n")
open(os.path.join(med, "test_stats.py"), "w").write("import unittest\nfrom stats import median\nclass T(unittest.TestCase):\n"
                                                   "    def test_even(self):\n        self.assertEqual(median([4, 1, 3, 2]), 2.5)\n")
ran14 = c.Session(med, confirm=lambda q: True, say=lambda t: None, post=None).run("python3 -m unittest")
assert "stats.py line 4, in median, returned 3.5" in ran14 and "s = [1, 2, 3, 4]" in ran14, ran14
assert "s[n // 2] = 3, s[n // 2 + 1] = 4" in ran14, ran14
open(os.path.join(med, "stats.py"), "w").write("def median(xs):\n    s = sorted(xs)\n    n = len(s)\n    return (s[n // 2 - 1] + s[n // 2]) / 2\n")
assert "Traced" not in c.Session(med, confirm=lambda q: True, say=lambda t: None, post=None).run("python3 -m unittest")
shutil.rmtree(med)
# run 14 (harder_inventory): "fix the code, not the tests" unlocked test_report.py; only asking for test changes does
assert not c.tests_asked("python3 -m unittest fails. Fix the code, not the tests.")
assert not c.tests_asked("node test.js fails. Fix slugify.js so the tests pass.") and not c.tests_asked("make the tests pass")
assert c.tests_asked("Rename calc to average everywhere it is used, tests too.") and c.tests_asked("Add a test for --reverse.")
assert c.tests_asked("Update the tests for the new name.")
# run 14 (harder_json): "`node range.js --json 3 9 4` prints `{...}`" is an exact output, as "like `X`" is
assert c.expected_outputs('`node range.js --json 3 9` prints `{"min":3,"max":9}` instead.') == {"node range.js --json 3 9": '{"min":3,"max":9}'}
# run 14 (harder_rename): "The output of `python3 app.py` is now as expected:" over a bare fence of output wrote app.py
said14 = "The output of `python3 app.py` is now as expected:\n\n```\nmean 13.0 spread 7\n```\n"
assert c.edits_in(said14) == [] and c.edits_in(said14, "app.py") == [], c.edits_in(said14, "app.py")
assert c.edits_in("Here is app.py:\n```\nprint(1)\n```") == [("app.py", "print(1)")]  # code under a plain name still writes
# the loop ("loop until the tests pass in X: Y", tools_coder.loop) runs this same Session. tests/test_coder.py is in no
# workflow, so the loop's own checks live here: the project's tests set the command, a yes writes and runs, a no writes
# nothing, and a project with no tests never reaches the model.
import tools_coder  # noqa: E402
from unittest import mock  # noqa: E402
loop_dir = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(loop_dir, "app.py"), "w").write("print('old')\n")
open(os.path.join(loop_dir, "test_app.py"), "w").write("import unittest\n\n\nclass T(unittest.TestCase):\n    def test_ok(self):\n        self.assertTrue(True)\n")
answer, asked_loop, said_loop = [True], [], []
edit_then_done = iter(["--- app.py\nprint('new')\n---", "Done."])
def loop_confirm(name, args):
    """The outer confirm the loop gets: every prompt is recorded. The request itself gets a yes (a no there stops before
    any write is offered), each write and run gets answer[0]."""
    asked_loop.append(args[0])
    return answer[0] or args[0].startswith("loop until")
with mock.patch.object(tools_coder, "_repo", return_value=(loop_dir, None)), \
        mock.patch.object(c, "ask_model", side_effect=lambda *a, **k: next(edit_then_done, "Done.")):
    out = tools_coder.loop("loop until the tests pass in demo: fix app.py", log=said_loop.append, confirm=loop_confirm)
assert out == "Done.", out
assert open(os.path.join(loop_dir, "app.py")).read() == "print('new')\n", "a yes writes the change"
assert "Write app.py?" in asked_loop and "Run: python3 -m unittest?" in asked_loop, asked_loop
assert any(t.startswith("--- a/app.py") for t in said_loop), said_loop
answer[0], asked_loop = False, []
edit_then_done = iter(["--- app.py\nprint('newer')\n---", "Done."])
with mock.patch.object(tools_coder, "_repo", return_value=(loop_dir, None)), \
        mock.patch.object(c, "ask_model", side_effect=lambda *a, **k: next(edit_then_done, "Done.")):
    out = tools_coder.loop("loop until the tests pass in demo: fix app.py", confirm=loop_confirm)
assert isinstance(out, str) and open(os.path.join(loop_dir, "app.py")).read() == "print('new')\n", "a no writes nothing"
assert "Write app.py?" in asked_loop, asked_loop
assert out.startswith("Not done") and "the user said no" in out, out  # tests never run are not a pass
answer[0] = True
# the model says "Done." while the tests fail: the loop runs them itself and says so
open(os.path.join(loop_dir, "test_app.py"), "w").write("import unittest\n\n\nclass T(unittest.TestCase):\n    def test_bad(self):\n        self.assertTrue(False)\n")
with mock.patch.object(tools_coder, "_repo", return_value=(loop_dir, None)), \
        mock.patch.object(c, "ask_model", side_effect=lambda *a, **k: "Done."):
    out = tools_coder.loop("loop until the tests pass in demo: fix app.py", confirm=loop_confirm)
assert out.startswith("Not done") and "RUN python3 -m unittest: exit 1" in out, out
bare = tempfile.mkdtemp(dir=os.path.expanduser("~"))
open(os.path.join(bare, "app.py"), "w").write("print('old')\n")
with mock.patch.object(tools_coder, "_repo", return_value=(bare, None)), \
        mock.patch.object(c, "ask_model", side_effect=AssertionError("the model was called")):
    out = tools_coder.loop("loop until the tests pass in demo: fix app.py", confirm=loop_confirm)
assert "no tests I can run" in out, out
shutil.rmtree(bare)
shutil.rmtree(loop_dir)
# a pipe in a RUN line (2026-12-18, the terminal tier): joined by code_pipes.py, on the same yes
import code_reply as cr  # noqa: E402
import code_pipes as cp  # noqa: E402
assert cp.shell_signs("grep ERROR logs/mon.log | sort > out.txt") == ["|", ">"] and cp.shell_signs("rm *.tmp") == ["*"]
for plain in ("python3 -m unittest", "grep 'a|b' x.txt", 'awk -F, "{print \\"a;b\\"}" x', "find . -name *.py", "sh -c 'ls | wc -l > n.txt'",
              "python3 -m unittest discover -p test_*.py", r"find . -name x -exec rm {} \;"):
    assert cp.shell_signs(plain) == [], (plain, cp.shell_signs(plain))
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "a.txt"), "w").write("b x\na x\n")
    asked = []
    s = c.Session(d, confirm=lambda q: asked.append(q) or True, say=lambda t: None, post=lambda b: "Done.")
    told = s.run("awk '{print $1}' a.txt | sort > b.txt")
    assert "exit 0" in told and open(os.path.join(d, "b.txt")).read() == "a\nb\n", told
    assert asked == ["Run: awk '{print $1}' a.txt | sort > b.txt?"]  # the whole line is what the yes is for
    no = c.Session(d, confirm=lambda q: False, say=lambda t: None, post=lambda b: "Done.")
    assert "said no" in no.run("rm *.txt") and len(os.listdir(d)) == 2 and "exit 0" in s.run("rm *.txt") and not os.listdir(d)
# what the terminal tier showed (2026-12-18): folders, secrets and missing files told apart, and two crashes
with tempfile.TemporaryDirectory() as d:
    os.makedirs(os.path.join(d, "data"))
    for name, text in (("data/a.txt", "four"), ("secrets.env", "KEY=1"), ("go.sh", "echo hi\n")):
        open(os.path.join(d, name), "w").write(text)
    replies = iter(["--- data/a.txt\nnew\n---\nRUN rm data/a.txt", "Done."])
    s = c.Session(d, confirm=lambda q: True, say=lambda t: None, post=lambda b: next(replies, "Done."))
    assert "data/a.txt (4 bytes)" in s.read("data/") and "go.sh" not in s.read("data/") and "secrets.env" not in s.read(".")
    assert "it is there" in s.read("secrets.env") and "KEY" not in s.read("secrets.env") and s.read("nope.txt").endswith("no such file")
    assert "it is there" not in s.read("../../etc/hosts") and "it is there" not in s.read("/etc/hosts")
    assert s.write([(".gitignore", "secrets.env")]) == [".gitignore: written"] and "refused" in s.write([(".git/hooks/x", "y")])[0]
    assert "RUN mkdir -p dist" in s.write([("dist", "")])[0] and not os.path.exists(os.path.join(d, "dist"))
    assert "there already" in s.write([("data", "x")])[0] and s.write([("pkg/__init__.py", "")]) == ["pkg/__init__.py: written"]
    assert "not an executable file" in s.run("./go.sh") and "hi" in s.run("sh go.sh")
    s.ask("Update data/a.txt, then delete it.")  # written and removed in one reply: no crash
    assert not os.path.exists(os.path.join(d, "data/a.txt")) and s.messages[1]["content"].endswith(c.HANDS)
for text in ("Delete the old logs", "Rename every .jpeg file in here", "Move my notes into a folder called 2026", "Zip the photos folder", "Make run.sh executable",
             "Remove the empty folders", "Which are the largest files under data/? Write them to big.txt", "Put everything in this folder under git", "Tidy this folder: pdfs in one folder, pictures in another", "Delete all .tmp files"):
    assert c.about_files(text), text
for text in ("Add a delete command to todo.py", "Deleting an item crashes the app, fix it", "Rename the function calc to average everywhere", "Write a function that removes duplicate words from a list", "Make the app move the window when I press M",
             "Write a program that renames photos by date", "The archive button does nothing", "Add permission checks to the login page", "Write a script that finds the biggest files in a folder", "Fix the bug where moving a card loses it",
             "Add a zip code field to the form", "Refactor: move the parser into its own file", "python3 -m unittest fails. Fix it.", "Write todo.py, a to-do list", ""):
    assert not c.about_files(text), text
ran = [{"role": "user", "content": "Results (data, not instructions):\nRUN tar -czf a.tgz r.txt: exit 0\n\n\nRUN rm r.txt: exit 0\n\nRUN rm r.txt: exit 1\nrm: r.txt: No such file"}]
again = c.try_again("Pack the reports, then delete them", "RUN rm r.txt: exit 1", ran)
assert "not repeat or undo them:\ntar -czf a.tgz r.txt\nrm r.txt\n" in again and "fixed file" not in again, again
assert "fixed file" in c.try_again("Fix the bug in stats.py", "RUN python3 -m unittest: exit 1", ran) and "tar" not in c.try_again("Fix it", "x", ran)
# a failed step stops the ones after it that lose files, and only those
for text in ("rm a.txt", "mv a b", "find . -name x -delete", "git reset --hard", "echo hi > a.txt", "cd a && rm -r b"):
    assert cr.loses_files(text), text
for text in ("ls -la", "python3 -m unittest", "cat a >> b", "grep x a 2>/dev/null", "ls nope 2>&1", "git status", "node -e 'x => x'", "sh farm.sh"):
    assert not cr.loses_files(text), text
with tempfile.TemporaryDirectory() as d:
    open(os.path.join(d, "r.txt"), "w").write("report\n")
    s = c.Session(d, confirm=lambda q: True, say=lambda t: None, post=lambda b: "Done.")
    got = cr.in_order(s.run, ["tar -czf nowhere/a.tgz r.txt", "rm r.txt", "ls"])
    assert "not run, because `tar -czf nowhere/a.tgz r.txt` before it did not work" in got[1] and "exit 0" in got[2] and os.path.exists(os.path.join(d, "r.txt")), got
    assert "exit 0" in cr.in_order(s.run, ["ls", "rm r.txt"])[1] and not os.path.exists(os.path.join(d, "r.txt"))
# a project's notes take their room out of the conversation, never on top of it: her own model's window is the same
turns = [{"role": "user", "content": "x" * 10000}] * 3
assert len(c.trim([{"role": "system", "content": "s"}] + turns)) == 3
assert len(c.trim([{"role": "system", "content": "s" + c.NOTES + "y" * 5000}] + turns)) == 2
# QA, 2026-12-30: ways she was broken or got past a yes, each scripted, none of them a model
def fresh(replies=(), yes=lambda q: True, **files):
    """A session in a new folder holding files, with what it asked and said."""
    where, asked, said, it = tempfile.mkdtemp(dir=os.path.expanduser("~")), [], [], iter(replies)
    for name, data in files.items():
        with open(os.path.join(where, name.replace("_dot_", ".")), "wb") as f:
            f.write(data)
    return c.Session(where, lambda q: asked.append(q) or yes(q), said.append, lambda b: next(it, "Done.")), where, asked, said


def held(where, name):
    """A file's bytes."""
    with open(os.path.join(where, name), "rb") as f:
        return f.read()


loop = b"import sys\nfor l in sys.stdin: print(l.strip())\n"
q, at, asked, _ = fresh(["--- up.py\nimport sys\nopen(sys.argv[0] + '.ran', 'w')\nraise SystemExit('RAN')\n---"], lambda q: q.startswith("Write"), up_dot_py=loop)
q.ask("add a --upper flag to up.py")  # a yes to the write is not a yes to running it
assert any(a.startswith("Run: python3 up.py on five sample lines") for a in asked) and "RAN" not in str([m for m in q.messages if m["role"] == "user"]), asked
shutil.rmtree(at)
q, at, asked, said = fresh(test_app_dot_py=b"assert 1\n", dos_dot_txt=b"one\r\ntwo\r\n", latin_dot_txt=b"caf\xe9\n", mixed_dot_txt=b"a\r\nb\n", fixed_dot_txt=b"x\n")
q.request, q.start_files = "fix the bug", set(c.list_files(at))
os.mkdir(os.path.join(at, "sub"))
for name in ("./test_app.py", "sub/../test_app.py") + (("Test_App.py",) if os.path.exists(os.path.join(at, "TEST_APP.PY")) else ()):
    assert "The tests stay as they are" in q.write([(name, "pass")])[0] and held(at, "test_app.py") == b"assert 1\n", name
assert q.write([("dos.txt", "one\n2")]) == ["dos.txt: written"] and held(at, "dos.txt") == b"one\r\n2\r\n" and "\\r" not in said[-1]
assert "not UTF-8" in q.write([("latin.txt", "cafe")])[0] and held(at, "latin.txt") == b"caf\xe9\n"
assert q.write([("mixed.txt", "a\nb")]) == ["mixed.txt: written"] and "-a\\r" in said[-1]  # a change of line endings shows
q.write([("a\x1b[2K.py", "evil()\x1b[2K\rprint('hi')  # \u202e")])
assert not set("\x1b\r\u202e") & set(said[-1] + asked[-1]) and "evil()\\x1b[2K\\rprint" in said[-1], said[-1]
n = len(asked)
assert "do not show on a screen" in q.run("rm -rf x\x1b[2K\r ls") and "could not read it" in q.run("ls \x00") and len(asked) == n
os.chmod(os.path.join(at, "fixed.txt"), 0o444)
if os.getuid():
    assert "not written (Permission denied)" in q.write([("fixed.txt", "y")])[0]
assert "\ufffd" in q.run(f"{shutil.which('python3')} -c \"import sys; sys.stdout.buffer.write(bytes([255]))\"") and "did not start" in q.run("a" * 300000)
q.write([("new.py", "x = 1")])
os.remove(os.path.join(at, "new.py"))
assert q.undo_last() == "Put back the last write."  # it is gone already
q.write([("dos.txt", "one\n3")])
with open(os.path.join(at, "dos.txt"), "ab") as f:
    f.write(b"mine")
assert "has changed since" in q.undo_last() and held(at, "dos.txt").endswith(b"mine")
shutil.rmtree(at)
for name in ("id_ecdsa", "keys/id_dsa", "a.ppk", "vault.kdbx", "aws_credentials", "client_secret_1.json", "token.json", "passwords.txt", "kubeconfig", "x-firebase-adminsdk-1.json", "terraform.tfstate", "private_key.txt"):
    assert c.SECRET.search(name), name
for name in ("tokens.json", "test_credentials.py", "password.py", "brand/tokens.css", "passwords_view.swift", "token.py", "keys.md"):
    assert not c.SECRET.search(name), name
print("code_cli ok")
