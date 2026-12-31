"""Look across your files: what differs between two of them, which files in a folder are copies of each other, and
which ones mention some words.

    compare ~/a.txt and ~/b.txt               what changed between old.docx and new.docx
    find duplicates in my downloads           search my documents for passport

All of them only read. Nothing is moved, changed or deleted, and no model is used.
"""
import difflib
import filecmp
import hashlib
import os
import re

import tools_docs
from tools_files import _home, _short, _size

SHOWN = 20  # differing lines in one reply
GROUPS = 10  # sets of copies in one reply
MOST = 5000  # files looked at in one folder
_READ = 400_000  # how much of a plain text file tools_docs._doc_text reads
_DOC = r"(\"[^\"]+\.\w{1,10}\"|[^\s\"']+\.(?:md|markdown|txt|log|csv|tsv|json|xlsx|docx?|pptx|pdf|rtf|rtfd|html?|odt|webarchive|py|js|swift|sh))"
_CODE = (".py", ".js", ".swift", ".sh")  # plain text too, though the document reader does not list them
_TEXT = _CODE + (".md", ".txt", ".log", ".csv", ".tsv", ".json", ".xlsx", ".docx", ".doc", ".pptx", ".pdf", ".rtf", ".rtfd", ".html", ".htm", ".odt")
READ_MOST = 500  # files opened in one search: reading inside is far slower than comparing sizes
_I = re.I


def _lines(full):
    """(the lines of a file that have words on them, None), or (None, why not)."""
    if full.lower().endswith(_CODE):
        with open(full, errors="replace") as f:
            text = f.read(_READ)
    else:
        text, why = tools_docs._doc_text(full)
        if why:
            return None, why
    return [line.strip() for line in text.splitlines() if line.strip()], None


def compare_files(files):
    """Show the lines that differ between two files. Takes 'first<TAB>second'. Only reads."""
    names = [n.strip().strip('"') for n in files.split("\t") if n.strip()]
    if len(names) != 2:
        return "Name two files, like ~/a.txt and ~/b.txt."
    paths = []
    for name in names:
        full = _home(name)
        if not full or not os.path.isfile(full):
            return f"No file {name} I am allowed to read."
        paths.append(full)
    a, b = (_short(p) for p in paths)
    try:
        if filecmp.cmp(*paths, shallow=False):
            return f"{a} and {b} are exactly the same."
        read = [_lines(p) for p in paths]
        cut = any(os.path.getsize(p) > _READ for p in paths)
    except OSError:
        return "I could not read both of those files."
    for _, why in read:
        if why:
            return why
    old, new = read[0][0], read[1][0]
    note = "\nAt least one file is very long, so I may not have read all of it." if cut else ""
    changed = []
    for tag, i, j, k, m in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag != "equal":
            changed += [f"- {line[:200]}" for line in old[i:j]] + [f"+ {line[:200]}" for line in new[k:m]]
    if not changed:
        return f"{a} and {b} are not identical files, but I see no difference in their words." + note
    more = f"\n...and {len(changed) - SHOWN} more lines." if len(changed) > SHOWN else ""
    return f"- is only in {a}, + is only in {b}.\n" + "\n".join(changed[:SHOWN]) + more + note


def _digest(path):
    """A fingerprint of everything in a file."""
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def find_duplicates(folder):
    """List the files in a folder, and the folders inside it, that hold exactly the same thing. Only reads."""
    full = _home(folder)
    if not full or not os.path.isdir(full):
        return f"No folder {folder.strip()} I am allowed to read."
    by_size, seen, full_up = {}, 0, False
    for root, dirs, files in os.walk(full):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in ("Library", "node_modules", "venv", "site-packages"))
        for name in sorted(files):
            path = os.path.join(root, name)
            if name.startswith(".") or os.path.islink(path) or not os.path.isfile(path):
                continue
            if seen == MOST:
                full_up = True
                break
            seen += 1
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if size:  # empty files are all alike and not worth listing
                by_size.setdefault(size, []).append(path)
        if full_up:
            break
    groups, unread = [], 0
    for size, paths in by_size.items():
        if len(paths) < 2:
            continue
        same = {}
        for path in paths:
            try:
                same.setdefault(_digest(path), []).append(path)
            except OSError:
                unread += 1
        groups += [(size, g) for g in same.values() if len(g) > 1]
    note = f" I stopped after {MOST} files, so there may be more." if full_up else ""
    note += f" I could not read {unread} of them." if unread else ""
    if not groups:
        return f"No duplicates in {_short(full)}.{note}"
    groups.sort(key=lambda g: (-g[0] * (len(g[1]) - 1), g[1][0]))  # the most space first
    out = [f"{len(g)} copies, {_size(size)} each:\n" + "\n".join(f"  {_short(p)}" for p in g) for size, g in groups[:GROUPS]]
    if len(groups) > GROUPS:
        out.append(f"...and {len(groups) - GROUPS} more sets.")
    return "\n".join(out) + f"\nI changed nothing.{note}"


def search_files(request):
    """Find the files in a folder, and the folders inside it, that mention some words. Takes 'words<TAB>folder'. Only reads."""
    words, _, folder = request.partition("\t")
    words = words.strip().rstrip("?.!").strip().strip("\"'")
    full = _home(folder) if folder.strip() else None
    if not words:
        return "Search for what? Say: search my documents for passport."
    if not full or not os.path.isdir(full):
        return f"No folder {folder.strip()} I am allowed to read."
    want, found, seen, unread, full_up = words.lower(), [], 0, 0, False
    for root, dirs, files in os.walk(full):
        dirs[:] = sorted(d for d in dirs if not d.startswith(".") and d not in ("Library", "node_modules", "venv", "site-packages"))
        for name in sorted(files):
            path = os.path.join(root, name)
            if name.startswith(".") or not name.lower().endswith(_TEXT) or os.path.islink(path) or not os.path.isfile(path):
                continue
            if seen == READ_MOST:
                full_up = True
                break
            seen += 1
            try:
                lines, why = _lines(path)
            except OSError:
                lines, why = None, True
            if why:
                unread += 1
                continue
            hits = [line for line in lines if want in line.lower()]
            if hits:
                at = hits[0].lower().find(want)  # a long line is cut around the words, not before them
                found.append(f"{_short(path)}: {hits[0][max(0, at - 80):at + len(want) + 80]}")
        if full_up:
            break
    note = f" I stopped after {READ_MOST} files, so there may be more." if full_up else ""
    note += f" I could not read {unread} of them." if unread else ""
    if not found:
        return f'I found no mention of "{words}" in {_short(full)}.{note}'
    more = f"\n...and {len(found) - SHOWN} more files." if len(found) > SHOWN else ""
    return "\n".join(found[:SHOWN]) + more + (f"\n{note.strip()}" if note else "")


TOOLS = (compare_files, find_duplicates, search_files)
WRITES = set()
HIDDEN = {"compare_files", "find_duplicates", "search_files"}
# only named folders and ~ paths, so "search my notes for x" and a web search stay what they were
_WHERE = r"(\"[^\"]+\"|~(?:/\S*)?|downloads|documents|desktop)"
ROUTES = (
    (re.compile(rf"^(?:search|look)(?: inside| through| in)?(?: the| my)?(?: files (?:in|inside|under)(?: the| my)?)?(?: folder)? {_WHERE}(?: folder)? for (.+)$", _I), "search_files", lambda m: f"{m.group(2)}\t" + m.group(1).strip('"')),
    (re.compile(rf"^(?:which|find|show(?: me)?|list)(?: the| my| all)* files (?:in|inside|under)(?: the| my)?(?: folder)? {_WHERE}(?: folder)?(?: that)? (?:mentions?|contains?|says?) (.+)$", _I), "search_files", lambda m: f"{m.group(2)}\t" + m.group(1).strip('"')),
    (re.compile(rf"^(?:compare|diff)(?: the)?(?: files?| documents?)? {_DOC} (?:and|with|to|against) {_DOC}$", _I), "compare_files", lambda m: f"{m.group(1)}\t{m.group(2)}"),
    (re.compile(rf"^(?:what(?:'s| is| has)? )?(?:the difference|different|changed) between {_DOC} and {_DOC}$", _I), "compare_files", lambda m: f"{m.group(1)}\t{m.group(2)}"),
    (re.compile(r"^(?:find|show(?: me)?|list|check for|look for)(?: all)?(?: the| my| any)? duplicates?(?: files?)? (?:in|inside|under) (?:the |my )?(?:folder )?(\"[^\"]+\"|\S+)(?: folder)?$", _I), "find_duplicates", lambda m: m.group(1).strip('"')),
)
