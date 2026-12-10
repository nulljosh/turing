"""app/coder_fetch.py with no network and no model: the base is fetched only where it could run, checked by size and
hash, started as its own process, and served with the adapter only once both are on disk."""
import hashlib
import io
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
work = tempfile.mkdtemp()
os.environ["SAMANTHA_MODELS"] = os.path.join(work, "models")
os.environ["SAMANTHA_CODER_LORA"] = os.path.join(work, "lora.gguf")
import coder_fetch as cf  # noqa: E402

GB = 1024 ** 3
big = lambda: 32 * GB  # noqa: E731
small = lambda: 8 * GB  # noqa: E731

# where it may fetch
assert cf.may_fetch(env={"SAMANTHA_HEADLESS": "1"}, memsize=big, free_disk=100 * GB)[0] is False
assert cf.may_fetch(env={}, memsize=small, free_disk=100 * GB)[0] is False  # an 8 GB Mac: never
assert cf.may_fetch(env={"SAMANTHA_ALLOW_LOCAL_MODEL": "1"}, memsize=small, free_disk=100 * GB)[0] is True
assert cf.may_fetch(env={}, memsize=big, free_disk=2 * GB)[0] is False  # no disk
assert cf.may_fetch(env={}, memsize=big, free_disk=100 * GB) == (True, "ok")


class Body(io.BytesIO):
    """A response body that works as a context manager, as urlopen's does."""

    def __enter__(self):
        """Itself."""
        return self

    def __exit__(self, *exc):
        """Close it."""
        self.close()


data = b"gguf" * 1000
good = hashlib.sha256(data).hexdigest()
dest = os.path.join(work, "base.gguf")
assert cf.fetch(dest, "u", good, len(data), opener=lambda url, timeout: Body(data)) == (True, "ok")
assert open(dest, "rb").read() == data and not os.path.exists(dest + ".part")
bad = os.path.join(work, "bad.gguf")
ok, why = cf.fetch(bad, "u", "0" * 64, len(data), opener=lambda url, timeout: Body(data))
assert not ok and not os.path.exists(bad) and not os.path.exists(bad + ".part"), why  # a wrong hash is thrown away


def broken(url, timeout):
    """A network that is down."""
    raise OSError("offline")


assert cf.fetch(bad, "u", good, len(data), opener=broken)[0] is False

# no adapter in the app: nothing at all, ever
spawned = []
spawn = lambda args, **kw: spawned.append(args)  # noqa: E731
assert cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB) is None and not spawned
assert cf.serve_args() is None

# with the adapter: the first need starts one background process and says so; the chat never waits
open(cf.ADAPTER, "wb").write(b"lora")
note = cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB)
assert note and "background" in note and len(spawned) == 1 and spawned[0][-1] == "--fetch", (note, spawned)
assert cf.start(spawn=spawn, env={}, memsize=small, free_disk=100 * GB) is None and len(spawned) == 1  # 8 GB: no fetch
open(cf.base_path() + ".lock", "w").write(str(os.getpid()))  # a fetch under way
assert "still downloading" in cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB) and len(spawned) == 1
os.remove(cf.base_path() + ".lock")
assert cf.serve_args() is None  # no base yet: she answers with what she has

# once the base is here at its full size, she serves base plus adapter
with open(cf.base_path(), "wb") as f:
    f.truncate(cf.BASE["bytes"])  # sparse: no real 2.5 GB written
assert cf.serve_args() == ["--model", cf.base_path(), "--lora_path", cf.ADAPTER]
assert cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB) is None and len(spawned) == 1
assert "base here" in cf.status()
print("coder_fetch ok")
