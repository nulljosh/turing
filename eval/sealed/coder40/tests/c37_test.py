import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
import math
f = mod.eval_expr
cases = {"1 + 2 * 3": 7, "(1 + 2) * 3": 9, "8 - 3 - 2": 3, "8 / 4 / 2": 1, "-3 + 5": 2,
         "-(2 + 3) * 2": -10, "2 * -3": -6, "--4": 4, "3.5 * 2": 7, "1 / 4": 0.25, "  42  ": 42,
         "((((7))))": 7, "10 - 2 * 3 + 4 / 2": 6, "7 / 2": 3.5, "2 * (3 + 4) * 5 - 1": 69,
         "+5 - +2": 3, "0.1 + 0.2": 0.3, "1-1": 0, "100/8*2": 25}
for expr, want in cases.items():
    got = f(expr)
    assert isinstance(got, (int, float)) and not isinstance(got, bool), (expr, got)
    assert math.isclose(got, want, rel_tol=1e-9, abs_tol=1e-9), (expr, got)
assert math.isclose(f("+".join(["1"] * 300)), 300)
for z in ["1 / 0", "1/(2-2)", "5 / (3 - 3) + 1"]:
    assert raises(ZeroDivisionError, f, z), z
for bad in ["", "   ", "1 +", "(1 + 2", "1 + 2)", "2 3", "abc", "len('abc')", "__import__('os').getcwd()",
            "2 ** 3", "1 +* 2", "()", "3 % 2", "1..2", ".", "2(3)", "1 = 1", "4 // 2", "* 2"]:
    assert raises(ValueError, f, bad), bad
assert math.isclose(f("(2)"), 2)
assert math.isclose(f("6/3"), 2)
assert raises(ValueError, f, ")(")
print("ok")
