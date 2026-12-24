"""Undo for files: "undo that" puts back the last thing she did to a file, the way /rewind does in a coding agent.

    undo that        undo the last move        what can you undo

Every file tool notes what it did in ~/.samantha/undo.jsonl (the last 50, paths only, on this computer): a move, a rename, a new
file, an edit with the words it replaced. undo_last() reverses the newest one, asking first, and only when nothing has touched the
file since: a file you changed yourself is left alone and she says so. New files go to the Trash, never a hard delete. Mail that was
sent, a note in Notes and a click are not files, so they are not here. Headless runs note nothing unless SAMANTHA_UNDO names a file.
"""
import json
import os
import re
import shutil
import time

KEEP = 50
MAX_TEXT = 400_000  # an edit to a bigger file is not kept, so it cannot be undone


def _path():
    """The journal file, or None in a headless run that did not name one."""
    if os.environ.get("SAMANTHA_UNDO"):
        return os.environ["SAMANTHA_UNDO"]
    return None if os.environ.get("SAMANTHA_HEADLESS") else os.path.expanduser("~/.samantha/undo.jsonl")


def _load():
    """Every step noted so far, oldest first. A line that does not parse is skipped."""
    out, path = [], _path()
    try:
        with open(path or os.devnull, encoding="utf-8") as f:
            for line in f:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    continue
    except OSError:
        pass
    return [s for s in out if isinstance(s, dict) and s.get("did") and s.get("path")]


def _store(steps):
    """Write the journal, readable by this user only: an edit's old words are in it."""
    path = _path()
    if not path:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        f.writelines(json.dumps(s) + "\n" for s in steps[-KEEP:])


def _stamp(path):
    """What a file looks like now, to tell later whether anyone touched it. A folder is judged by its own names."""
    try:
        s = os.stat(path)
        return [int(s.st_size), int(s.st_mtime * 1000)] if os.path.isfile(path) else sorted(os.listdir(path))[:200]
    except OSError:
        return None


def note(did, path, before=None):
    """Note one step after it worked: ("moved", now, was), ("made", path), ("edited", path, old text) or ("trashed", path).
    Never raises: a full disk must not turn a move that worked into an error."""
    if not _path() or (did == "edited" and len(before or "") > MAX_TEXT):
        return
    try:
        _store(_load() + [{"did": did, "path": path, "before": before, "stamp": _stamp(path), "at": int(time.time())}])
    except OSError:
        pass


def _short(path):
    """~/Desktop/x.txt for a path under home."""
    home = os.path.realpath(os.path.expanduser("~"))
    return "~" + path[len(home):] if path.startswith(home + os.sep) else path


def _said(step):
    """One step in plain words."""
    name = _short(step["path"])
    return {"moved": f"moved {_short(step.get('before') or '')} to {name}", "made": f"made {name}", "edited": f"edited {name}",
            "trashed": f"moved {name} to the Trash"}.get(step["did"], name)


def about():
    """What the next undo would put back and how long ago it was, shown with the question before it runs."""
    steps = _load()
    if not steps:
        return ""
    mins = max(0, int(time.time()) - int(steps[-1].get("at") or 0)) // 60
    ago = "just now" if mins < 2 else f"{mins} minutes ago" if mins < 120 else f"{mins // 60} hours ago" if mins < 2880 else f"{mins // 1440} days ago"
    return f"It would undo this: I {_said(steps[-1])}, {ago}."


def can_undo():
    """The last few things she did to files that "undo that" can put back, newest first."""
    steps = _load()
    return "\n".join(f"{i}. I {_said(s)}." for i, s in enumerate(reversed(steps[-5:]), 1)) or "Nothing to undo: I have not moved, made or edited a file."


def undo_last():
    """Put back the last thing she did to a file: a move or rename goes back, a new file goes to the Trash, an edit gets its old words again. Asks first."""
    steps = _load()
    if not steps:
        return "Nothing to undo: I have not moved, made or edited a file."
    step, path = steps[-1], steps[-1]["path"]
    if step["did"] == "trashed":
        _store(steps[:-1])
        return f"{os.path.basename(path)} is in the Trash. Open the Trash, right-click it and choose Put Back: only the Finder knows where it is kept."
    if not os.path.exists(path):
        _store(steps[:-1])
        return f"The last thing I did was that I {_said(step)}, and it is not there any more, so I left it. Say undo again for the one before."
    if _stamp(path) != step.get("stamp"):
        _store(steps[:-1])
        return f"{_short(path)} has changed since I touched it, so I left it alone. Say undo again for the one before."
    if step["did"] == "moved":
        back = step["before"]
        if os.path.exists(back):
            return f"Something else is at {_short(back)} now, so I cannot put it back there."
        os.makedirs(os.path.dirname(back), exist_ok=True)
        shutil.move(path, back)
        said = f"Put back: {_short(path)} is {_short(back)} again."
    elif step["did"] == "edited":
        with open(path, "w", encoding="utf-8") as f:
            f.write(step["before"] or "")
        said = f"Put back the old words in {_short(path)}."
    else:
        import tools
        said = tools.trash_file(path)
        if os.path.exists(path):
            return f"I could not move {_short(path)} to the Trash, so it is still there."
    _store(steps[:-1])
    return said


TOOLS = (undo_last, can_undo)
WRITES = {"undo_last"}
HIDDEN = {"undo_last", "can_undo"}
_I = re.I
ROUTES = (
    (re.compile(r"^undo(?: (?:it|that|this|the last (?:one|thing|step|move|rename|copy|edit|change|file)|what you (?:just )?did|your last (?:step|change|edit)))?$|^put (?:it|that) back(?: (?:where it was|how it was))?$", _I),
     "undo_last", lambda m: ""),
    (re.compile(r"^what can (?:you|i) undo$|^(?:show|list)(?: me)? (?:the )?undo (?:list|history)$", _I), "can_undo", lambda m: ""),
)
