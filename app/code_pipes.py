"""Pipes, redirects and chains without a shell. `samantha code` may propose "grep ERROR a.log | sort > out.txt"; on your
yes this small program joins those programs itself. Nothing is handed to sh, so nothing you did not read can appear: no
$(...), no backticks, no variables, no background jobs, no loops. Such a line is refused whole, before any of it runs, and
> only writes inside the folder it runs in.

    python3 app/code_pipes.py SECONDS 'grep ERROR a.log | sort > out.txt'

Stands alone: training/kaggle/track.py sends this file to the practice kernel as text, so she practises with what she uses.
"""
import glob
import os
import re
import shlex
import signal
import subprocess
import sys

OPERATOR = re.compile(r"&>>?|\d?>&\d|\d?>>|\d?>|<<|<|\|\||\|&|\||&&|&|;")
SHELLS = ("sh", "bash", "zsh", "dash", "ksh")
WORDS_OF_A_SCRIPT = ("for", "while", "until", "if", "case", "function", "export", "source", ".", "eval", "exec", "set", "alias", "{", "!")


def shell_signs(command):
    """The pipes, redirects and chains a command line uses outside its quotes, e.g. ["|", ">"]: it needs joining. Run as
    one program they arrive as plain words: "grep x a.log | sort" looks for files named | and sort, "rm *.tmp" for one
    file called *.tmp. (A pattern given to find or a test runner is theirs to match.) Refusing such a line with a hint was
    worse: she sent the whole list again, and packing the files she had just deleted emptied the archive (2026-12-18)."""
    bare = re.sub(r"\\.|'[^']*'|\"(?:\\.|[^\"\\])*\"", "_", command)
    found = re.findall(r"\|\|?|&&?|;|>>?|<|\$\(|`", bare)
    if re.match(r"(cat|chmod|cp|du|grep|gzip|head|ls|mv|rm|sed|sort|tail|tar|touch|wc|zip)\b", bare):
        found += re.findall(r"\*", bare)
    return list(dict.fromkeys(found))


def line_of(command):
    """The line to join, or None when the command is one plain program. "sh -c 'a | b'" is the line inside it."""
    if shell_signs(command):
        return command
    argv = shlex.split(command)
    if len(argv) > 2 and os.path.basename(argv[0]) in ("sh", "bash", "zsh", "dash", "ksh") and re.fullmatch(r"-\w*c", argv[1]):
        return argv[2]
    return None


class No(ValueError):
    """The line is not one this can run. The message says what to do instead."""


def tokens(line):
    """The line as ("op", "|") and ("word", text, pattern): pattern is the glob to expand, or None."""
    out, cur, i = [], None, 0

    def flush():
        """End the word being read."""
        nonlocal cur
        if cur is not None:
            text, open_ = "".join(c for c, _ in cur), "".join("_" if quoted else c for c, quoted in cur)
            if re.search(r"\{[^{}]*,[^{}]*\}", open_):
                raise No("{a,b} is not expanded here: name each one")
            out.append(("word", text, "".join(glob.escape(c) if quoted else c for c, quoted in cur) if re.search(r"[*?\[]", open_) else None))
            cur = None

    def hidden(at):
        """Refuse what a shell would fill in by itself."""
        if line[at] == "`" or re.match(r"\$[\w({?!@*#$-]", line[at:]):
            raise No("$(...), backticks and $variables are not filled in here: write the value out")

    while i < len(line):
        ch, op = line[i], OPERATOR.match(line, i)
        if op and op[0][0].isdigit() and cur is not None:
            op = None  # the 2 of "file2>x" belongs to the word
        if ch == "'":
            end = line.find("'", i + 1)
            if end < 0:
                raise No("a quote is not closed")
            cur = (cur or []) + [(c, True) for c in line[i + 1:end]]
            i = end + 1
        elif ch == '"':
            cur, i = cur or [], i + 1
            while i < len(line) and line[i] != '"':
                if line[i] == "\\" and line[i + 1:i + 2] in tuple('"\\$`'):
                    i += 1
                else:
                    hidden(i)
                cur.append((line[i], True))
                i += 1
            if i >= len(line):
                raise No("a quote is not closed")
            i += 1
        elif ch == "\\" and i + 1 < len(line):
            cur, i = (cur or []) + [(line[i + 1], True)], i + 2
        elif ch in "\r\n":
            raise No("one line at a time")
        elif ch.isspace():
            flush()
            i += 1
        elif ch == "#" and cur is None:
            break
        elif op:
            flush()
            out.append(("op", op[0]))
            i = op.end()
        elif ch in "()":
            raise No("( ) is not run here: one command a line")
        else:
            hidden(i)
            cur, i = (cur or []) + [(ch, False)], i + 1
    flush()
    return out


def plan(line):
    """[(joiner, [(words, redirects), ...]), ...], all of it read before any of it runs. joiner is "", "&&", "||" or ";"."""
    out, stages, words, redirects, joiner = [], [], [], [], ""
    items = tokens(line) + [("op", ";")]
    n = 0

    def stage(after):
        """End one program of the pipe."""
        nonlocal words, redirects
        if not words:
            raise No(f"nothing to run before {after}")
        if words[0][1] in WORDS_OF_A_SCRIPT or re.match(r"\w+=", words[0][1]):
            raise No(f"{words[0][1]} is part of a shell script: write the script to a file, then RUN sh on that file")
        if os.path.basename(words[0][1]) in SHELLS and any(re.fullmatch(r"-\w*c", w[1]) for w in words[1:2]):
            raise No("a shell inside a line is not run here: write its commands as they are")
        stages.append((words, redirects))
        words, redirects = [], []
    while n < len(items):
        item = items[n]
        n += 1
        if item[0] == "word":
            words.append(item)
        elif item[1] in ("&", "<<", "|&"):
            raise No({"&": "nothing is left running in the background here", "<<": "<< is not read here: write the file, then use it"}.get(item[1], "write 2>&1 | instead of |&"))
        elif re.search(r"[<>]", item[1]):
            if re.fullmatch(r"\d?>&\d", item[1]):
                redirects.append((item[1], None))
                continue
            if n >= len(items) or items[n][0] != "word":
                raise No(f"{item[1]} needs a file name")
            redirects.append((item[1], items[n][1]))
            n += 1
        elif item[1] == "|":
            stage("|")
        else:
            if n == len(items) and not words and not stages and out and joiner in ("", ";"):
                break  # the line ended in ;
            stage(item[1] if n < len(items) else "the end")
            out.append((joiner, stages))
            stages, joiner = [], item[1]
    return out


def target(top, name):
    """The real path of a file a line reads from or writes to with < or >: inside the folder, or /dev/null."""
    path = os.path.realpath(name)
    if name != "/dev/null" and os.path.commonpath([top, path]) != top:
        raise No(f"{name} is outside this folder")
    return path


def one(top, words, redirects, fds, running):
    """Start one program with these [stdin, stdout, stderr]. Returns it, or an exit code when it did not start."""
    argv, opened = [], []
    for _, text, pattern in words:
        argv += (sorted(glob.glob(pattern)) if pattern else []) or [text]
    try:
        for op, name in redirects:
            if name is None:
                to = int(op[-1])
                fds[int(op[0]) if op[0].isdigit() else 1] = fds[to] if to < 3 else fds[1]
                continue
            flags = os.O_RDONLY if op == "<" else os.O_WRONLY | os.O_CREAT | (os.O_APPEND if op.endswith(">>") else os.O_TRUNC)
            opened.append(os.open(target(top, name), flags, 0o666))
            for fd in (0,) if op == "<" else (1, 2) if op[0] == "&" else (int(op[0]) if op[0].isdigit() else 1,):
                fds[fd] = opened[-1]
        running.append(subprocess.Popen(argv, stdin=fds[0], stdout=fds[1], stderr=fds[2]))
        return running[-1]
    except FileNotFoundError as e:
        print(f"{argv[0]}: no such program" if e.filename == argv[0] else f"{e.filename}: no such file", file=sys.stderr)
        return 127
    except PermissionError as e:
        print(f"{e.filename}: not allowed, or not an executable file", file=sys.stderr)
        return 126
    except (ValueError, OSError) as e:
        print(e, file=sys.stderr)
        return 2
    finally:
        for fd in opened:
            os.close(fd)


def go(line, running):
    """Run the line in this folder; returns the exit code a shell would give, that of the last program."""
    top, code = os.path.realpath("."), 0
    for joiner, stages in plan(line):
        if joiner == "&&" and code or joiner == "||" and not code:
            continue
        if stages[0][0][0][1] == "cd":
            where = stages[0][0][1][1] if len(stages[0][0]) == 2 else ""
            try:
                if len(stages) > 1 or not where:
                    raise No("cd takes one folder, on its own or before &&")
                os.chdir(target(top, where))
                code = 0
            except (No, OSError) as e:
                print(f"cd: {e}", file=sys.stderr)
                code = 1
            continue
        before, started = os.open(os.devnull, os.O_RDONLY), []
        for n, (words, redirects) in enumerate(stages):
            after, out = os.pipe() if n < len(stages) - 1 else (None, 1)
            sys.stderr.flush()
            started.append(one(top, words, redirects, [before, out, 2], running))
            os.close(before)
            if after is not None:
                os.close(out)
                before = after
        codes = [s if isinstance(s, int) else s.wait() for s in started]
        code = codes[-1] if codes[-1] >= 0 else 128 - codes[-1]
    return code


def main(seconds, line):
    """Run one line, stopping everything it started when the time is up."""
    running = []

    def late(*_):
        """Time is up."""
        for p in running:
            if p.poll() is None:
                p.kill()
        print(f"stopped after {seconds} seconds", file=sys.stderr, flush=True)
        os._exit(124)
    signal.signal(signal.SIGALRM, late)
    signal.alarm(max(1, int(seconds)))
    try:
        return go(line, running)
    except No as e:
        print(f"not run, nothing was changed: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
