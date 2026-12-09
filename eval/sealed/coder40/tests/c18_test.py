import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.parse_csv_records
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
text = 'name, age ,score\nAlice,30,88.5\n Bob , 25 ,\n\n"Smith, J",40,-1.25\n'
assert f(text) == [{"name": "Alice", "age": 30, "score": 88.5},
                   {"name": "Bob", "age": 25, "score": None},
                   {"name": "Smith, J", "age": 40, "score": -1.25}]
r = f(text)
assert type(r[0]["age"]) is int and type(r[0]["score"]) is float
assert f('q\n"He said ""hi"""\n') == [{"q": 'He said "hi"'}]
assert f('a,b\n"line1\nline2",2\n') == [{"a": "line1\nline2", "b": 2}]
assert f('a,b\r\n1,2\r\n') == [{"a": 1, "b": 2}]
assert f("a,b\n") == []
assert f("") == []
assert f("v\n1e5\n3.\n-0\nabc123\n.5\n") == [{"v": "1e5"}, {"v": "3."}, {"v": 0}, {"v": "abc123"}, {"v": ".5"}]
assert raises(ValueError, f, "a,b\n1,2,3\n")
assert raises(ValueError, f, "a,b\n1\n")
print("ok")
