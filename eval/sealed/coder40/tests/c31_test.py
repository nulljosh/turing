import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.caesar_shift
assert f("abc", 1) == "bcd"
assert f("xyz", 3) == "abc"
assert f("Hello, World!", 13) == "Uryyb, Jbeyq!"
assert f("Uryyb, Jbeyq!", 13) == "Hello, World!"
assert f("abc", -1) == "zab"
assert f("abc", 27) == "bcd"
assert f("abc", -53) == "zab"
assert f("", 5) == ""
assert f("ZzAa 123", 1) == "AaBb 123"
assert f("café ñ", 1) == "dbgé ñ"
assert f("Mixed Case", 0) == "Mixed Case"
assert f("The quick brown fox", 26 * 4) == "The quick brown fox"
assert f("[a`z{]", 2) == "[c`b{]"
print("ok")
