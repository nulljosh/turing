import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
import copy
f = mod.merge_intervals
assert f([[1, 3], [2, 6], [8, 10], [15, 18]]) == [[1, 6], [8, 10], [15, 18]]
assert f([[1, 4], [4, 5]]) == [[1, 5]]
assert f([]) == []
assert f([[5, 7]]) == [[5, 7]]
assert f([[8, 10], [1, 3], [2, 6]]) == [[1, 6], [8, 10]]
assert f([[1, 10], [2, 3], [4, 5]]) == [[1, 10]]
assert f([[1, 2], [3, 4]]) == [[1, 2], [3, 4]]
assert f([[-5, -1], [-2, 0]]) == [[-5, 0]]
assert f([[3, 3], [3, 3]]) == [[3, 3]]
r = f([(1, 2), (2, 3)])
assert r == [[1, 3]] and type(r[0]) is list
d = [[3, 4], [1, 2], [2, 2]]
snap = copy.deepcopy(d)
r = f(d)
assert r == [[1, 2], [3, 4]]
assert d == snap
r[0][1] = 99
r[1][0] = 99
assert d == snap
assert raises(ValueError, f, [[1, 2], [5, 1]])
assert f([[i, i + 2] for i in range(50000)]) == [[0, 50001]]
print("ok")
