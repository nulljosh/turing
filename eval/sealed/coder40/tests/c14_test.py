import sys, signal, importlib.util
from datetime import date
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.days_until_birthday
b = date(1990, 5, 10)
assert f(b, date(2025, 5, 10)) == 0
assert f(b, date(2025, 5, 9)) == 1
assert f(b, date(2025, 5, 11)) == 364
leap = date(2000, 2, 29)
assert f(leap, date(2025, 2, 1)) == 27
assert f(leap, date(2025, 3, 1)) == 364
assert f(leap, date(2024, 2, 28)) == 1
assert f(leap, date(2023, 2, 28)) == 0
assert f(leap, date(2024, 2, 29)) == 0
assert f(leap, date(2024, 3, 1)) == 364
assert f(leap, date(2027, 3, 1)) == 365
nye = date(1999, 12, 31)
assert f(nye, date(2025, 12, 31)) == 0
assert f(nye, date(2026, 1, 1)) == 364
assert f(date(1985, 1, 1), date(2024, 12, 31)) == 1
assert f(date(1985, 3, 1), date(2024, 2, 28)) == 2
print("ok")
