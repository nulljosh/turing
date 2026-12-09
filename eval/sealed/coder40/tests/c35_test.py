import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
import copy
f = mod.spiral_order
assert f([[1, 2, 3], [4, 5, 6], [7, 8, 9]]) == [1, 2, 3, 6, 9, 8, 7, 4, 5]
assert f([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]) == [1, 2, 3, 4, 8, 12, 11, 10, 9, 5, 6, 7]
assert f([[1], [2], [3]]) == [1, 2, 3]
assert f([[1, 2, 3]]) == [1, 2, 3]
assert f([]) == [] and f([[]]) == [] and f([[], []]) == []
assert f([[1, 2], [3, 4], [5, 6]]) == [1, 2, 4, 6, 5, 3]
assert f([[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12], [13, 14, 15, 16]]) == [1, 2, 3, 4, 8, 12, 16, 15, 14, 13, 9, 5, 6, 7, 11, 10]
assert f([[7]]) == [7]
assert f([["a", "b"], ["d", "c"]]) == ["a", "b", "c", "d"]
assert raises(ValueError, f, [[1, 2], [3]])
assert raises(ValueError, f, [[1], [2, 3]])
m = [[1, 2], [3, 4]]
snap = copy.deepcopy(m)
f(m)
assert m == snap
big = [[r * 200 + c for c in range(200)] for r in range(300)]
out = f(big)
assert len(out) == 60000 and sorted(out) == list(range(60000))
assert out[:200] == list(range(200)) and out[200:499] == [r * 200 + 199 for r in range(1, 300)]
print("ok")
