import sys, signal, importlib.util, random
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.second_largest
d = [3, 1, 4, 1, 5]
assert f(d) == 4
assert d == [3, 1, 4, 1, 5]
assert f([5, 5, 5]) is None
assert f([]) is None
assert f([7]) is None
assert f([-1, -2]) == -2
assert f([2, 2, 1]) == 1
assert f([1.5, 2.5]) == 1.5
assert f([9, 9, 8, 8, 7]) == 8
rng = random.Random(7)
big = [rng.randint(-10**6, 10**6) for _ in range(5000)]
assert f(big) == sorted(set(big))[-2]
print("ok")
