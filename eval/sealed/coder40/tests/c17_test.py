import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.normalize_phone
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
for good in ["(604) 555-1234", "604.555.1234", "+1 604 555 1234", "1-604-555-1234", "6045551234", "16045551234", "+16045551234", " 604-555-1234 "]:
    assert f(good) == "+16045551234", good
assert f("(212) 867-5309") == "+12128675309"
for bad in ["555-1234", "(104) 555-1234", "(004) 555-1234", "604 055 1234", "604 155 1234", "604-555-12345",
            "604-555-123a", "+2 604 555 1234", "", "+1 (604) 555-1234 ext 5", "11 604 555 1234", "604/555/1234", "+44 20 7946 0958"]:
    assert raises(ValueError, f, bad), bad
assert f("212.867.5309") == "+12128675309"
assert f("1 (604) 555 1234") == "+16045551234"
assert raises(ValueError, f, "+1 104 555 1234")
print("ok")
