import sys, signal, subprocess, os
signal.alarm(8)
ans = sys.argv[1]
env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
def run(data):
    p = subprocess.run([sys.executable, ans], input=data.encode("utf-8"), capture_output=True, timeout=4, env=env)
    assert p.returncode == 0, p.stderr
    return p.stdout.decode("utf-8").strip()
assert run("hello world\n") == "1 2 12"
assert run("") == "0 0 0"
assert run("no newline") == "0 2 10"
assert run("a\nb\nc\n") == "3 3 6"
assert run("  spaced   out  \n\n") == "2 2 18"
assert run("héllo wörld\n") == "1 2 12"
assert run("tab\tsep\twords") == "0 3 13"
print("ok")
