import sys, signal, subprocess
signal.alarm(10)
ans = sys.argv[1]
def run(data, *args):
    p = subprocess.run([sys.executable, ans, *args], input=data, capture_output=True, text=True, timeout=4)
    return p.returncode, p.stdout.strip()
csv1 = "item,qty,price\na,2,1.5\nb,3,2.25\nc,,\n"
assert run(csv1, "qty") == (0, "5")
assert run(csv1, "price") == (0, "3.75")
assert run("x\n0.1\n0.2\n", "x") == (0, "0.30")
assert run("x,y\n2,a\n1.5,b\n", "x") == (0, "3.50")
assert run('name,amount\n"Smith, J",4\n"Doe, A", -10 \n', "amount") == (0, "-6")
assert run("item,qty\n", "qty") == (0, "0")
code, out = run(csv1, "missing")
assert code == 1 and out == ""
code, out = run("item,qty\na,two\n", "qty")
assert code == 1 and out == ""
print("ok")
