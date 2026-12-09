import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.is_palindrome
assert f("A man, a plan, a canal: Panama") is True
assert f("race a car") is False
assert f("") is True
assert f("!!  ,") is True
assert f("No 'x' in Nixon") is True
assert f("ab") is False
assert f("12321") is True
assert f("123 21") is True
assert f("Abc") is False
assert f("Was it a car or a cat I saw?") is True
assert f("0P") is False
print("ok")
