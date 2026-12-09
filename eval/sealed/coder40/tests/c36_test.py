import sys, signal, subprocess, tempfile, os
signal.alarm(20)
ans = os.path.abspath(sys.argv[1])
env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
def run(args, data=b""):
    p = subprocess.run([sys.executable, ans, *args], input=data, capture_output=True, timeout=4, env=env)
    return p.returncode, p.stdout
with tempfile.TemporaryDirectory() as d:
    def mk(name, content):
        path = os.path.join(d, name)
        with open(path, "wb") as fh:
            fh.write(content)
        return path
    body = "".join(f"line{i}\n" for i in range(1, 16)).encode()
    fifteen = mk("f15.txt", body)
    assert run([fifteen]) == (0, "".join(f"line{i}\n" for i in range(6, 16)).encode())
    assert run(["-n", "3", fifteen]) == (0, b"line13\nline14\nline15\n")
    assert run(["-n", "0", fifteen]) == (0, b"")
    assert run(["-n", "100", fifteen]) == (0, body)
    assert run(["-n", "2"], b"a\nb\nc\n") == (0, b"b\nc\n")
    assert run([], b"only\n") == (0, b"only\n")
    nonl = mk("nonl.txt", b"x\ny\nz")
    assert run(["-n", "2", nonl]) == (0, b"y\nz")
    assert run(["-n", "1", mk("empty.txt", b"")]) == (0, b"")
    assert run(["-n", "2", mk("blank.txt", b"a\n\n\nb\n")]) == (0, b"\nb\n")
    assert run(["-n", "1", mk("u.txt", "é\n☕\n".encode())]) == (0, "☕\n".encode())
    code, out = run([os.path.join(d, "missing.txt")])
    assert code == 1 and out == b""
    for bad in (["-n", "abc", fifteen], ["-n", "-1", fifteen], ["-n"], [fifteen, nonl]):
        code, out = run(bad)
        assert code == 2 and out == b"", bad
print("ok")
