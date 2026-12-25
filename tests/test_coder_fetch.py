"""app/coder_fetch.py with no network and no model: the base is fetched only where it could run, checked by size and
hash, started as its own process, and used with the adapter only once both are on disk."""
import hashlib
import io
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
work = tempfile.mkdtemp()
os.environ["SAMANTHA_MODELS"] = os.path.join(work, "models")
os.environ["SAMANTHA_CODER_LORA"] = os.path.join(work, "samantha-coder")
import coder_fetch as cf  # noqa: E402

GB = 1024 ** 3
big = lambda: 32 * GB  # noqa: E731
small = lambda: 8 * GB  # noqa: E731

# where it may fetch
assert cf.may_fetch(env={"SAMANTHA_HEADLESS": "1"}, memsize=big, free_disk=100 * GB, engine=True)[0] is False
assert cf.may_fetch(env={}, memsize=small, free_disk=100 * GB, engine=True)[0] is False  # an 8 GB Mac: never
assert cf.may_fetch(env={"SAMANTHA_ALLOW_LOCAL_MODEL": "1"}, memsize=small, free_disk=100 * GB, engine=True)[0] is True
assert cf.may_fetch(env={}, memsize=big, free_disk=2 * GB, engine=True)[0] is False  # no disk
assert cf.may_fetch(env={}, memsize=big, free_disk=100 * GB, engine=True) == (True, "ok")
assert cf.may_fetch(env={}, memsize=big, free_disk=100 * GB, engine=False)[0] is False  # nothing to run it with (Intel, Windows, Linux)


class Body(io.BytesIO):
    """A response body that works as a context manager, as urlopen's does."""

    def __enter__(self):
        """Itself."""
        return self

    def __exit__(self, *exc):
        """Close it."""
        self.close()


data = b"base" * 1000
good = hashlib.sha256(data).hexdigest()
dest = os.path.join(work, "base")
assert cf.fetch(dest, "u", len(data), good, opener=lambda url, timeout: Body(data)) == (True, "ok")
assert open(dest, "rb").read() == data and not os.path.exists(dest + ".part")
bad = os.path.join(work, "bad")
for size, sha in ((len(data), "0" * 64), (len(data) + 1, None)):  # a wrong hash or a wrong size is thrown away
    ok, why = cf.fetch(bad, "u", size, sha, opener=lambda url, timeout: Body(data))
    assert not ok and not os.path.exists(bad) and not os.path.exists(bad + ".part"), why


def broken(url, timeout):
    """A network that is down."""
    raise OSError("offline")


assert cf.fetch(bad, "u", len(data), good, opener=broken)[0] is False

# no adapter in the app: nothing at all, ever
spawned = []
spawn = lambda args, **kw: spawned.append(args)  # noqa: E731
assert cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB, engine=True) is None and not spawned
assert not cf.ready()

# with the adapter: the first need starts one background process and says so; the chat never waits
os.makedirs(cf.ADAPTER)
open(os.path.join(cf.ADAPTER, "adapters.safetensors"), "wb").write(b"lora")
for config, mine in (({}, False), ({"base": "microsoft/Phi-4-mini-instruct"}, False), ({"base": "Qwen/" + os.path.basename(cf.REPO).removesuffix("-4bit")}, True)):
    with open(os.path.join(cf.ADAPTER, "adapter_config.json"), "w") as f:
        json.dump(config, f)
    assert cf.have_adapter() is mine, config  # an adapter for another base is not hers to load
note = cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB, engine=True)
assert note and "background" in note and len(spawned) == 1 and spawned[0][-1] == "--fetch", (note, spawned)
assert cf.start(spawn=spawn, env={}, memsize=small, free_disk=100 * GB, engine=True) is None and len(spawned) == 1  # 8 GB: no fetch
open(cf.base_path() + ".lock", "w").write(str(os.getpid()))  # a fetch under way
assert "still downloading" in cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB, engine=True) and len(spawned) == 1
os.remove(cf.base_path() + ".lock")
assert not cf.ready() and cf.missing() == list(cf.FILES)  # no base yet: she answers with what she has

# a fetch cut short leaves what it finished, and the next one starts at the file it was on
os.makedirs(cf.base_path())
for name, size in cf.FILES.items():
    assert not cf.ready() and cf.missing()[0] == name
    with open(os.path.join(cf.base_path(), name), "wb") as f:
        f.truncate(size)  # sparse: no real 2.3 GB written
assert cf.ready() and list(cf.FILES)[-1] == "model.safetensors" and set(cf.SHA256) <= set(cf.FILES)
assert cf.start(spawn=spawn, env={}, memsize=big, free_disk=100 * GB, engine=True) is None and len(spawned) == 1
assert "base here" in cf.status()
print("coder_fetch ok")
