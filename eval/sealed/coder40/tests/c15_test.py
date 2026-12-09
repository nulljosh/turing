import sys, signal, importlib.util, copy
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.flatten
d = [1, [2, [3, [4]]], 5]
snap = copy.deepcopy(d)
assert f(d) == [1, 2, 3, 4, 5]
assert d == snap
assert f([]) == []
assert f([[], [[]]]) == []
assert f(["ab", ["cd"]]) == ["ab", "cd"]
assert f([b"xy", [b"z"]]) == [b"xy", b"z"]
assert f([(1, 2), [3, (4,)]]) == [1, 2, 3, 4]
assert f([{"a": 1}, [None, 0]]) == [{"a": 1}, None, 0]
assert f((1, (2, 3))) == [1, 2, 3]
deep = [7]
for _ in range(200):
    deep = [deep]
assert f(deep) == [7]
assert type(f((1,))) is list
print("ok")
