import sys, signal, importlib.util
signal.alarm(5)
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
MinStack = mod.MinStack
def raises(exc, fn, *a):
    try: fn(*a)
    except exc: return True
    except Exception: return False
    return False
s = MinStack()
assert len(s) == 0
for x in [5, 3, 3, 7, 1]:
    s.push(x)
assert len(s) == 5
assert s.get_min() == 1 and s.peek() == 1
assert s.pop() == 1
assert s.get_min() == 3
assert s.pop() == 7
assert s.get_min() == 3
assert s.pop() == 3
assert s.get_min() == 3
assert s.pop() == 3
assert s.get_min() == 5 and s.peek() == 5 and len(s) == 1
assert s.pop() == 5
assert raises(IndexError, s.pop)
assert raises(IndexError, s.peek)
assert raises(IndexError, s.get_min)
t, u = MinStack(), MinStack()
t.push(10)
assert len(u) == 0 and raises(IndexError, u.get_min)
t.push(-2); t.push(4)
assert t.get_min() == -2
big = MinStack()
for i in range(20000, 0, -1):
    big.push(i)
for i in range(1, 20001):
    assert big.get_min() == i
    big.pop()
print("ok")
