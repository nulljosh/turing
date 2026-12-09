import sys, signal, importlib.util, datetime as dt
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.business_days
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
assert f("2024-01-01", "2024-01-08") == 5
assert f("2024-01-03", "2024-01-03") == 0
assert f("2024-01-06", "2024-01-08") == 0
assert f("2024-01-05", "2024-01-06") == 1
assert f("2024-01-01", "2024-01-08", ["2024-01-01"]) == 4
assert f("2024-01-01", "2024-01-08", ["2024-01-06"]) == 5
assert f("2024-01-01", "2024-01-08", ["2024-01-02", "2024-01-02"]) == 4
assert f("2024-01-01", "2024-01-08", ["2023-12-25"]) == 5
assert f("2024-02-26", "2024-03-04") == 5
assert raises(ValueError, f, "2024-01-08", "2024-01-01")
assert raises(ValueError, f, "2024-02-30", "2024-03-01")
assert raises(ValueError, f, "yesterday", "2024-03-01")
a, b = dt.date(2000, 1, 1), dt.date(2030, 1, 1)
expect = sum(1 for i in range((b - a).days) if (a + dt.timedelta(i)).weekday() < 5)
assert f("2000-01-01", "2030-01-01") == expect
print("ok")
