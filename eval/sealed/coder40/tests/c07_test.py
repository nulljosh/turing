import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.word_count
r = f("Hello, hello world!")
assert isinstance(r, dict)
assert r == {"hello": 2, "world": 1}
assert f("") == {}
assert f("   ...  ,,, ") == {}
assert f("it's") == {"it": 1, "s": 1}
assert f("a1 A1 b-2") == {"a1": 2, "b": 1, "2": 1}
assert f("One\ntwo\tTHREE one") == {"one": 2, "two": 1, "three": 1}
assert f("x_y") == {"x": 1, "y": 1}
assert f("END.end;End") == {"end": 3}
print("ok")
