"""Small things she keeps between runs, one JSON file each in ~/.samantha, readable by this user only: routines, scheduled asks,
watched pages, standing instructions. A test or an eval (SAMANTHA_HEADLESS=1) reads nothing and writes nothing unless SAMANTHA_KEEP
names a folder, so no run ever touches the real ones."""
import json
import os


def folder():
    """Where the files are, or None in a headless run that did not name a place."""
    if os.environ.get("SAMANTHA_KEEP"):
        return os.environ["SAMANTHA_KEEP"]
    return None if os.environ.get("SAMANTHA_HEADLESS") else os.path.expanduser("~/.samantha")


def load(name, empty):
    """What was kept under a name, or a copy of empty when there is nothing, or it does not read back as the same kind of thing."""
    try:
        with open(os.path.join(folder() or os.devnull, name + ".json"), encoding="utf-8") as f:
            got = json.load(f)
    except (OSError, ValueError):
        return type(empty)(empty)
    return got if isinstance(got, type(empty)) else type(empty)(empty)


def save(name, value):
    """Keep a value, written whole and then moved into place, so a crash half way never leaves half a file."""
    where = folder()
    if not where:
        return
    os.makedirs(where, exist_ok=True)
    path = os.path.join(where, name + ".json")
    with open(os.open(path + ".new", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        json.dump(value, f, indent=1, ensure_ascii=False)
    os.replace(path + ".new", path)
