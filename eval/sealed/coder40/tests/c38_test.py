import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
import copy
f = mod.topo_sort
assert f({"b": ["a"], "c": ["b"], "a": []}) == ["a", "b", "c"]
assert f({"app": ["lib", "utils"], "lib": ["utils"], "utils": []}) == ["utils", "lib", "app"]
assert f({}) == []
assert f({"x": []}) == ["x"]
assert f({"z": [], "y": [], "x": []}) == ["x", "y", "z"]
assert f({"b": ["a"]}) == ["a", "b"]
assert f({"a": ["z"], "b": [], "z": []}) == ["b", "z", "a"]
assert f({"d": ["a"], "c": ["a"], "b": [], "a": []}) == ["a", "b", "c", "d"]
assert f({"b": ["a", "a"]}) == ["a", "b"]
assert f({"b": ("a",), "c": {"a", "b"}}) == ["a", "b", "c"]
g = {"web": ["api", "css"], "api": ["db"], "css": [], "db": []}
snap = copy.deepcopy(g)
assert f(g) == ["css", "db", "api", "web"]
assert g == snap
for cyc in [{"a": ["b"], "b": ["a"]}, {"a": ["a"]}, {"a": ["b"], "b": ["c"], "c": ["a"], "d": []}, {"x": [], "y": ["x", "y"]}]:
    assert raises(ValueError, f, cyc), cyc
names = ["n%05d" % i for i in range(3000)]
chain = {names[i]: [names[i - 1]] if i else [] for i in range(3000)}
assert f(chain) == names
rev = {names[i]: [names[i + 1]] if i < 2999 else [] for i in range(3000)}
assert f(rev) == names[::-1]
print("ok")
