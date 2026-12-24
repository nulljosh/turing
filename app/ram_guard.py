"""The one place that decides whether a local model may load. Every path that starts or imports a model asks here first.

On 2026-12-08 an 8 GB Mac with a Fusion disk froze twice: a llama.cpp server took 2 GB of a machine that had little to
spare, and once a test run started it. So the rules are blunt, and a failure to measure always means no:

  1. Tests and headless runs (SAMANTHA_HEADLESS or SAMANTHA_NO_LLM) never load a model.
  2. A computer with a ~/.samantha/no-models file never loads one, whatever else is set.
  3. One model at a time: another server or training run already going means no.
  4. Under 16 GB of RAM only her small models (up to 1 GB) load on their own. A bigger one needs SAMANTHA_ALLOW_LOCAL_MODEL=1,
     set on purpose. Train on Kaggle, test locally only if you must.
  5. Always, it has to fit: the free memory must cover the model times 1.3 plus some left over for everything else, 1.5 GB on
     a 16 GB computer and a tenth of the memory on a small one. On a computer under 2 GB her smallest model (under 400 MB)
     needs only the 1.3: it is read in place from its file, the system may take those pages back at any moment, and
     eval/small.py measured it at full speed with nothing more.

    room_for(bytes, "her coder")   -> (ok, a sentence a person can read)
    require(bytes, "her eyes")     -> raises NoRoom with that sentence
    python3 app/ram_guard.py --gate BYTES|small|3b|whisper|train|vision [WHAT]   shell scripts: exit 1 with the sentence on a no
    python3 app/ram_guard.py --check               the self-test, nothing real is read

Standard library only, so a training script can use it before anything heavy is imported.
"""
import os
import re
import subprocess
import sys

GB = 1024 ** 3
BIG_MAC = 15 * GB      # a 16 GB computer: Windows and Linux report a little less than is in it. Under this, a model over EST_SMALL loads only on purpose
HEADROOM = 1.5 * GB    # always left over for the computer itself, or HEADROOM_SHARE of its memory when that is less
HEADROOM_SHARE = 0.1
FACTOR = 1.3           # a model takes more than its file: the context, the cache, the runtime
OPT_IN = "SAMANTHA_ALLOW_LOCAL_MODEL"
HERE = "this Mac" if sys.platform == "darwin" else "this computer"
# Conservative sizes for a load whose file or folder cannot be measured.
EST_SMALL = 1 * GB     # a 0.5B to 1.5B 4-bit model (her picker, her answer model)
TINY = 0.4 * GB        # her smallest picker, for a computer with 500 MB: what it holds for good is about 100 MB, the rest is its file
EST_3B = 3 * GB        # a 3B 4-bit model (her coder, the coder GGUF)
EST_WHISPER = 2 * GB   # Whisper large-v3-turbo
EST_TRAIN = 4 * GB     # a LoRA run: the hard ceiling run_lora_capped.py sets for MLX
EST_VISION = 5 * GB    # Qwen2.5-VL 3B 4-bit plus its image tower
# What counts as "a model is already running": (name, pattern for pgrep -f, case ignored). One model at a time.
RUNNING = (("llama_cpp.server", r"llama_cpp\.server"), ("llama-server", r"llama-server"), ("mlx_lm.server", r"mlx_lm\.server"),
           ("mlx_vlm", r"mlx_vlm"), ("ollama", r"ollama[ _]runner|ollama_llama_server"), ("omlx", r"omlx"),
           ("a training run", r"mlx_lm\.lora|run_lora_capped"))


class NoRoom(OSError):
    """A model was refused. str() is the plain sentence for the chat; being an OSError, every "the model is not here" handler already covers it."""


def gb(n):
    """Bytes as a short size a person reads: 2.1 GB, 8 GB."""
    return f"{n / GB:.1f}".rstrip("0").rstrip(".") + " GB"


def switched_off():
    """True when this computer has a no-models file. The person's real home counts too, so a changed HOME can't get around it."""
    homes = {os.path.expanduser("~")}
    try:
        import pwd
        homes.add(pwd.getpwuid(os.getuid()).pw_dir)
    except (ImportError, KeyError):  # Windows has no pwd; a container may have no such user
        pass
    return any(os.path.exists(os.path.join(h, ".samantha", "no-models")) for h in homes)


def _windows_memory():
    """(total, available) bytes on Windows."""
    import ctypes

    class Status(ctypes.Structure):
        """MEMORYSTATUSEX from the Windows headers."""
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("total", "available", "total_page", "available_page", "total_virtual", "available_virtual", "extended")]

    status = Status()
    status.length = ctypes.sizeof(status)
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
        raise OSError("GlobalMemoryStatusEx failed")
    return status.total, status.available


def cgroup_limits(root="/sys/fs/cgroup", own="/proc/self/cgroup"):
    """[(limit, still free)] for every Linux memory limit around this process: a container or a service may have far less than
    the computer does. Pages of files it has read count as free, because Linux drops them when asked. Empty with no limit."""
    try:
        path = re.search(r"^0::(/.*)$", open(own).read(), re.M).group(1).strip("/")
    except (OSError, AttributeError):
        return []
    found, parts = [], path.split("/") if path else []
    for n in range(len(parts), -1, -1):
        folder = os.path.join(root, *parts[:n])
        try:
            limit = int(open(os.path.join(folder, "memory.max")).read())  # "max" is no limit
            used = int(open(os.path.join(folder, "memory.current")).read())
            files = re.search(r"^inactive_file (\d+)$", open(os.path.join(folder, "memory.stat")).read(), re.M)
        except (OSError, ValueError):
            continue
        found.append((limit, max(1, limit - used + (int(files.group(1)) if files else 0))))
    return found


def read_memsize():
    """Total RAM in bytes, or a smaller limit this process lives in. None when it cannot be read."""
    try:
        if sys.platform == "darwin":
            out = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=5)
            n = int(out.stdout.strip()) if out.returncode == 0 else 0
        elif sys.platform.startswith("linux"):
            n = int(re.search(r"^MemTotal:\s+(\d+) kB", open("/proc/meminfo").read(), re.M).group(1)) * 1024
            n = min([n] + [limit for limit, _ in cgroup_limits()])
        elif sys.platform == "win32":
            n = _windows_memory()[0]
        else:
            return None
        return n if n > 0 else None
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        return None


def parse_vm_stat(text):
    """Available bytes from vm_stat's text: (free + inactive + speculative pages) * page size. None when any part is missing."""
    size = re.search(r"page size of (\d+) bytes", text)
    pages = {k: re.search(rf"^Pages {k}:\s+(\d+)\.", text, re.M) for k in ("free", "inactive", "speculative")}
    if not size or not all(pages.values()):
        return None
    return sum(int(m.group(1)) for m in pages.values()) * int(size.group(1))


def read_available():
    """Memory a new model could take right now, in bytes, or None when it cannot be read."""
    try:
        if sys.platform == "darwin":
            out = subprocess.run(["vm_stat"], capture_output=True, text=True, timeout=5)
            return parse_vm_stat(out.stdout) if out.returncode == 0 else None
        if sys.platform.startswith("linux"):
            free = int(re.search(r"^MemAvailable:\s+(\d+) kB", open("/proc/meminfo").read(), re.M).group(1)) * 1024
            return min([free] + [left for _, left in cgroup_limits()])
        if sys.platform == "win32":
            return _windows_memory()[1]
    except (OSError, ValueError, AttributeError, subprocess.SubprocessError):
        pass
    return None


def _command_lines():
    """[(pid, command line)] of every process on Linux (from /proc: a small system may have no pgrep) or Windows."""
    if sys.platform.startswith("linux"):
        rows = []
        for pid in filter(str.isdigit, os.listdir("/proc")):
            try:
                rows.append((pid, open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace").strip()))
            except OSError:  # it ended while we looked
                continue
        return rows
    ask = "Get-CimInstance Win32_Process | ForEach-Object { \"$($_.ProcessId) $($_.Name) $($_.CommandLine)\" }"
    out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ask], capture_output=True, text=True, errors="replace", timeout=30)
    if out.returncode != 0 or not out.stdout.strip():
        raise OSError("no process list")
    return [tuple(line.strip().partition(" ")[::2]) for line in out.stdout.splitlines() if line.strip()]


def running_in(rows):
    """The names in RUNNING that match a list of (pid, command line), without this process or the shell that asked."""
    found = []
    for pid, cmd in rows:
        name = next((n for n, pattern in RUNNING if re.search(pattern, cmd, re.I)), None)
        if name and pid != str(os.getpid()) and "Win32_Process" not in cmd and name not in found:
            found.append(name)
    return found


def read_running():
    """Names (see RUNNING) of the model servers and training runs going right now, or None when the process list cannot be read."""
    if sys.platform != "darwin":
        try:
            return running_in(_command_lines())
        except (OSError, subprocess.SubprocessError):
            return None
    try:
        out = subprocess.run(["pgrep", "-fil", "|".join(p for _, p in RUNNING)], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.SubprocessError):
        return None
    if out.returncode not in (0, 1):  # 1 is "nothing matched"; anything else is pgrep itself failing
        return None
    found = []
    for line in out.stdout.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if not pid or pid == str(os.getpid()):
            continue
        # a pgrep that lists only process names (Linux's -l) still matched the full command line, so the match itself counts
        name = next((n for n, pattern in RUNNING if re.search(pattern, cmd, re.I)), "another model process")
        if name not in found:
            found.append(name)
    return found


def file_bytes(path, default):
    """The size of a model file, or of every file under a model folder; `default` when it is missing, empty or unreadable."""
    total = 0
    try:
        if os.path.isdir(path):
            for d, _, names in os.walk(path):
                total += sum(os.path.getsize(os.path.join(d, n)) for n in names if os.path.isfile(os.path.join(d, n)))
        else:
            total = os.path.getsize(path)
    except OSError:
        total = 0
    return total or default


def _read(reader):
    """What a reader returns, or None when it fails in any way: an unreadable machine is a no, never a guess."""
    try:
        value = reader()
        return value if value is None or isinstance(value, (list, tuple)) or value > 0 else None
    except Exception:  # noqa: BLE001 - a broken reader must refuse, not crash the chat
        return None


def headroom(total):
    """What a model must leave for everything else on a computer with this much memory."""
    return min(HEADROOM, total * HEADROOM_SHARE)


def room_for(model_bytes, what="a model", *, memsize=None, available=None, running=None, env=None,
             headless_ok=False, opt_in=False, ignore=(), off=None):
    """(ok, reason): may a model of model_bytes load right now? `what` names it in the sentence ("her coder").

    memsize, available, running and off are readers (callables) a test swaps for fakes; env is the environment to read.
    headless_ok is for an eval or training script a person runs on purpose, which sets SAMANTHA_HEADLESS itself.
    opt_in is for a caller that already has the person's explicit yes (SAMANTHA_GGUF naming a model): it stands in for
    SAMANTHA_ALLOW_LOCAL_MODEL on the RAM rule only. ignore names servers in RUNNING that may stay up (a script that
    just unloaded oMLX and Ollama). Every failure to read a number is a refusal."""
    env = os.environ if env is None else env
    size = model_bytes if isinstance(model_bytes, (int, float)) and model_bytes > 0 else EST_3B
    label = f"{what} ({gb(size)})"
    if not headless_ok and (env.get("SAMANTHA_HEADLESS") or env.get("SAMANTHA_NO_LLM")):
        return False, f"Not loading {label}: this is a test or headless run, and those never load a model."
    if (off or switched_off)():
        return False, f"Not loading {label}: {HERE} is set to never load a model (the file .samantha/no-models in the home folder)."
    total = _read(memsize or read_memsize)
    if total is None:
        return False, f"Not loading {label}: I could not read how much memory {HERE} has, so I am not risking it."
    free = _read(available or read_available)
    have = f"{HERE} has {gb(total)}" + (f" and {gb(free)} free" if free is not None else "")
    if total < BIG_MAC and size > EST_SMALL and not (env.get(OPT_IN) == "1" or opt_in):
        return False, f"Not loading {label}: {have}. Set {OPT_IN}=1 to try anyway."
    busy = _read(running or read_running)
    if busy is None:
        return False, f"Not loading {label}: I could not check what else is running, so I am not risking it."
    busy = [b for b in busy if not any(i.strip().lower() in b.lower() for i in ignore if i.strip())]
    if busy:
        return False, f"Not loading {label}: {busy[0]} is already running, and only one model runs at a time. Quit it first."
    if free is None:
        return False, f"Not loading {label}: I could not read how much memory is free, so I am not risking it."
    need = size * FACTOR + (0 if size < TINY and total < 2 * GB else headroom(total))
    if free < need:
        return False, f"Not loading {label}: it needs about {gb(need)} free and {have}. Close something heavy and try again."
    return True, f"Room for {label}: {gb(free)} free, about {gb(need)} needed."


def require(model_bytes, what="a model", **kwargs):
    """room_for(), raising NoRoom with the reason on a no. Loaders call this just before they import or start anything heavy."""
    ok, why = room_for(model_bytes, what, **kwargs)
    if not ok:
        raise NoRoom(why)
    return why


def _check():
    """The self-test: every rule with fake readers and an empty environment. Nothing real is read, nothing is started."""
    def go(total, free, busy=(), env=None, size=int(2.1 * GB), **kw):
        """room_for with fakes."""
        kw = {"off": lambda: False, **kw}
        return room_for(size, "her coder", memsize=lambda: total, available=lambda: free, running=lambda: list(busy), env=env or {}, **kw)

    def boom():
        """A reader that cannot read."""
        raise OSError("no sysctl")

    ok, why = go(8 * GB, int(1.2 * GB))
    assert not ok and "8 GB" in why and "1.2 GB free" in why and OPT_IN in why, why
    assert go(8 * GB, 6 * GB, env={OPT_IN: "1"})[0]
    assert not go(8 * GB, 2 * GB, env={OPT_IN: "1"})[0]
    small = int(0.3 * GB)  # her picker, shrunk
    assert go(8 * GB, 3 * GB, size=small)[0] and go(GB, int(0.7 * GB), size=small)[0]
    assert not go(8 * GB, int(0.9 * GB), size=small)[0] and not go(GB, int(0.38 * GB), size=small)[0]
    assert go(GB, int(0.4 * GB), size=small)[0] and not go(2 * GB, int(0.5 * GB), size=small)[0], "the small reserve is for small computers"
    ok, why = go(32 * GB, 20 * GB, size=small, env={OPT_IN: "1"}, off=lambda: True)
    assert not ok and "no-models" in why, why
    assert go(32 * GB, 20 * GB)[0] and not go(32 * GB, 1 * GB)[0]
    assert go(int(15.6 * GB), 13 * GB)[0], "a 16 GB PC reports 15.6"
    ok, why = go(32 * GB, 20 * GB, busy=["llama-server"])
    assert not ok and "llama-server" in why, why
    assert go(32 * GB, 20 * GB, busy=["omlx"], ignore=("omlx",))[0]
    assert not go(32 * GB, 20 * GB, env={"SAMANTHA_HEADLESS": "1"})[0] and not go(32 * GB, 20 * GB, env={"SAMANTHA_NO_LLM": "1"})[0]
    assert go(32 * GB, 20 * GB, env={"SAMANTHA_HEADLESS": "1"}, headless_ok=True)[0]
    assert not room_for(1, memsize=lambda: None, available=lambda: 20 * GB, running=list, env={}, off=lambda: False)[0]
    assert not room_for(1, memsize=boom, available=lambda: 20 * GB, running=list, env={}, off=lambda: False)[0]
    assert not room_for(1, memsize=lambda: 32 * GB, available=boom, running=list, env={}, off=lambda: False)[0]
    assert not room_for(1, memsize=lambda: 32 * GB, available=lambda: 20 * GB, running=boom, env={}, off=lambda: False)[0]
    print("ram_guard ok")


SIZES = {"small": EST_SMALL, "3b": EST_3B, "whisper": EST_WHISPER, "train": EST_TRAIN, "vision": EST_VISION}  # --gate's size names


def main(argv=None):
    """--check runs the self-test; --gate BYTES|NAME [WHAT] [--ignore a,b] checks the real computer and exits 1 with the sentence on a no."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["--check"]:
        _check()
        return 0
    if argv[:1] == ["--gate"] and len(argv) >= 2 and (argv[1].isdigit() or argv[1] in SIZES):
        rest, ignore = argv[2:], ()
        if "--ignore" in rest:
            i = rest.index("--ignore")
            ignore = rest[i + 1].split(",") if i + 1 < len(rest) else ()
            del rest[i:i + 2]
        ok, why = room_for(SIZES.get(argv[1]) or int(argv[1]), " ".join(rest) or "a model", ignore=ignore)
        print(why, file=sys.stdout if ok else sys.stderr)
        return 0 if ok else 1
    print(__doc__.strip().splitlines()[0] + "\nusage: ram_guard.py --check | --gate BYTES|small|3b|whisper|train|vision [WHAT] [--ignore omlx,ollama]", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
