"""Her coder in the download (11.0 bar 1): the app carries her adapter, and the base it sits on is fetched once, in the
background, the first time she needs it, never mid-chat.

The adapter is an MLX LoRA folder (models/samantha-coder, made by `training/local_round.py app`, put in the app by
gui/package.sh, never committed), and the base is an MLX model: mlx-lm is the one engine the download installs
(requirements.txt), so tools_llm._ask_own runs both in this process, with no server. The base is pinned to one Hugging
Face revision and checked by size, its weights by SHA-256 too, and saved in ~/Library/Application Support/Samantha/models.
A fetch runs as its own process, so a chat never waits on it; until it lands she answers with what this Mac already has.
Nothing is fetched where it could never run: not in a test or a headless run, not without mlx-lm (an Intel Mac, Windows,
Linux), not on a Mac under 16 GB of RAM without SAMANTHA_ALLOW_LOCAL_MODEL=1 (app/ram_guard.py's rule), and not without
the disk space. With no adapter in the app this module does nothing at all.

    python3 app/coder_fetch.py            # where things stand, one line
    python3 app/coder_fetch.py --fetch    # the background fetch itself (start() runs it)
"""
import hashlib
import importlib.util
import json
import os
import subprocess
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ram_guard  # noqa: E402

ROOT = os.path.dirname(HERE)
ADAPTER = os.environ.get("SAMANTHA_CODER_LORA") or os.path.join(ROOT, "models", "samantha-coder")
BASE = "Nanbeige/Nanbeige4.3-3B"  # the model her adapter is trained on (training/kaggle/track.py), by the name peft records
REPO, REVISION = "mlx-community/Nanbeige4.3-3B-oQ8e", "cd9625f370381244ce95937add04ee2fbd9d3290"  # Apache-2.0. 8 bits: the 4-bit builds lose to the GGUF her scores come from
FILES = {"config.json": 1037, "generation_config.json": 187, "tokenizer_config.json": 11033, "added_tokens.json": 174,
         "special_tokens_map.json": 623, "tokenizer.model": 2782298, "tokenizer.json": 18450979,
         "model.safetensors": 4430601434}  # bytes, the big one last
SHA256 = {"model.safetensors": "27d04b09e2d026d7c4446bf583714f3b9e68aec60bc6a66b3375cab3a3617ad3",
          "tokenizer.json": "1d858a0fc007f22af6ae18bfa1ae52d30e398aa9cd1ea06e7777176869346a3f",
          "tokenizer.model": "fb41d04798b714520a9b075727b0226538b7330254299062742c50ec8374bc36"}
SIZE = sum(FILES.values())
NEED = SIZE + 1024 ** 3  # memory to run her coder: the weights, and a gigabyte for what she holds while she reasons
THINK = 4096           # tokens this base may reason before it answers: 4096 for one that reasons first, 0 for one that answers at once
SPARE = 1024 ** 3      # disk left free after the base lands
BLOCK = 1024 * 1024


def models_dir():
    """Where the base is kept: the app's own models folder in Application Support (gui/launcher.sh's HF cache)."""
    return os.environ.get("SAMANTHA_MODELS") or os.path.expanduser("~/Library/Application Support/Samantha/models")


def base_path():
    """The base model's folder, whether or not it is there yet."""
    return os.path.join(models_dir(), os.path.basename(REPO))


def missing():
    """The base's files that are not here at their full size (each was checked before it got its name)."""
    at = lambda name: os.path.join(base_path(), name)  # noqa: E731
    return [n for n, size in FILES.items() if not (os.path.isfile(at(n)) and os.path.getsize(at(n)) == size)]


def have_adapter():
    """True when this app carries her adapter and it was made for REPO's model: over any other base it would answer nonsense."""
    try:
        with open(os.path.join(ADAPTER, "adapter_config.json")) as f:
            base = os.path.basename(json.load(f).get("base", ""))
    except (OSError, ValueError):
        return False
    return base == os.path.basename(BASE) and os.path.isfile(os.path.join(ADAPTER, "adapters.safetensors"))


def ready():
    """True when her adapter and the base it sits on are both on this Mac."""
    return have_adapter() and not missing()


def may_fetch(env=None, memsize=None, free_disk=None, engine=None):
    """(ok, reason): may the base be fetched on this Mac at all? Only where it could run, and only with the room."""
    env = os.environ if env is None else env
    if env.get("SAMANTHA_HEADLESS") or env.get("SAMANTHA_NO_LLM"):
        return False, "a test or headless run never fetches a model"
    if not (importlib.util.find_spec("mlx_lm") if engine is None else engine):
        return False, "this computer has no mlx-lm to run her coder with"
    total = memsize() if memsize else ram_guard.read_memsize()
    if not total or (total < ram_guard.BIG_MAC and env.get(ram_guard.OPT_IN) != "1"):
        return False, f"this Mac has {ram_guard.gb(total or 0)}, too little to run her coder"
    os.makedirs(models_dir(), exist_ok=True)
    disk = free_disk if free_disk is not None else _free_disk(models_dir())
    if disk < SIZE + SPARE:
        return False, f"her coder needs {ram_guard.gb(SIZE + SPARE)} of disk and {ram_guard.gb(disk)} is free"
    return True, "ok"


def _free_disk(path):
    """Free bytes on the disk holding path."""
    import shutil
    return shutil.disk_usage(path).free


def fetch(dest, url, size, sha256=None, opener=urllib.request.urlopen):
    """Download to dest.part, check its size and its SHA-256 when there is one, then give it its name. (ok, reason); a bad file is deleted."""
    part, digest, got = dest + ".part", hashlib.sha256(), 0
    try:
        with opener(url, timeout=60) as r, open(part, "wb") as f:
            for block in iter(lambda: r.read(BLOCK), b""):
                f.write(block)
                digest.update(block)
                got += len(block)
    except OSError as e:
        return False, f"the download stopped: {e}"
    if got != size or sha256 not in (None, digest.hexdigest()):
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
    if not have_adapter() or not missing():
        return None
    if fetching():
        return "My coder is still downloading in the background, so this answer comes from the model I already have."
    ok, why = may_fetch(**checks)
    if not ok:
        return None
    with open(os.path.join(models_dir(), "coder-fetch.log"), "ab") as log:  # may_fetch made the folder
        spawn([sys.executable, os.path.abspath(__file__), "--fetch"], stdout=log, stderr=log, stdin=subprocess.DEVNULL,
              start_new_session=True)
    return (f"I'm downloading my coder ({ram_guard.gb(SIZE)}) in the background, once. Until it lands, "
            "answers come from the model I already have.")


def run_fetch():
    """The fetch process: one at a time (a lock file holding its pid), then the download. Exit 0 when the base is here."""
    lock = base_path() + ".lock"
    if fetching(lock):
        return 0
    os.makedirs(base_path(), exist_ok=True)
    with open(lock, "w") as f:
        f.write(str(os.getpid()))
    try:
        for name in missing():  # one cut short yesterday picks up at the file it was on
            ok, why = fetch(os.path.join(base_path(), name), f"https://huggingface.co/{REPO}/resolve/{REVISION}/{name}", FILES[name], SHA256.get(name))
            print("coder base:", name, why, flush=True)
            if not ok:
                return 1
        return 0
    finally:
        os.remove(lock)


def status():
    """One line: adapter in the app or not, base here or not, a fetch running or not."""
    return (f"adapter {'in the app' if have_adapter() else 'not in this build'}, base "
            f"{'here' if not missing() else 'downloading' if fetching() else 'not here'} ({base_path()})")


if __name__ == "__main__":
    sys.exit(run_fetch() if "--fetch" in sys.argv else print(status()))
