"""Samantha's file tools. Reads: find a file by name (Spotlight), the newest downloads, how big a folder is.
Writes: download a web address, move, copy, rename, zip, unzip, trash (Finder's Trash, never a hard delete), each asking first.
Everything stays inside the home folder and skips hidden files, same rule as read_document. tests/test_files.py
runs the write half on scratch files in a temp home.
"""
import os
import re
import shutil
import subprocess
import time

import tools_undo

HOME = os.path.realpath(os.path.expanduser("~"))


_FOLDERS = ("Desktop", "Documents", "Downloads", "Pictures", "Music", "Movies", "Public")


def _plain(path):
    """A spoken place as a path: "the documents folder" and "my desktop" are ~/Documents and ~/Desktop, and a bare
    name ("notes.txt") lives under home, never under whatever folder the app happened to start in."""
    p = path.strip().strip("'\"")
    if not p or p.startswith(("~", "/")):
        return p
    p = re.sub(r"^(?:the|my)\s+", "", p, flags=re.I)
    p = re.sub(r"\s+(?:folder|directory|dir)$", "", p, flags=re.I).strip()
    head, _, rest = p.partition("/")
    for name in _FOLDERS:
        if head.lower() == name.lower():
            return "~/" + name + ("/" + rest if rest else "")
    return "~/" + p


def _home(path):
    """The real path of something inside the home folder, or None: outside it or hidden."""
    full = os.path.realpath(os.path.expanduser(_plain(path) or "~"))
    rel = os.path.relpath(full, HOME)
    if rel.startswith("..") or any(p.startswith(".") for p in rel.split(os.sep) if p != "."):
        return None
    return full


def _size(n):
    """1.2 MB, 340 KB, 12 bytes."""
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.1f} {unit}" if unit != "bytes" else f"{int(n)} bytes"
        n /= 1024


def find_file(name):
    """Find files in the home folder by name, with Spotlight. Up to ten, newest first; hidden folders are skipped."""
    name = name.strip().strip("'\"")
    if not name:
        return "Find what? Give me a file name, like report.pdf."
    if not shutil.which("mdfind"):
        return "Spotlight is not on this machine, so I cannot search for files here."
    try:
        out = subprocess.run(["mdfind", "-onlyin", HOME, "-name", name], capture_output=True, text=True, timeout=15).stdout
    except (OSError, subprocess.SubprocessError):
        return "Spotlight did not answer."
    # dependency copies and app support files are never the one you meant
    noise = re.compile(r"/(?:node_modules|Library|\.venv|venv|site-packages)/")
    hits = [p for p in out.splitlines() if _home(p) and os.path.isfile(p) and not noise.search(p)]
    if not hits:
        # ponytail: Spotlight lags a few seconds on a brand new file (dogfooded: "find b.txt" missed one made a moment
        # earlier), so walk the usual folders, three levels deep, before saying no. Full-disk walk if that ever misses.
        for top in ("Desktop", "Documents", "Downloads", "Pictures", "Movies", "Music"):
            root = os.path.join(HOME, top)
            for cur, dirs, files in os.walk(root):
                dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules" and cur.count(os.sep) - root.count(os.sep) < 2]
                hits += [os.path.join(cur, f) for f in files if f.lower() == name.lower()]
    if not hits:
        return f"No file named {name} in your home folder."
    hits.sort(key=lambda p: os.path.getmtime(p), reverse=True)
    shown = "\n".join(p.replace(HOME, "~", 1) for p in hits[:10])
    return shown + (f"\n...and {len(hits) - 10} more." if len(hits) > 10 else "")


def recent_downloads(count="5"):
    """The newest files in your Downloads folder, with size and age."""
    n = int(count) if str(count).strip().isdigit() else 5
    folder = os.path.join(HOME, "Downloads")
    if not os.path.isdir(folder):
        return "There is no Downloads folder here."
    files = [os.path.join(folder, f) for f in os.listdir(folder) if not f.startswith(".")]
    files = [f for f in files if os.path.isfile(f)]
    if not files:
        return "Downloads is empty."
    files.sort(key=os.path.getmtime, reverse=True)
    lines = []
    for f in files[:max(1, min(n, 20))]:
        age = time.time() - os.path.getmtime(f)
        when = "just now" if age < 3600 else (f"{int(age // 3600)} h ago" if age < 86400 else f"{int(age // 86400)} d ago")
        lines.append(f"{os.path.basename(f)}, {_size(os.path.getsize(f))}, {when}")
    return "\n".join(lines)


def folder_size(path):
    """How big a folder inside the home folder is, counting every file in it."""
    full = _home(path)
    if not full or not os.path.isdir(full):
        return f"No folder {path.strip()} I am allowed to read."
    total = 0
    for root, dirs, files in os.walk(full):
        dirs[:] = [d for d in dirs if not d.startswith(".")]
        for f in files:
            try:
                total += os.path.getsize(os.path.join(root, f))
            except OSError:
                pass
    return f"{full.replace(HOME, '~', 1)} is {_size(total)}."


HEADLESS = os.environ.get("SAMANTHA_HEADLESS") == "1"


def split_pair(request):
    """'src<TAB>dst' as (src, dst). Round eighteen: the picker sometimes skips the tab ("draft.md to the documents
    folder", "draft.md from downloads to documents") or splits on every word ("invoices<TAB>folder<TAB>to<TAB>backup");
    the first and last pieces, or the sentence's own "to"/"into", are the pair."""
    parts = [x.strip() for x in request.split("\t") if x.strip()]
    if len(parts) >= 2:
        return parts[0], parts[-1]
    m = re.match(r"(.+?)\s+from\s+.+?\s+(?:to|into)\s+(.+)$", request.strip(), re.I) or \
        re.match(r"(.+)\s+(?:over to|into|to)\s+(.+)$", request.strip(), re.I)
    return (m.group(1).strip(), m.group(2).strip()) if m else (request.strip(), "")


def _pair(request):
    """(source, destination) from 'src<TAB>dst', each a real path inside home, or (None, why)."""
    src, dst = split_pair(request)
    full = _home(src) if src.strip() else None
    if not full or not os.path.exists(full):
        return None, f"No file or folder {src.strip()} I am allowed to touch."
    target = _home(dst) if dst.strip() else None
    if not target:
        return None, f"I can only put things inside your home folder, not {dst.strip() or 'nowhere'}."
    return (full, target), None


def _short(path):
    """~/Desktop/x.txt for a path under home."""
    return path.replace(HOME, "~", 1)


def move_file(request):
    """Move a file or folder somewhere inside the home folder. Takes 'source<TAB>destination'; a folder destination keeps the name. Asks first."""
    pair, why = _pair(request)
    if why:
        return why
    src, dst = pair
    if os.path.isdir(dst):
        dst = os.path.join(dst, os.path.basename(src))
    if os.path.exists(dst):
        return f"{_short(dst)} is already there. Say where else, or rename it first."
    if not HEADLESS:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.move(src, dst)
        tools_undo.note("moved", dst, src)
    return f"Moved {_short(src)} to {_short(dst)}."


def copy_file(request):
    """Copy a file or folder somewhere inside the home folder. Takes 'source<TAB>destination'. Asks first."""
    pair, why = _pair(request)
    if why:
        return why
    src, dst = pair
    if os.path.isdir(dst):
        dst = os.path.join(dst, os.path.basename(src))
    if os.path.exists(dst):
        return f"{_short(dst)} is already there."
    if not HEADLESS:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        (shutil.copytree if os.path.isdir(src) else shutil.copy2)(src, dst)
        tools_undo.note("made", dst)
    return f"Copied {_short(src)} to {_short(dst)}."


def rename_file(request):
    """Rename a file or folder in place. Takes 'path<TAB>new name' (a name, not a path). Asks first."""
    src, _, name = request.partition("\t")
    name = name.strip().strip("'\"")
    if not name or os.sep in name or name.startswith("."):
        return f"{name or 'That'} is not a name I can use: one word or phrase, no slashes, not hidden."
    pair, why = _pair(src + "\t" + os.path.join(os.path.dirname(os.path.expanduser(src.strip())), name))
    if why:
        return why
    old, new = pair
    if os.path.exists(new):
        return f"There is already a {name} there."
    if not HEADLESS:
        os.rename(old, new)
        tools_undo.note("moved", new, old)
    return f"Renamed {_short(old)} to {name}."


def zip_file(path):
    """Zip a file or folder into a .zip next to it, inside the home folder. Asks first."""
    full = _home(path)
    if not full or not os.path.exists(full):
        return f"No file or folder {path.strip()} I am allowed to touch."
    out = full.rstrip(os.sep) + ".zip"
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if not HEADLESS:
        if os.path.isdir(full):
            shutil.make_archive(full.rstrip(os.sep), "zip", os.path.dirname(full), os.path.basename(full.rstrip(os.sep)))
        else:
            import zipfile
            with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
                z.write(full, os.path.basename(full))
        tools_undo.note("made", out)
    return f"Zipped to {_short(out)}."


def unzip_file(path):
    """Unzip a .zip inside the home folder into a folder of the same name next to it. Asks first."""
    full = _home(path)
    if not full or not os.path.isfile(full) or not full.lower().endswith(".zip"):
        return f"No zip file {path.strip()} I am allowed to open."
    out = full[:-4]
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if not HEADLESS:
        import zipfile
        with zipfile.ZipFile(full) as z:
            tops = {n.split("/", 1)[0] for n in z.namelist() if n.strip("/")}
        # a zip that wraps one folder of the same name (zip_file's own shape, Finder's too) unpacks beside itself, so
        # box.zip comes back as box/, not box/box/; anything else lands inside a folder of the zip's name
        shutil.unpack_archive(full, os.path.dirname(full) if tops == {os.path.basename(out)} else out, "zip")
        tools_undo.note("made", out)
    return f"Unzipped to {_short(out)}."


def trash_file(path):
    """Move a file or folder to the Trash (recoverable, never a hard delete), inside the home folder. Asks first."""
    full = _home(path)
    if not full or not os.path.exists(full):
        return f"No file or folder {path.strip()} I am allowed to touch."
    if full == HOME:
        return "Not your whole home folder."
    if not HEADLESS:
        script = 'on run argv\ntell application "Finder" to delete (POSIX file (item 1 of argv) as alias)\nend run'
        subprocess.run(["osascript", "-e", script, full], capture_output=True, text=True, timeout=30)
        tools_undo.note("trashed", full)
    return f"Moved {_short(full)} to the Trash."

_MAX_DOWNLOAD = 200 * 1024 * 1024


def _public_host(host):
    """True when every address the host resolves to is a public one: a download never reaches localhost or the home network."""
    import ipaddress
    import socket
    try:
        return all(ipaddress.ip_address(a[4][0]).is_global for a in socket.getaddrinfo(host, None))
    except (OSError, ValueError):
        return False


def _download_name(url):
    """A safe file name for a URL: the last path piece, letters digits dot dash underscore, never hidden, never empty."""
    from urllib.parse import urlparse, unquote
    base = os.path.basename(unquote(urlparse(url).path).rstrip("/"))
    base = re.sub(r"[^\w.\- ]", "_", base).strip().lstrip(".")
    return base[:120] or "download"


def public_opener():
    """A web opener that follows a redirect only to another public http or https host, never into the home network."""
    import urllib.request
    from urllib.parse import urlparse

    class _Hop(urllib.request.HTTPRedirectHandler):
        """Every redirect hop has to be a public https or http host too."""
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            """Refuse a redirect to a private host or another scheme."""
            n = urlparse(newurl)
            if n.scheme not in ("http", "https") or not n.hostname or not _public_host(n.hostname):
                raise OSError("redirected somewhere I will not go")
            return super().redirect_request(req, fp, code, msg, headers, newurl)
    return urllib.request.build_opener(_Hop)


def download_file(url):
    """Download a web address, named in your own words, into ~/Downloads. https or http only, public hosts only, 200 MB at most, never over an existing file. Asks first."""
    import urllib.request
    from urllib.parse import urlparse
    url = url.strip().strip("'\"")
    u = urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname:
        return "Give me a full web address that starts with https://."
    if not _public_host(u.hostname):
        return f"I only download from the public internet, not {u.hostname}."
    out = os.path.join(HOME, "Downloads", _download_name(url))
    if os.path.exists(out):
        return f"{_short(out)} already exists."
    if HEADLESS:
        return f"Downloaded to {_short(out)}."

    os.makedirs(os.path.dirname(out), exist_ok=True)
    part = out + ".part"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Samantha"})
        with public_opener().open(req, timeout=30) as r, open(part, "wb") as f:
            if int(r.headers.get("Content-Length") or 0) > _MAX_DOWNLOAD:
                raise OSError("too big")
            got = 0
            while True:
                chunk = r.read(1 << 16)
                if not chunk:
                    break
                got += len(chunk)
                if got > _MAX_DOWNLOAD:
                    raise OSError("too big")
                f.write(chunk)
        os.replace(part, out)
    except (OSError, ValueError) as e:
        if os.path.exists(part):
            os.remove(part)
        return f"I could not download that: {'it is over 200 MB' if str(e) == 'too big' else e}."
    return f"Downloaded {_size(got)} to {_short(out)}."


TOOLS = (find_file, recent_downloads, download_file, folder_size, move_file, copy_file, rename_file, zip_file, unzip_file, trash_file)

_I = re.I
# (pattern, tool name, what to hand it), same shape as tools_util.ROUTES. A file name is one word with an extension,
# so "find milk in document ~/a.pdf" and "find milk on my screen" stay with the document and screen tools.
ROUTES = (
    (re.compile(r"^(?:find|locate|where(?:'s| is)|search for)(?: the| my| a)?(?: file)?(?: called| named)? (\S+\.\w{1,5})$", _I), "find_file", lambda m: m.group(1)),
    (re.compile(r"^(?:what(?:'s| is) in |show(?: me)? |list )?(?:my )?(?:recent |latest |newest )?downloads$|^what did i (?:just )?download$", _I), "recent_downloads", lambda m: "5"),
    (re.compile(r"^download (?:the file (?:at|from) |this (?:file )?(?:from )?)?(https?://\S+)$", _I), "download_file", lambda m: m.group(1)),
    (re.compile(r"^(?:how big is|(?:what(?:'s| is) the )?size of|folder size (?:of|for)) (?:the |my )?(?:folder )?(\S+)$", _I), "folder_size", lambda m: m.group(1)),
    # the write half: every path is one word (~/Desktop/x.txt), so a sentence with spaces never becomes a file op
    (re.compile(r"^move (?:the )?(?:file |folder )?(\S+) (?:to|into) (?:the )?(?:folder )?(\S+)$", _I), "move_file", lambda m: m.group(1) + "\t" + m.group(2)),
    (re.compile(r"^copy (?:the )?(?:file |folder )?(\S+) (?:to|into) (?:the )?(?:folder )?(\S+)$", _I), "copy_file", lambda m: m.group(1) + "\t" + m.group(2)),
    (re.compile(r"^rename (?:the )?(?:file |folder )?(\S+) (?:to|as) (\S+)$", _I), "rename_file", lambda m: m.group(1) + "\t" + m.group(2)),
    (re.compile(r"^(?:zip|archive|compress(?! (?:the )?(?:file |folder )?\S+\.(?:mp4|mov|m4v|mkv|webm)$)) (?:the )?(?:file |folder )?(\S+)$", _I), "zip_file", lambda m: m.group(1)),
    (re.compile(r"^(?:unzip|extract|unarchive) (?:the )?(?:file |zip )?(\S+)$", _I), "unzip_file", lambda m: m.group(1)),
    (re.compile(r"^(?:trash|delete|remove|throw away|throw out) (?:the )?(?:file |folder )?(\S+)$", _I), "trash_file", lambda m: m.group(1)),
)


def demo():
    """Self-check: the pure parts, no Spotlight needed."""
    assert _size(12) == "12 bytes" and _size(2048) == "2.0 KB" and _size(3 * 1024 ** 3) == "3.0 GB"
    assert _home("~/.ssh/id_rsa") is None and _home("/etc/passwd") is None and _home("~/Documents") is not None
    assert _home("the documents folder") == os.path.join(HOME, "Documents") and _home("my desktop") == os.path.join(HOME, "Desktop")
    assert _home("notes.txt") == os.path.join(HOME, "notes.txt") and _home("../etc") is None and _home(".ssh") is None
    assert split_pair("a.txt\t~/documents") == ("a.txt", "~/documents") and split_pair("invoices\tfolder\tto\tbackup") == ("invoices", "backup")
    assert split_pair("resume.pdf to the documents folder") == ("resume.pdf", "the documents folder")
    assert split_pair("draft.md from Downloads to Documents") == ("draft.md", "Documents")
    assert "No folder" in folder_size("~/.ssh") and "No folder" in folder_size("/etc")
    for bad in ("~/.ssh/id_rsa\t~/Desktop", "/etc/passwd\t~/Desktop", "~/../../etc/passwd\t~/Desktop"):
        assert "allowed" in move_file(bad) and "allowed" in copy_file(bad), bad
    assert "inside your home" in move_file(os.path.expanduser("~") + "\t/tmp") and "Not your whole" in trash_file("~")
    assert "not a name" in rename_file("~/Desktop\t../evil") and "not a name" in rename_file("~/Desktop\t.hidden")
    assert "No zip" in unzip_file("~/Desktop") and "allowed" in trash_file("~/.ssh")
    assert all(f.__doc__ for f in TOOLS)
    print("tools_files ok")


if __name__ == "__main__":
    demo()
