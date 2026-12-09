import sys, signal, importlib.util, copy
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.deep_merge
a = {"x": 1, "cfg": {"host": "a", "port": 80, "tls": {"on": False}}, "only_a": {"k": [1, 2]}, "tags": [1, 2]}
b = {"y": 2, "cfg": {"port": 8080, "tls": {"cert": "c"}}, "tags": [3], "x": {"now": "dict"}}
sa, sb = copy.deepcopy(a), copy.deepcopy(b)
r = f(a, b)
assert r == {"x": {"now": "dict"}, "y": 2, "cfg": {"host": "a", "port": 8080, "tls": {"on": False, "cert": "c"}},
             "only_a": {"k": [1, 2]}, "tags": [3]}, r
assert a == sa and b == sb
r["only_a"]["k"].append(9)
r["cfg"]["tls"]["on"] = True
r["x"]["now"] = "changed"
assert a == sa and b == sb
assert f({}, {}) == {}
assert f({"a": {"b": 1}}, {"a": 5}) == {"a": 5}
assert f({"a": 5}, {"a": {"b": 1}}) == {"a": {"b": 1}}
assert f({"a": {"b": {"c": 1}}}, {}) == {"a": {"b": {"c": 1}}}
print("ok")
