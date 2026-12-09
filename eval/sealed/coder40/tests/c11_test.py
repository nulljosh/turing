import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.parse_duration
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
assert f("1h30m") == 5400
assert f("45s") == 45
assert f("2d 4h") == 187200
assert f("1h 2m 3s") == 3723
assert f("0s") == 0
assert f("  10m  ") == 600
assert f("1d2h3m4s") == 93784
assert f("100m") == 6000
for bad in ["", "   ", "10", "5x", "1m1h", "1h1h", "h", "-5s", "1.5h", "1h 30", "s5"]:
    assert raises(ValueError, f, bad), bad
print("ok")
