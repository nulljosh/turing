import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.to_roman
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
cases = {1: "I", 4: "IV", 9: "IX", 14: "XIV", 40: "XL", 90: "XC", 400: "CD",
         1994: "MCMXCIV", 2024: "MMXXIV", 3999: "MMMCMXCIX", 444: "CDXLIV", 3888: "MMMDCCCLXXXVIII"}
for n, r in cases.items():
    assert f(n) == r, (n, f(n))
for bad in (0, 4000, -1):
    assert raises(ValueError, f, bad), bad
for bad in (3.0, True, "5", None):
    assert raises(TypeError, f, bad), bad
assert f(3) == "III"
assert f(8) == "VIII"
assert f(49) == "XLIX"
print("ok")
