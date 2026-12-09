import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
from collections import OrderedDict
C = mod.LRUCache
c = C(2)
c.put("a", 1); c.put("b", 2)
assert c.get("a") == 1
c.put("c", 3)
assert c.get("b") is None
assert "b" not in c and "a" in c and "c" in c
assert len(c) == 2
c.put("a", 10)
assert len(c) == 2
c.put("d", 4)
assert c.get("c") is None and c.get("a") == 10 and c.get("d") == 4
assert c.get("zz", "dflt") == "dflt" and c.get("zz") is None
c2 = C(2)
c2.put("x", 1); c2.put("y", 2)
assert "x" in c2
c2.put("z", 3)
assert c2.get("x") is None and c2.get("y") == 2 and c2.get("z") == 3
c4 = C(2)
c4.put("p", 1); c4.put("q", 2); c4.get("p"); c4.put("r", 3)
assert "q" not in c4 and "p" in c4 and "r" in c4
c3 = C(1)
c3.put("k", None)
assert "k" in c3 and len(c3) == 1
c3.put("j", 0)
assert "k" not in c3 and c3.get("j") == 0 and len(c3) == 1
assert len(C(3)) == 0
assert raises(ValueError, C, 0) and raises(ValueError, C, -1)
c5, model = C(1000), OrderedDict()
for i in range(100000):
    k = i % 1500
    c5.put(k, i)
    model[k] = i; model.move_to_end(k)
    if len(model) > 1000: model.popitem(last=False)
    if i % 3 == 0:
        g = (i * 7) % 1500
        want = model.get(g)
        if g in model: model.move_to_end(g)
        assert c5.get(g) == want
assert len(c5) == 1000
assert {k for k in range(1500) if k in c5} == set(model)
print("ok")
