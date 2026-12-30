"""How `samantha code` starts a program and shows text it did not write, without either one hurting the person at the keyboard.

seen() draws what a terminal would obey (an escape, a carriage return) or hide (a right-to-left override), so the line you
say yes to is the line that runs. run_program() keeps the end of what a program prints, however much that is, and leaves
nothing of it running. box() is for code nobody has read yet (a fix she is trying out, a script for your CSV): on a Mac the
system itself keeps it off the network, out of your home folder and away from other programs. Elsewhere there is no such box.

    python3 app/code_run.py          # self-check
    python3 app/code_run.py find     # one search, its pattern and files as JSON on standard input
"""
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time

FRESH = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")  # no .pyc: a file rewritten in the same second at the same size ran stale
KEEP = 200_000   # bytes of a program's output kept, the newest; `yes` prints gigabytes
AFTER = 0.5      # seconds a finished program's last words get to arrive when something it started still holds the line
# what a terminal obeys or does not show: control characters but tab and newline, direction overrides, invisible spaces and tags
ODD = re.compile("[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f\u2028-\u202e\u2060\u2066-\u2069\ufeff\U000e0000-\U000e007f\ud800-\udfff]")
MAC = sys.platform == "darwin"


def seen(text):
    """text with every character that could hide or change what is on the screen written out, as \\x1b or \\u202e."""
    return ODD.sub(lambda m: m[0].encode("unicode_escape", "surrogatepass").decode(), text)


def box(argv, folder, local=False):
    """argv, run so that it can write only in folder, read nothing of yours outside it, and reach no network (this computer
    itself with local, for tests that start a server). Off a Mac it is argv as it was."""
    if not MAC:
        return argv
    home, folder = os.path.realpath(os.path.expanduser("~")), os.path.realpath(folder)
    tools = [os.path.join(home, d) for d in (".local", ".rbenv", ".pyenv", ".nvm", ".bun", ".cargo", ".rustup")] + [sys.prefix, sys.base_prefix]

    def under(*paths):
        """These folders, as the profile language writes them."""
        return " ".join(f"(subpath {json.dumps(p, ensure_ascii=False)})" for p in paths)
    rules = ("(version 1)(allow default)(deny network*)" + ('(allow network* (local ip "localhost:*") (remote ip "localhost:*"))' if local else "")
             # no talking to other programs: `open` and AppleScript would do its reaching out for it
             + '(deny mach-lookup)(allow mach-lookup (global-name "com.apple.system.opendirectoryd.libinfo"))(deny appleevent-send)'
             + "(deny signal)(allow signal (target same-sandbox))"
             + f'(deny file-write*)(allow file-write* {under(folder)} (literal "/dev/null"))'
             + f"(deny file-read* {under(home)})(allow file-read-metadata)(allow file-read* {under(folder, *tools)})")
    return ["/usr/bin/sandbox-exec", "-p", rules, "/usr/bin/env", f"TMPDIR={folder}", f"HOME={folder}", *argv]


def bare_env():
    """The few settings a program needs, without the keys and tokens a shell exports."""
    return {**{k: v for k, v in os.environ.items() if k in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT", "TERM")}, "PYTHONDONTWRITEBYTECODE": "1"}


def run_program(argv, cwd, seconds, feed="", env=None, first=None):
    """(exit code, output, errors) of one program: the end of each, KEEP bytes at most, whatever bytes they are. The code is
    None when the time ran out. It has no keyboard, and what it started ends with it. first runs in the new process before
    the program does. OSError or ValueError when it cannot start."""
    p = subprocess.Popen(argv, cwd=cwd, env=env or FRESH, stdin=subprocess.PIPE if feed else subprocess.DEVNULL,
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True, preexec_fn=first)
    kept = [bytearray(), bytearray()]

    def read(pipe, into):
        """Take what comes, keep the end."""
        try:
            while piece := os.read(pipe.fileno(), 65536):
                into += piece
                del into[:-KEEP]
        except (OSError, ValueError):
            pass
    readers = [threading.Thread(target=read, args=x, daemon=True) for x in zip((p.stdout, p.stderr), kept)]
    for r in readers:
        r.start()
    try:
        if feed:
            try:
                p.stdin.write(feed.encode())
                p.stdin.close()
            except OSError:
                pass  # it ended without reading
        try:
            code = p.wait(seconds)
            until = time.time() + AFTER
            for r in readers:
                r.join(max(0, until - time.time()))
        except subprocess.TimeoutExpired:
            code = None
    finally:  # also at Ctrl-C: everything it started goes with it
        end_group(p)
    for r in readers:
        r.join(AFTER)
    return (code, *(bytes(k).decode("utf-8", "replace").replace("\r\n", "\n").replace("\r", "\n") for k in kept))


def end_group(p):
    """Stop a program and whatever it left running."""
    try:
        os.killpg(p.pid, signal.SIGKILL) if hasattr(os, "killpg") else p.kill()
    except OSError:
        pass  # nothing is left
    p.wait()


def put(path, new, was):
    """Write bytes to a file. When that fails part way (a full disk) what it held goes back, and the error goes on."""
    with open(path, "wb") as f:
        try:
            f.write(new)
            f.flush()
        except OSError:
            f.seek(0)
            f.truncate()
            f.write(was or b"")
            raise


def find(pattern, files, most, big, seconds):
    """Lines matching a regular expression in files ([name, path] each), as name:line: text, most at most. A pattern can take
    for ever on one short line, so another process does the looking and is stopped when the time is up."""
    ask = json.dumps({"pattern": pattern, "files": files, "most": most, "big": big})
    code, out, _ = run_program([sys.executable, os.path.abspath(__file__), "find"], None, seconds, ask)
    hits = out.split("\n")[:-1]  # the last line is whole only when its newline came
    return hits + ([] if code == 0 else ["(stopped early: narrow the search, or use a simpler pattern)"])


def find_here(ask):
    """The looking itself, printed line by line so that what was found before a stop is kept."""
    try:
        wanted = re.compile(ask["pattern"])
    except (re.error, OverflowError, RecursionError):
        wanted = re.compile(re.escape(ask["pattern"]))
    left = ask["most"]
    for name, path in ask["files"]:
        try:
            if os.path.getsize(path) > ask["big"]:
                continue
            with open(path, errors="replace") as f:
                text = f.read()
        except OSError:
            continue
        for n, line in enumerate(text.split("\n") if "\0" not in text[:2000] else [], 1):
            if wanted.search(line):
                print(f"{name}:{n}: {line.strip()[:200]}", flush=True)
                left -= 1
                if not left:
                    return 3  # more may be there
    return 0


def printed_where(root, argv, out):
    """Where a program's own message came from, when it failed without a traceback: the script line that holds the
    message's text and the condition above it, so a 3B can see which test sent it there. "" when nothing matches."""
    script = argv[1] if len(argv) > 1 and argv[0] in ("python3", "python", "node") else ""
    path = os.path.join(root, script)
    if not script or "Traceback" in out or not os.path.isfile(path):
        return ""
    src = open(path, errors="replace").read().splitlines()
    for said in [x.strip() for x in out.splitlines() if len(x.strip()) >= 8][-3:]:
        for n, line in enumerate(src):
            if not any(q + said + q in line for q in "\"'`"):  # the whole literal, not a longer message holding it
                continue
            depth = len(line) - len(line.lstrip())
            for m in range(n - 1, max(n - 6, -1), -1):
                up = src[m].strip()
                if up and len(src[m]) - len(src[m].lstrip()) < depth and up.split()[0] in ("if", "elif", "else:", "except", "while"):
                    count = len(argv) - 1 if argv[0] != "node" else len(argv)  # what the program's own argv holds
                    name = "sys.argv" if argv[0] != "node" else "process.argv"
                    value = f", and len({name}) is {count} here" if name in up else ""  # run 14: the 3B never did 4 != 3
                    return f"\n(That message is printed by {script} line {n + 1}, under line {m + 1}: `{up}`{value})"
            return f"\n(That message is printed by {script} line {n + 1})"
    return ""


def tidy_trace(root, out):
    """Node's output, for a 3B: its own internal stack frames dropped, and the failing line of the first frame in the
    folder quoted, as a Python traceback would show it. fix_slugify (run 13) never saw that test.js line 5 passes
    '  Many   spaces here ', and blamed trim()."""
    if not re.search(r"^\s+at .*node:internal", out, re.M):
        return out
    out = re.sub(r"^\s+at (?:.*\()?node:internal[^\n]*\n?", "", out, flags=re.M)
    out = re.sub(r"^node:[\w/]+:\d+\n[^\n]*\n\s*\^\n+", "", out, flags=re.M)  # where node threw, inside node
    out = re.sub(r"^\s+generatedMessage:.*?^\}\n?", "", out, flags=re.M | re.S)  # the error object, said twice
    for path, line in re.findall(r"(/[^\s():]+\.[cm]?js):(\d+):\d+", out):
        rel = os.path.relpath(os.path.realpath(path), root)
        if not rel.startswith("..") and os.path.isfile(path):
            with open(path, errors="replace") as f:
                src = f.read().splitlines()
            if 0 < int(line) <= len(src):
                return out.rstrip() + f"\n({rel} line {line}: `{src[int(line) - 1].strip()[:200]}`)\n"
    return out


def check():
    """Text drawn out, output capped, bytes that are not text, a time limit, nothing left running, a slow pattern, the box."""
    import shutil
    import tempfile
    assert seen("a\tb\nc é 😀") == "a\tb\nc é 😀" and seen("ls\x1b[2K\rrm") == "ls\\x1b[2K\\rrm" and seen("\u202ex\ud800") == "\\u202ex\\ud800"
    top = tempfile.mkdtemp()
    try:
        def py(code, seconds=20, **more):
            """This Python, on a line of code."""
            return run_program([sys.executable, "-c", code], top, seconds, **more)
        assert py("import sys; print('é'); print('no', file=sys.stderr); sys.exit(3)") == (3, "é\n", "no\n")
        assert py("import sys; sys.stdout.buffer.write(b'\\xff\\r\\n')")[1] == "\ufffd\n" and py("print(input())", feed="hi\n")[1] == "hi\n"
        code, out, _ = py("for _ in range(300): print('x' * 9999)\nprint('last')")
        assert code == 0 and len(out) == KEEP and out.endswith("last\n")
        began = time.time()
        child = "import subprocess, sys; print(subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']).pid, flush=True)"
        code, out, _ = py(child)
        assert code == 0 and time.time() - began < 15 and gone(int(out)), "a child was left"
        code, out, _ = py(child + "; import time; time.sleep(60)", 2)
        assert code is None and gone(int(out)), "a child outlived the time limit"
        with open(os.path.join(top, "a.txt"), "w") as f:
            f.write("one\n" + "a" * 40 + "!\ntwo\n")
        files = [["a.txt", os.path.join(top, "a.txt")]]
        assert find("one|two", files, 9, 999, 20) == ["a.txt:1: one", "a.txt:3: two"] and find("(", files, 9, 999, 20) == []
        assert find("one|two", files, 1, 999, 20)[0] == "a.txt:1: one" and "stopped early" in find("one|two", files, 1, 999, 20)[1]
        slow = find("one|(a+)+$", files, 9, 999, 3)
        assert slow[0] == "a.txt:1: one" and "simpler pattern" in slow[1], slow
        if MAC:
            check_box(top)
    finally:
        shutil.rmtree(top, ignore_errors=True)
    print("code_run ok")


def gone(pid):
    """Whether a program has ended, given a moment to."""
    for _ in range(50):
        try:
            os.kill(pid, 0)
        except OSError:
            return True
        time.sleep(0.1)
    return False


def check_box(top):
    """Every way out I know of, tried from inside. A listener on this Mac stands in for the internet."""
    import socket
    import tempfile
    with socket.create_server(("127.0.0.1", 0)) as door, tempfile.NamedTemporaryFile("w", dir=os.path.expanduser("~"), prefix="samantha-check-") as mine:
        mine.write("private")
        mine.flush()
        at = door.getsockname()[1]

        def inside(code, local=False):
            """The exit code of a line of Python in the box."""
            return run_program(box([sys.executable, "-c", code], top, local), top, 20, env=bare_env())[0]
        call = f"import _socket; _socket.socket().connect(('127.0.0.1', {at}))"
        assert inside("import csv, ssl, tempfile; tempfile.mkstemp(); open('ok', 'w').write('x')") == 0 and os.path.exists(os.path.join(top, "ok"))
        assert inside(call) == 1 and inside(call, local=True) == 0
        assert inside(f"import subprocess, sys; sys.exit(subprocess.call(['curl', '-s', '-m', '3', 'http://127.0.0.1:{at}']))") != 0
        assert inside(f"open({mine.name!r}).read()") == 1 and inside(f"open({mine.name!r}, 'a')") == 1 and inside("open('/tmp/samantha-check', 'w')") == 1
        assert inside(f"import os; os.kill({os.getpid()}, 0)") == 1
        assert inside("import subprocess, sys; sys.exit(subprocess.call(['osascript', '-e', 'tell application \"Finder\" to count windows']))") != 0


if __name__ == "__main__":
    sys.exit(find_here(json.load(sys.stdin)) if sys.argv[1:] == ["find"] else check())
