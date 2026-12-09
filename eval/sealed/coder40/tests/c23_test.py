import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.wrap_text
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
assert f("the quick brown fox jumps over the lazy dog", 10) == ["the quick", "brown fox", "jumps over", "the lazy", "dog"]
assert f("a supercalifragilistic b", 5) == ["a", "supercalifragilistic", "b"]
assert f("", 5) == []
assert f("  \n ", 3) == []
assert f("one\ntwo   three", 100) == ["one two three"]
assert f("ab cd", 5) == ["ab cd"]
assert f("ab cd", 4) == ["ab", "cd"]
assert f("a b c", 1) == ["a", "b", "c"]
assert f("  leading and trailing  ", 11) == ["leading and", "trailing"]
assert raises(ValueError, f, "x", 0)
assert raises(ValueError, f, "x", -3)
print("ok")
