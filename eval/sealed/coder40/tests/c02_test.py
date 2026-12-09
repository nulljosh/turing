import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.chunk
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
data = [1, 2, 3, 4, 5]
assert f(data, 2) == [[1, 2], [3, 4], [5]]
assert data == [1, 2, 3, 4, 5]
assert f([], 3) == []
assert f([1, 2, 3], 3) == [[1, 2, 3]]
assert f([1, 2], 5) == [[1, 2]]
assert f(list("abcdef"), 1) == [["a"], ["b"], ["c"], ["d"], ["e"], ["f"]]
r = f([1, 2, 3, 4], 2)
assert all(type(c) is list for c in r)
assert raises(ValueError, f, [1, 2], 0)
assert raises(ValueError, f, [1, 2], -1)
assert f(list(range(10)), 4) == [[0, 1, 2, 3], [4, 5, 6, 7], [8, 9]]
print("ok")
