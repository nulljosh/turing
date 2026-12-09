import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
from datetime import datetime as D
f = mod.cron_matches
assert f("* * * * *", D(2024, 1, 1, 0, 0)) is True
assert f("30 9 * * *", D(2024, 5, 6, 9, 30)) is True
assert f("30 9 * * *", D(2024, 5, 6, 9, 30, 59)) is True
assert f("30 9 * * *", D(2024, 5, 6, 9, 31)) is False
assert f("*/15 * * * *", D(2024, 5, 6, 3, 45)) is True
assert f("*/15 * * * *", D(2024, 5, 6, 3, 50)) is False
assert f("0 9-17 * * 1-5", D(2024, 5, 6, 13, 0)) is True
assert f("0 9-17 * * 1-5", D(2024, 5, 11, 13, 0)) is False
assert f("0 9-17 * * 1-5", D(2024, 5, 6, 18, 0)) is False
assert f("0 12 * * 0", D(2024, 5, 5, 12, 0)) is True
assert f("0 12 * * 7", D(2024, 5, 5, 12, 0)) is True
assert f("0 12 * * 6", D(2024, 5, 5, 12, 0)) is False
assert f("5,10,15-20/2 * * * *", D(2024, 1, 1, 0, 17)) is True
assert f("5,10,15-20/2 * * * *", D(2024, 1, 1, 0, 18)) is False
assert f("5,10,15-20/2 * * * *", D(2024, 1, 1, 0, 10)) is True
assert f("0-30/10 * * * *", D(2024, 1, 1, 0, 30)) is True
assert f("0-30/10 * * * *", D(2024, 1, 1, 0, 40)) is False
assert f("0-30/10 * * * *", D(2024, 1, 1, 0, 5)) is False
assert f("* * * 2 *", D(2024, 2, 29, 8, 8)) is True
assert f("* * * 2 *", D(2024, 3, 1, 8, 8)) is False
assert f("0 0 13 * 5", D(2024, 5, 13, 0, 0)) is True
assert f("0 0 13 * 5", D(2024, 5, 10, 0, 0)) is True
assert f("0 0 13 * 5", D(2024, 5, 14, 0, 0)) is False
assert f("0 0 13 * *", D(2024, 5, 10, 0, 0)) is False
assert f("0 0 * * 5", D(2024, 5, 13, 0, 0)) is False
assert f("0 0 1,15 * 1", D(2024, 5, 15, 0, 0)) is True
assert f("0 0 1,15 * 1", D(2024, 5, 14, 0, 0)) is False
for bad in ["", "* * * *", "* * * * * *", "60 * * * *", "* 24 * * *", "* * 0 * *", "* * 32 * *", "* * * 13 *",
            "* * * 0 *", "* * * * 8", "5-1 * * * *", "*/0 * * * *", "a * * * *", "1,,2 * * * *", "-1 * * * *",
            "1- * * * *", "*/ * * * *", "MON * * * *"]:
    assert raises(ValueError, f, bad, D(2024, 1, 1, 0, 0)), bad
print("ok")
