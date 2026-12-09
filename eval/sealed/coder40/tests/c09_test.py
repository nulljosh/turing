import sys, signal, subprocess
signal.alarm(8)
ans = sys.argv[1]
def run(*args):
    p = subprocess.run([sys.executable, ans, *args], capture_output=True, text=True, timeout=4)
    return p.returncode, p.stdout.strip()
assert run("100", "C", "F") == (0, "212.00")
assert run("32", "f", "c") == (0, "0.00")
assert run("0", "K", "C") == (0, "-273.15")
assert run("-40", "C", "F") == (0, "-40.00")
assert run("300", "k", "F") == (0, "80.33")
assert run("10.5", "C", "C") == (0, "10.50")
for bad in (["abc", "C", "F"], ["10", "C", "X"], ["10", "C"], ["-1", "K", "C"], ["-300", "C", "F"]):
    code, out = run(*bad)
    assert code == 2, (bad, code)
    assert out == "", (bad, out)
print("ok")
