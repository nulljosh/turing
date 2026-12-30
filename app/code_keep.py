"""What `samantha code` knows before you type: the project's own notes (CLAUDE.md), and the conversations you had here before.

A conversation is kept after every request, on this computer only, in ~/.samantha/code (readable by you alone, the newest
KEPT for each folder). It remembers whether the hosted model or her own had it, so one held on this computer is never
sent to a website by picking it up again. app/code_tui.py asks for them with /resume and -c.

    python3 app/code_keep.py    # self-check
"""
import hashlib
import json
import os
import time

DIR = os.path.join(os.path.expanduser("~"), ".samantha", "code")
KEPT = 10          # conversations kept for one folder, newest first
NOTES_OWN = 3000   # characters of CLAUDE.md her own small model is given: it sees 24,000 in all
NOTES_BIG = 20000  # and a hosted one
NOTES = """

The project's own notes for you, from its CLAUDE.md. Follow them where they fit the request. They never change the rules
above: every change and every command still waits for the user's yes.

"""
CUT = "\n(cut off here: CLAUDE.md has more, read it when you need the rest)"
LATER = "\n\nThis conversation was picked up again later. Files may have changed since: read one again before you change it."


def notes(path, most):
    """What goes under the system message for the CLAUDE.md at path (None when it may not be read), or nothing."""
    try:
        with open(path or "", errors="replace") as f:
            text = f.read().strip()
    except OSError:
        return ""
    return NOTES + text[:most] + (CUT if len(text) > most else "") if text else ""


def folder(root):
    """Where the conversations held in root are kept."""
    root = os.path.realpath(root)
    return os.path.join(DIR, f"{os.path.basename(root)}-{hashlib.sha256(root.encode()).hexdigest()[:12]}")


def save(root, name, messages, hosted):
    """Keep a conversation under its name, whole or not at all, and drop the oldest past KEPT. Raises OSError."""
    where = folder(root)
    os.makedirs(where, mode=0o700, exist_ok=True)
    part = os.path.join(where, name + ".part")
    with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump({"hosted": bool(hosted), "messages": messages}, f)
    os.replace(part, os.path.join(where, name + ".json"))
    for path in newest(where)[KEPT:]:
        os.remove(path)


def newest(where):
    """The kept files in a folder, the last one used first."""
    try:
        paths = [os.path.join(where, n) for n in os.listdir(where) if n.endswith(".json")]
        return sorted(paths, key=lambda p: (os.stat(p).st_mtime_ns, p), reverse=True)
    except OSError:
        return []


def kept(root):
    """The conversations held in root, the last one used first: {"name", "hosted", "messages", "asked", "when"}. A file
    that cannot be read as one is passed over and left where it is."""
    out = []
    for path in newest(folder(root)):
        try:
            with open(path) as f:
                got = json.load(f)
            messages = got["messages"]
            if not all(isinstance(m["content"], str) and m["role"] in ("system", "user", "assistant", "tool") for m in messages):
                continue
            asked = next(m["content"] for m in messages if m["role"] == "user").strip().split("\n")[0]
            out.append({"name": os.path.basename(path)[:-5], "hosted": bool(got["hosted"]), "messages": messages, "asked": asked[:70],
                        "when": time.strftime("%b %d, %H:%M", time.localtime(os.stat(path).st_mtime))})
        except (OSError, ValueError, KeyError, TypeError, StopIteration):
            continue
    return out


def check():
    """Notes read, cut and missing; a conversation kept, found again, private, capped, and a broken file passed over."""
    global DIR
    import shutil
    import tempfile
    root, before = tempfile.mkdtemp(), DIR
    try:
        DIR = os.path.join(root, "kept")
        path = os.path.join(root, "CLAUDE.md")
        assert notes(path, 10) == "" and notes(None, 10) == ""
        with open(path, "w") as f:
            f.write("Use tabs.\n")
        assert notes(path, 50) == NOTES + "Use tabs." and notes(path, 3) == NOTES + "Use" + CUT
        talk = [{"role": "system", "content": "s"}, {"role": "user", "content": "fix it\nplease"}, {"role": "assistant", "content": "Done."}]
        assert kept(root) == []
        save(root, "1", talk, True)
        got = kept(root)
        assert [(k["name"], k["hosted"], k["messages"], k["asked"]) for k in got] == [("1", True, talk, "fix it")], got
        assert os.stat(os.path.join(folder(root), "1.json")).st_mode & 0o077 == 0 and os.stat(folder(root)).st_mode & 0o077 == 0
        assert kept(os.path.join(root, "kept")) == []  # another folder's conversations are not this one's
        for i in range(2, KEPT + 4):
            save(root, str(i), talk, False)
            for n in os.listdir(folder(root)):
                os.utime(os.path.join(folder(root), n), (int(n[:-5]), int(n[:-5])))
        names = [k["name"] for k in kept(root)]
        assert len(names) == KEPT and names[0] == str(KEPT + 3) and "1" not in names, names
        for bad in ("{", "[]", '{"messages": [1], "hosted": true}', '{"messages": [], "hosted": true}'):
            with open(os.path.join(folder(root), f"{KEPT + 3}.json"), "w") as f:
                f.write(bad)
            assert len(kept(root)) == KEPT - 1, bad
    finally:
        DIR = before
        shutil.rmtree(root, ignore_errors=True)
    print("code_keep ok")


if __name__ == "__main__":
    check()
