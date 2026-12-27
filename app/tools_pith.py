"""Pith, Joshua's own compressor (github.com/nulljosh/pith): a file or a whole folder packed smaller than a zip, and back again.

    compress ~/book.txt with pith        pith ~/Photos        unpack ~/Photos.pith

She runs the `pith` command and lets it do the work: it checks its own checksum on the way out and writes nothing when a file is damaged. The
result lands beside the original, which stays, and never over something already there. Home folder only, same rule as tools_files.
tests/test_pith.py runs the real program when this computer has it.
"""
import os
import re
import shutil
import subprocess

import tools_files
import tools_undo
from tools_files import _home, _short, _size

_MISSING = "Pith isn't on this computer yet. It comes with: brew install nulljosh/tap/pith"
_PLACES = ("/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/.local/bin"))  # an app opened from the Dock has none of these on its PATH


def _exe():
    """The path to the pith command, or None."""
    return shutil.which("pith") or shutil.which("pith", path=os.pathsep.join(_PLACES))


def _bytes(full):
    """How big a file is, or everything in a folder."""
    if os.path.isfile(full):
        return os.path.getsize(full)
    return sum(os.lstat(os.path.join(root, f)).st_size for root, _, files in os.walk(full) for f in files)


def _pith(verb, full, out):
    """Run pith c or pith d. None when it worked, or a plain reason."""
    exe = _exe()
    if not exe:
        return _MISSING
    try:
        done = subprocess.run([exe, verb, full, out], capture_output=True, text=True, errors="replace", timeout=1800)
    except (OSError, subprocess.SubprocessError):
        return "Pith did not finish."
    if done.returncode != 0 or not os.path.exists(out):
        why = (done.stderr.strip().splitlines() or ["it did not say why"])[-1]
        return f"Pith could not do that: {why[:200]}"
    tools_undo.note("made", out)
    return None


def pith_file(path):
    """Compress a file or folder inside the home folder with Pith, into a .pith file beside it. Smaller than a zip. The original stays. Asks first."""
    full = _home(path.strip().strip('"'))
    if not full or not os.path.exists(full):
        return f"No file or folder {path.strip()} I am allowed to touch."
    if full == tools_files.HOME:
        return "Not your whole home folder. Name one folder in it."
    if full.lower().endswith(".pith"):
        return f"{_short(full)} is already packed with Pith."
    out = full.rstrip(os.sep) + ".pith"
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Packed into {_short(out)}."
    why = _pith("c", full, out)
    if why:
        return why
    was, now = _bytes(full), os.path.getsize(out)
    note = f"{was / now:.1f} times smaller" if was > now * 1.05 else "it was packed tight already, so there was little to save"
    return f"Packed into {_short(out)}: {_size(was)} down to {_size(now)}, {note}. The original is still there."


def unpith_file(path):
    """Unpack a .pith file inside the home folder, beside it: the file or the whole folder that went in. Asks first."""
    full = _home(path.strip().strip('"'))
    if not full or not os.path.isfile(full) or not full.lower().endswith(".pith"):
        return f"No .pith file {path.strip()} I am allowed to open."
    out = full[:-5]
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if tools_files.HEADLESS:
        return f"Unpacked to {_short(out)}."
    return _pith("d", full, out) or f"Unpacked to {_short(out)}, {_size(_bytes(out))}. Pith checked it against its checksum."


TOOLS = (pith_file, unpith_file)
WRITES = {"pith_file", "unpith_file"}
HIDDEN = {"pith_file", "unpith_file"}
_I = re.I
ROUTES = (
    (re.compile(r"^(?:compress|pack|shrink|squeeze|archive|zip)(?: up)? (?:the |my )?(?:file |folder )?(\"[^\"]+\"|\S+)(?: folder| file)? (?:with|using|into|in|to|as) (?:a )?\.?pith(?: file)?$", _I), "pith_file", lambda m: m.group(1).strip('"')),
    (re.compile(r"^pith (?:the |my )?(?:file |folder )?(\"[^\"]+\"|~/\S+|\S+\.\w{1,10})$", _I), "pith_file", lambda m: m.group(1).strip('"')),
    (re.compile(r"^(?:unpack|unpith|decompress|extract|unzip|unarchive) (?:the |my )?(?:file )?(\"[^\"]+\.pith\"|\S+\.pith)$", _I), "unpith_file", lambda m: m.group(1).strip('"')),
)
