"""Her coder in the download (11.0 bar 1): the app carries her adapter, and the base it sits on is fetched once, in the
background, the first time she needs it, never mid-chat.

The adapter is a GGUF LoRA (models/samantha-coder-lora.gguf, put in the app by gui/package.sh, never committed). The
base is Qwen3-4B-Instruct-2507 at Q4_K_M, pinned to one Hugging Face revision and checked by size and SHA-256, saved in
~/Library/Application Support/Samantha/models. A fetch runs as its own process, so a chat never waits on it; until it
lands she answers with what this Mac already has. Nothing is fetched where it could never run: not in a test or a
headless run, not on a Mac under 16 GB of RAM without SAMANTHA_ALLOW_LOCAL_MODEL=1 (app/ram_guard.py's rule), and not
without the disk space. With no adapter in the app this module does nothing at all.

    python3 app/coder_fetch.py            # where things stand, one line
    python3 app/coder_fetch.py --fetch    # the background fetch itself (start() runs it)
"""
import hashlib
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ram_guard  # noqa: E402

ROOT = os.path.dirname(HERE)
ADAPTER = os.environ.get("SAMANTHA_CODER_LORA") or os.path.join(ROOT, "models", "samantha-coder-lora.gguf")
BASE = {"name": "Qwen3-4B-Instruct-2507-Q4_K_M.gguf", "bytes": 2497281120,
        "sha256": "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597",
        "url": "https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF/resolve/"
               "a06e946bb6b655725eafa393f4a9745d460374c9/Qwen3-4B-Instruct-2507-Q4_K_M.gguf"}
SPARE = 1024 ** 3      # disk left free after the base lands
BLOCK = 1024 * 1024


def models_dir():
    """Where the base is kept: the app's own models folder in Application Support (gui/launcher.sh's HF cache)."""
    return os.environ.get("SAMANTHA_MODELS") or os.path.expanduser("~/Library/Application Support/Samantha/models")


def base_path():
    """The base GGUF's path, whether or not it is there yet."""
    return os.path.join(models_dir(), BASE["name"])


def have_base(path=None):
    """True when the base is on disk at its full size (its hash was checked before it got its name)."""
    path = path or base_path()
    return os.path.isfile(path) and os.path.getsize(path) == BASE["bytes"]


def serve_args():
    """llama_cpp.server's model arguments for her own coder, or None when the app has no adapter or the base is not here."""
    if not os.path.isfile(ADAPTER) or not have_base():
        return None
    return ["--model", base_path(), "--lora_path", ADAPTER]


def may_fetch(env=None, memsize=None, free_disk=None):
    """(ok, reason): may the base be fetched on this Mac at all? Only where it could run, and only with the room."""
    env = os.environ if env is None else env
    if env.get("SAMANTHA_HEADLESS") or env.get("SAMANTHA_NO_LLM"):
        return False, "a test or headless run never fetches a model"
    total = memsize() if memsize else ram_guard.read_memsize()
    if not total or (total < ram_guard.BIG_MAC and env.get(ram_guard.OPT_IN) != "1"):
        return False, f"this Mac has {ram_guard.gb(total or 0)}, too little to run her coder"
    os.makedirs(models_dir(), exist_ok=True)
    disk = free_disk if free_disk is not None else _free_disk(models_dir())
    if disk < BASE["bytes"] + SPARE:
        return False, f"her coder needs {ram_guard.gb(BASE['bytes'] + SPARE)} of disk and {ram_guard.gb(disk)} is free"
    return True, "ok"


def _free_disk(path):
    """Free bytes on the disk holding path."""
    import shutil
    return shutil.disk_usage(path).free


def fetch(dest, url=None, sha256=None, size=None, opener=urllib.request.urlopen):
    """Download to dest.part, check size and SHA-256, then give it its name. (ok, reason); a bad file is deleted."""
    url, sha256, size = url or BASE["url"], sha256 or BASE["sha256"], size or BASE["bytes"]
    part, digest, got = dest + ".part", hashlib.sha256(), 0
    try:
        with opener(url, timeout=60) as r, open(part, "wb") as f:
            for block in iter(lambda: r.read(BLOCK), b""):
                f.write(block)
                digest.update(block)
                got += len(block)
    except OSError as e:
        return False, f"the download stopped: {e}"
    if got != size or digest.hexdigest() != sha256:
        os.remove(part)
        return False, f"the file came back wrong ({got} bytes), so it was thrown away"
    os.replace(part, dest)
    return True, "ok"


def _alive(pid):
    """True when a process with this pid is running."""
    try:
        os.kill(pid, 0)
        return True
    except (OSError, ValueError):
        return False


def fetching(lock=None):
    """True while a fetch process holds the lock."""
    lock = lock or base_path() + ".lock"
    try:
        return _alive(int(open(lock).read().strip() or 0))
    except (OSError, ValueError):
        return False


def start(spawn=subprocess.Popen, **checks):
    """The first time she needs her coder: when the app carries the adapter and the base is missing, start the fetch
    as its own process and return at once. A sentence for the chat when a fetch is under way, else None."""
    if not os.path.isfile(ADAPTER) or have_base():
        return None
    if fetching():
        return "My coder is still downloading in the background, so this answer comes from the model I already have."
    ok, why = may_fetch(**checks)
    if not ok:
        return None
    with open(os.path.join(models_dir(), "coder-fetch.log"), "ab") as log:  # may_fetch made the folder
        spawn([sys.executable, os.path.abspath(__file__), "--fetch"], stdout=log, stderr=log, stdin=subprocess.DEVNULL,
              start_new_session=True)
    return (f"I'm downloading my coder ({ram_guard.gb(BASE['bytes'])}) in the background, once. Until it lands, "
            "answers come from the model I already have.")


def run_fetch():
    """The fetch process: one at a time (a lock file holding its pid), then the download. Exit 0 when the base is here."""
    lock = base_path() + ".lock"
    if fetching(lock):
        return 0
    os.makedirs(models_dir(), exist_ok=True)
    with open(lock, "w") as f:
        f.write(str(os.getpid()))
    try:
        ok, why = fetch(base_path())
        print("coder base:", why, flush=True)
        return 0 if ok else 1
    finally:
        os.remove(lock)


def status():
    """One line: adapter in the app or not, base here or not, a fetch running or not."""
    return (f"adapter {'in the app' if os.path.isfile(ADAPTER) else 'not in this build'}, base "
            f"{'here' if have_base() else 'downloading' if fetching() else 'not here'} ({base_path()})")


if __name__ == "__main__":
    sys.exit(run_fetch() if "--fetch" in sys.argv else print(status()))
