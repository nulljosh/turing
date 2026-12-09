"""app/code_cli.py with a fake model: reads, a diffed write on yes, a refused write, a run, /undo, and no path escapes."""
import json
import os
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
assert c.main([home + "/nope"]) == 1
print("code_cli ok")
