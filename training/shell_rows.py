"""Which of NL2SH-ALFA's shell examples are worth learning from. Runs on Kaggle inside the tools round (bundled by
training/kaggle/track.py); `python3 training/shell_rows.py --check` runs anywhere.

Three tools rounds in a row (2026-12-13 to 2026-12-19) left her slightly worse at shell commands than untrained: 17.3%
before, 12.7, 15.7 and 14.0% after. A large part of the 40,639 training rows are manual pages with the blanks left in
("pbmtomgr path/to/image.pbm", "mklabel aix|amiga|bsd"), aliases from somebody's own setup ("findpod -a") and values the
request never gave ("virt-viewer --connect xen//url"): they teach her to make arguments up. A row is kept when its program
is an everyday one and every name, path and number in the command was in the request."""
import random
import re
import shlex
import sys
import zlib

PROGRAMS = set("""awk basename bzip2 cal cat chgrp chmod chown cksum cmp comm cp crontab curl cut date dd df diff dig dirname
dmesg du echo env expr file find fold free git grep groups gunzip gzip head hostname id ifconfig ip join kill killall last less
ln ls lsblk lscpu lsof make md5sum mkdir mktemp mount mv nc netstat nl nproc od openssl passwd paste pgrep ping pkill printenv
printf ps pwd python3 readlink realpath rename rev rm rmdir rsync scp sed seq sha1sum sha256sum shuf sleep sort split ss ssh
stat strings tac tail tar tee test time top touch tr tree truncate type uname uniq unzip uptime vmstat w watch wc wget which
who whoami xargs xxd yes zcat zip""".split())
BLANKS = re.compile(r"path/to|/path|sd[xX]\b|example\.|\bfoo\b|\bbar\b|\.\.\.|<\w+>|\{\{|\[\w+\]|\w\|\w|user(name)?@|_name\b|\b(old|new)_|\bpattern\b", re.I)
WORD = re.compile(r"[A-Za-z0-9_][\w.-]*")


def programs(cmd):
    """The program each part of a pipeline or list starts with, or None when the line cannot be split."""
    try:
        words = list(shlex.shlex(cmd, posix=True, punctuation_chars=True))
    except ValueError:
        return None
    out, first = [], True
    for word in words:
        if set(word) <= set("|&;()") and word:
            first = True
        elif first and word != "sudo":
            out.append(word)
            first = False
    return out


def given(nl, cmd):
    """Whether every file, path, quoted text and number of two digits or more in cmd is in the request."""
    said = nl.lower()
    parts = re.findall(r"'[^']*'|\"[^\"]*\"|\S+", cmd)
    for part in parts[1:]:
        plain = part.strip("'\"")
        if part.startswith("-") or not plain:
            continue
        named = re.findall(r"[\w-]+\.[A-Za-z]\w*|/[\w/.-]{2,}|\d{2,}", plain)
        if part[0] in "'\"" and not re.search(r"[{}$\\%*^]", plain):  # quoted text, unless it is a little program
            named += WORD.findall(plain)
        if any(n.lower().strip("/") not in said for n in named):
            return False
    return True


def right_place(nl, cmd):
    """Whether cmd works where the request says: the home folder or the whole disk only when asked for. The set answers "in the
    current directory" with "find ~ ... -exec mv" again and again, the worst habit a shell assistant could learn."""
    said = nl.lower()
    if re.search(r"(^|\s)(~|\$HOME)(/|\s|$)", cmd) and not re.search(r"\bhome\b|~", said):
        return False
    return not re.search(r"\s/\*?(\s|$)", cmd) or bool(re.search(r"\broot\b|\bsystem\b|entire|whole|\s[\"'`]?/[\"'`]?(\s|$|[.,])|\bdisk\b", said))


def shell_ok(nl, cmd):
    """Whether a row teaches an everyday command that the request really asks for."""
    nl, cmd = (nl or "").strip(), (cmd or "").strip()
    if not 8 <= len(nl) <= 300 or not 2 <= len(cmd) <= 160 or "\n" in cmd or BLANKS.search(cmd.replace("||", " ")) or "`" in nl:
        return False
    used = programs(cmd)
    if not used or not all(p in PROGRAMS for p in used) or not given(nl, cmd) or not right_place(nl, cmd):
        return False
    return used[0] != "find" or zlib.crc32(nl.encode()) % 5 == 0  # find is over half the set: one in five is plenty


def shell_pick(rows, seed):
    """The rows worth learning from, in an order each seed shuffles its own way."""
    good = [r for r in rows if shell_ok(r.get("nl"), r.get("bash"))]
    random.Random(seed).shuffle(good)
    print(f"shell rows: {len(good)} of {len(rows)} teach an everyday command", flush=True)
    return good


def shell_check():
    """Our own rows, kept and dropped."""
    for nl, cmd in (("list all files in the current directory including hidden files", "ls -a"), ("count the lines in notes.txt", "wc -l notes.txt"),
                    ("show the 10 largest files in /var/log", "du -a /var/log | sort -nr | head -n 10"), ("sort names.txt", "sort names.txt"),
                    ("search for the word error in app.log", "grep 'error' app.log"), ("print the second column of data.csv", "awk -F, '{print $2}' data.csv"),
                    ("show free disk space", "df -h && echo done"), ("show disk usage of my home folder", "du -sh ~")):
        assert shell_ok(nl, cmd), (nl, cmd)
    for nl, cmd in (("Convert a PBM image into a MGR bitmap", "pbmtomgr path/to/image.pbm > path/to/output.mgr"), ("Get pod details", "findpod -a"),
                    ("Create a new partition table", "sudo parted /dev/sdX mklabel aix|amiga|bsd"), ("Count the lines of a file", "wc -l notes.txt"),
                    ("search for a word in app.log", "grep 'timeout' app.log"), ("show the last lines", "tail -n 50"), ("say hi to me now", "echo 'hi"),
                    ("Move all files in the current directory to /tmp/", "mv ~ /tmp/"), ("delete the empty files in the current directory", "ls / | xargs rm")):
        assert not shell_ok(nl, cmd), (nl, cmd)
    rows = [{"nl": f"show disk usage of /srv/{i:02d}", "bash": f"du -sh /srv/{i:02d}"} for i in range(9)] + [{"nl": "Get pod details", "bash": "findpod"}]
    assert len(shell_pick(rows, 1)) == 9 and shell_pick(rows, 1) == shell_pick(rows, 1) != shell_pick(rows, 2)
    print("shell rows ok")


if __name__ == "__main__" and "--check" in sys.argv:
    shell_check()
