import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.validate_signup
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
good = {"username": "jane_doe1", "email": "jane@example.com", "age": 30, "password": "correct horse 42"}
assert f(good) == []
assert f(dict(good, extra="ignored")) == []
def bad(field, value):
    return f(dict(good, **{field: value}))
for u in ["Jane", "ab", "a" * 21, "1abc", "jane doe", "jane\n", "jané", "_jane", 42, None]:
    assert bad("username", u) == ["username"], repr(u)
assert bad("username", "abc") == [] and bad("username", "a" * 20) == []
for e in ["jane@@example.com", "jane@example", "@example.com", "jane@.com", "jane@example..com",
          "ja ne@example.com", "jane@example.com ", "jane.example.com", "jane@example.", 7]:
    assert bad("email", e) == ["email"], repr(e)
for a in ["30", True, 12, 121, 30.0, None]:
    assert bad("age", a) == ["age"], repr(a)
assert bad("age", 13) == [] and bad("age", 120) == []
for p in ["short1", "abcdefghijklm", "123456789012", "my jane_doe1 pass 9", "JANE_DOE1xxxxx9", None]:
    assert bad("password", p) == ["password"], repr(p)
assert f({}) == ["age", "email", "password", "username"]
assert f({"username": "Bad Name", "email": "x", "age": 30, "password": "correct horse 42"}) == ["email", "username"]
assert raises(TypeError, f, None)
assert raises(TypeError, f, [("username", "jane")])
print("ok")
