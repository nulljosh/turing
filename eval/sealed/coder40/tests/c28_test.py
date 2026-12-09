import sys, signal, importlib.util, os, tempfile
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.safe_join
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
with tempfile.TemporaryDirectory() as d:
    base = os.path.join(d, "data")
    os.makedirs(os.path.join(base, "sub"))
    os.makedirs(os.path.join(d, "data2"))
    os.makedirs(os.path.join(d, "outside"))
    open(os.path.join(base, "sub", "file.txt"), "w").close()
    os.symlink(os.path.join(d, "outside"), os.path.join(base, "link"))
    rb = os.path.realpath(base)
    assert f(base, "sub/file.txt") == os.path.join(rb, "sub", "file.txt")
    assert f(base, "sub/../sub/file.txt") == os.path.join(rb, "sub", "file.txt")
    assert f(base + "/", "sub/file.txt") == os.path.join(rb, "sub", "file.txt")
    assert f(base, "new/file.txt") == os.path.join(rb, "new", "file.txt")
    assert f(base, ".") == rb
    for bad in ["../data2/secret", "../../etc/passwd", "/etc/passwd", "sub/../../x", "link/x", "link", "", "a\x00b", ".."]:
        assert raises(ValueError, f, base, bad), repr(bad)
print("ok")
