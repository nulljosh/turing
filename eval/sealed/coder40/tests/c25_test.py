import sys, signal, subprocess, tempfile, os, json
signal.alarm(15)
ans = os.path.abspath(sys.argv[1])
env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
with tempfile.TemporaryDirectory() as d:
    db = os.path.join(d, "store.json")
    def run(*args):
        p = subprocess.run([sys.executable, ans, db, *args], capture_output=True, timeout=4, cwd=d, env=env)
        return p.returncode, p.stdout.decode("utf-8")
    assert run("list") == (0, "")
    assert run("get", "nope")[0] == 1
    assert run("set", "b", "hello world")[0] == 0
    assert run("set", "a", "1")[0] == 0
    assert run("get", "b") == (0, "hello world\n")
    assert run("list") == (0, "a=1\nb=hello world\n")
    assert run("set", "a", "x=y")[0] == 0
    assert run("set", "c", "café ☕")[0] == 0
    assert run("get", "c") == (0, "café ☕\n")
    assert run("get", "a") == (0, "x=y\n")
    with open(db, encoding="utf-8") as fh:
        data = json.load(fh)
    assert data == {"a": "x=y", "b": "hello world", "c": "café ☕"}
    assert run("del", "a")[0] == 0
    assert run("get", "a")[0] == 1
    assert run("del", "a")[0] == 1
    assert run("bogus")[0] == 2
    assert run("set", "onlykey")[0] == 2
    assert run("list") == (0, "b=hello world\nc=caf\u00e9 \u2615\n")
print("ok")
