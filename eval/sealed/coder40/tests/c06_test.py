import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.rle_encode
assert f("aaabccdddd") == "a3bc2d4"
assert f("") == ""
assert f("a") == "a"
assert f("a" * 12) == "a12"
assert f("abc") == "abc"
assert f("aAAa") == "aA2a"
assert f("  ") == " 2"
assert f("aabbaa") == "a2b2a2"
assert f("zzzzzzzzzzy") == "z10y"
print("ok")
