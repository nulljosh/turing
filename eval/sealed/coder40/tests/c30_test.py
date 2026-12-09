import sys, signal, importlib.util, hmac, hashlib, secrets
signal.alarm(5)
calls = []
_orig = hmac.compare_digest
def _rec(a, b):
    calls.append(1)
    return _orig(a, b)
hmac.compare_digest = _rec
secrets.compare_digest = _rec
_s = importlib.util.spec_from_file_location("answer", sys.argv[1]); mod = importlib.util.module_from_spec(_s); _s.loader.exec_module(mod)
f = mod.verify_webhook
secret = b"whsec_test_123"
body = b'{"event":"paid","amount":1200}'
def sign(ts, b=body, key=secret):
    return "sha256=" + hmac.new(key, f"{ts}.".encode() + b, hashlib.sha256).hexdigest()
now = 1_700_000_000.0
ts = "1700000000"
sig = sign(ts)
assert f(secret, body, ts, sig, now) is True
assert calls, "must compare with hmac.compare_digest"
assert f(secret, body + b" ", ts, sig, now) is False
assert f(b"other", body, ts, sig, now) is False
old = str(int(now) - 301)
assert f(secret, body, old, sign(old), now) is False
ok_old = str(int(now) - 300)
assert f(secret, body, ok_old, sign(ok_old), now) is True
fut = str(int(now) + 301)
assert f(secret, body, fut, sign(fut), now) is False
assert f(secret, body, "1700000001", sig, now) is False
assert f(secret, body, ts, "sha1=" + sig[7:], now) is False
assert f(secret, body, ts, sig[7:], now) is False
assert f(secret, body, ts, "sha256=" + "zz" * 32, now) is False
assert f(secret, body, ts, sig[:-2], now) is False
assert f(secret, body, ts, sig + "00", now) is False
assert f(secret, body, "abc", sign("abc"), now) is False
assert f(secret, body, ts, None, now) is False
assert f(secret, body, None, sig, now) is False
assert f(secret, body, ts, "", now) is False
print("ok")
