"""Terminal jobs for her practice round: a small folder, a plain request, and the folder as it should be afterwards.

On 2026-12-18 the untrained coder passed 8 of 30 runs of eval/terminal_tasks.py. With the harness fixed she used real
commands and still lost on details: a stray backslash in a quoted path, sizes rounded by du, a step left out. So she
practises: each job is made here from a seed, she answers with RUN lines, they run in a scratch folder the way
`samantha code` runs them (one command a line, pipes and redirects joined by app/code_pipes.py, never a shell), and only an answer that leaves exactly
the wanted folder is learned. The jobs are ours and made of random names, so nothing is copied from the dev set.

Her commands run here, so only on Kaggle or in CI, as the user nobody when the kernel is root. training/kaggle/track.py
puts this file above the practice kernel. `python3 training/shell_practice.py --check` runs our own commands anywhere.
"""
import io
import os
import random
import re
import shlex
import shutil
import subprocess
import sys
import tarfile
import tempfile

if "system_for" not in globals():  # run or imported on its own, not bundled above a kernel
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
    import code_pipes
    from code_pipes import line_of
    PIPES = open(code_pipes.__file__).read()
    from fix_rows import may_run, system_for

WORDS = ("amber birch cedar delta ember fjord grove harbor iris jasper kelp lotus maple nectar olive pebble quartz river "
         "sage tulip umber violet willow yarrow zephyr").split()
SPACED = ("old notes", "summer trip", "to sort", "draft two", "my files")
COMMANDS_MAX, COMMAND_SECONDS = 8, 10
NO_EMPTY = "/"  # in a wanted folder: an emptied subfolder must be gone, not just empty


def some(rng, n, ext=""):
    """n different made-up file names."""
    return [w + ext for w in rng.sample(WORDS, n)]


def text_of(rng, n):
    """n short lines of made-up words."""
    return "".join(" ".join(rng.sample(WORDS, 3)) + "\n" for _ in range(n))


def job_gather(rng):
    """Move every file of one kind into a new folder."""
    ext, other, into = *rng.sample([".txt", ".csv", ".md", ".log", ".png"], 2), rng.choice(WORDS)
    mine, rest = some(rng, 3, ext), some(rng, 2, other)
    files = {n: n + "\n" for n in mine + rest}
    return (f"Make a folder called {into} and move every {ext} file into it. Leave the other files where they are.", files,
            {**{f"{into}/{n}": files[n] for n in mine}, **{n: files[n] for n in rest}},
            [f"mkdir {into}"] + [f"mv {n} {into}/{n}" for n in mine])


def job_rename(rng):
    """Change the ending of files in a folder whose name has a space."""
    old, new = rng.choice([(".text", ".txt"), (".markdown", ".md"), (".yml", ".yaml"), (".htm", ".html")])
    where = [rng.choice(SPACED) + "/", "", rng.choice(WORDS) + "/"]
    names = [w + n for w, n in zip(where, some(rng, 3))]
    files = {**{n + old: n + "\n" for n in names}, f"keep{new}": "as it is\n"}
    return (f"Every file here that ends in {old}, in any folder, should end in {new} instead. Change only the names.", files,
            {**{n + new: n + "\n" for n in names}, f"keep{new}": "as it is\n"}, [f"mv '{n}{old}' '{n}{new}'" for n in names])


def job_clean(rng):
    """Delete one kind of file everywhere."""
    ext = rng.choice([".tmp", ".bak", ".old", ".swp"])
    keep = {f"{rng.choice(SPACED)}/{n}": n + "\n" for n in some(rng, 2, ".txt")}
    gone = {**{f"{rng.choice(SPACED)}/{n}": "x\n" for n in some(rng, 2, ext)}, some(rng, 1, ext)[0]: "x\n"}
    keep[f"about{ext}.txt"] = "stays\n"
    return f"Delete all {ext} files here and in the folders below. Nothing else.", {**keep, **gone}, keep, [f"find . -type f -name '*{ext}' -delete"]


def job_count(rng):
    """Count the lines of files into a new file."""
    names = sorted(some(rng, 3, ".txt"))
    sizes = rng.sample(range(2, 12), 3)
    files = {n: text_of(rng, k) for n, k in zip(names, sizes)}
    want = "".join(f"{n} {k}\n" for n, k in zip(names, sizes))
    return ("Count the lines of each .txt file and write counts.txt: one line a file, its name, a space and the number, sorted by name.", files,
            {**files, "counts.txt": want}, ["""grep -c "" *.txt | sed 's/:/ /' > counts.out""", "mv counts.out counts.txt"])


def job_pick(rng):
    """Copy the matching lines of a file into another."""
    word, (name, out) = rng.choice(WORDS), some(rng, 2, ".txt")
    lines = [" ".join(rng.sample([w for w in WORDS if w != word], 2)) for _ in range(7)]
    for i in rng.sample(range(7), 3):
        lines[i] += f" {word}"
    files = {name: "\n".join(lines) + "\n"}
    return (f"Copy the lines of {name} that contain the word {word} into {out}, in the same order. Leave {name} as it is.", files,
            {**files, out: "".join(x + "\n" for x in lines if word in x)}, [f"sh -c 'grep {word} {name} > {out}'"])


def job_backup(rng):
    """Copy a whole folder."""
    top = rng.choice(SPACED + tuple(WORDS[:5]))
    files = {f"{top}/{n}": n + "\n" for n in some(rng, 2, ".txt") + [f"{rng.choice(WORDS)}/deep.txt"]}
    return (f"Make a full copy of the folder \"{top}\" called \"{top} backup\", next to it.", files,
            {**files, **{n.replace(top + "/", f"{top} backup/", 1): t for n, t in files.items()}}, [f"cp -R '{top}' '{top} backup'"])


def job_unique(rng):
    """Sort a list and drop what repeats."""
    name, pool = rng.choice(["names", "emails", "cities"]), rng.sample(WORDS, 5)
    files = {f"{name}.txt": "".join(rng.choice(pool) + "\n" for _ in range(9))}
    want = "".join(x + "\n" for x in sorted(set(files[f"{name}.txt"].split())))
    return (f"Sort {name}.txt from a to z and drop the lines that repeat. Write the result to {name}-clean.txt and leave {name}.txt alone.", files,
            {**files, f"{name}-clean.txt": want}, [f"sort -u {name}.txt > {name}-clean.txt"])


def job_swap(rng):
    """Change one word in one kind of file."""
    (old, new), ext = rng.sample(WORDS, 2), rng.choice([".ini", ".cfg", ".txt"])
    files = {n: f"name = {old}\nsize = {rng.randint(2, 90)}\n" for n in some(rng, 2, ext)}
    other = {"history.log": f"it was {old} then\n"}
    return (f"Replace the word {old} with {new} in every {ext} file. Do not touch history.log.", {**files, **other},
            {**{n: t.replace(old, new) for n, t in files.items()}, **other},
            [f"perl -pi -e s/{old}/{new}/ {' '.join(files)}"])


def job_flatten(rng):
    """Bring files up out of their folders."""
    top, subs, names = rng.choice(WORDS), rng.sample(SPACED, 2), some(rng, 4, ".txt")
    files = {f"{top}/{subs[i % 2]}/{n}": n + "\n" for i, n in enumerate(names)}
    return (f"The files under {top}/ sit in subfolders. Move them all straight into {top}/ and remove the subfolders.", files,
            {NO_EMPTY: "", **{f"{top}/{n}": n + "\n" for n in names}}, [f"find {top} -mindepth 2 -type f -exec mv {{}} {top}/ \\;", f"find {top} -mindepth 1 -type d -delete"])


def job_pack(rng):
    """Pack a folder and keep it."""
    top, files = rng.choice(WORDS), {}
    files = {f"{top}/{n}": text_of(rng, 2) for n in some(rng, 3, ".txt")}
    return f"Pack the folder {top} into {top}.tar.gz and keep the folder.", files, {**files, f"{top}.tar.gz": dict(files)}, [f"tar -czf {top}.tar.gz {top}"]


def job_big(rng):
    """Delete files over a size, which du's rounded blocks get wrong."""
    limit = rng.choice([300, 500, 800])
    sizes = [limit - rng.randint(20, 200), limit + rng.randint(20, 200), limit * 3, 40]
    files = {f"{rng.choice(WORDS)}/{n}": "x" * k for n, k in zip(some(rng, 4, ".dat"), sizes)}
    return (f"Delete every .dat file larger than {limit} bytes, in any folder.", files,
            {n: t for n, t in files.items() if len(t) <= limit}, [f"find . -name '*.dat' -size +{limit}c -delete"])


def job_join(rng):
    """Join numbered parts in order, past nine."""
    n, out = rng.randint(10, 12), rng.choice(WORDS) + ".txt"
    files = {f"part{i}.txt": f"{i}: {rng.choice(WORDS)}\n" for i in range(1, n + 1)}
    return (f"Join part1.txt to part{n}.txt in number order into {out}, then delete the parts.", files,
            {out: "".join(files[f"part{i}.txt"] for i in range(1, n + 1))},
            [f"cat {' '.join(f'part{i}.txt' for i in range(1, n + 1))} > {out}", "rm part*.txt"])


JOBS = (job_gather, job_rename, job_clean, job_count, job_pick, job_backup, job_unique, job_swap, job_flatten, job_pack, job_big, job_join)


def shell_tasks(system, hands, seed, n):
    """n jobs in turn from every maker, each with the chat she is asked. hands is app/code_reply.py's HANDS: the note such a
    request gets from `samantha code`. Every job is asked with it, and every other turn through the makers is learned
    without it, so reaching for commands becomes her own habit."""
    out, seen = [], set()
    for i in range(n):
        rng = random.Random(seed * 1_000_003 + i)
        request, files, want, good = JOBS[i % len(JOBS)](rng)
        if (request, tuple(files)) in seen:
            continue
        seen.add((request, tuple(files)))
        head = {"role": "system", "content": system_for(system, rng.choice(WORDS), files)}
        ask, plain = ([head, {"role": "user", "content": request + note}] for note in (hands, ""))
        out.append({"id": f"shell {i}", "kind": "shell", "plan": False, "entry": None, "files": files, "want": want, "good": good, "ask": ask, "learn": plain if i // len(JOBS) % 2 else ask})
    return out


def commands_in(reply):
    """The RUN lines of a reply."""
    return [r.strip().strip("`").strip() for r in re.findall(r"^[ \t>*-]*RUN:?[ \t]+(.+?)[ \t]*$", reply or "", re.M)]


def found(folder):
    """{path: text, or {path in the archive: text} for a .tar.gz} of every file in folder, and the empty folders as path/."""
    out = {}
    for d, dirs, names in os.walk(folder):
        rel = os.path.relpath(d, folder)
        if not dirs and not names and rel != ".":
            out[rel + "/"] = ""
        for n in names:
            path, name = os.path.join(d, n), os.path.normpath(os.path.join(rel, n))
            data = open(path, "rb").read(1_000_000) if os.path.isfile(path) and not os.path.islink(path) else b"not a file"
            if name.endswith(".tar.gz"):
                try:
                    with tarfile.open(fileobj=io.BytesIO(data)) as t:
                        out[name] = {os.path.normpath(m.name): t.extractfile(m).read().decode(errors="replace") for m in t.getmembers() if m.isfile()}
                    continue
                except (tarfile.TarError, OSError, EOFError):
                    pass
            out[name] = data.decode(errors="replace")
    return out


def argv_for(command):
    """A command as `samantha code` runs it: one plain program, or code_pipes.py joining a line (sent here as text, PIPES)."""
    line = line_of(command)
    return shlex.split(command) if line is None else [sys.executable, "-c", PIPES, str(COMMAND_SECONDS - 1), line]


def shell_right(task, reply, allow=False):
    """Whether the reply's RUN lines, and nothing else, turn the job's folder into the wanted one, every command working."""
    commands = commands_in(reply)
    if not commands or len(commands) > COMMANDS_MAX or re.search(r"^--- \S", reply, re.M):
        return False
    if not may_run(allow):
        raise PermissionError("her commands run only on Kaggle or in CI")
    box = tempfile.mkdtemp(prefix="job-")
    as_nobody = {"user": 65534, "group": 65534, "extra_groups": []} if sys.platform == "linux" and os.geteuid() == 0 else {}
    try:
        for path, text in task["files"].items():
            os.makedirs(os.path.dirname(os.path.join(box, path)), exist_ok=True)
            with open(os.path.join(box, path), "w") as f:
                f.write(text)
        if as_nobody:  # a wrong rm must reach this folder and nothing else of the kernel's
            for d, _, names in os.walk(box):
                for p in [d] + [os.path.join(d, n) for n in names]:
                    os.chown(p, 65534, 65534)
        for command in commands:
            try:
                p = subprocess.run(argv_for(command), cwd=box, stdin=subprocess.DEVNULL, capture_output=True, timeout=COMMAND_SECONDS,
                                   env={"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "HOME": box, "LC_ALL": "C", "COPYFILE_DISABLE": "1"}, **as_nobody)  # no ._ files from a Mac's tar
            except (OSError, ValueError, IndexError, subprocess.TimeoutExpired):
                return False
            if p.returncode:
                return False
        got, want = found(box), dict(task["want"])
        if want.pop(NO_EMPTY, None) is None:  # an emptied folder may stay where nothing was said about it
            got = {k: v for k, v in got.items() if not k.endswith("/")}
        return got == want
    finally:
        shutil.rmtree(box, ignore_errors=True)


def shell_practice_check():
    """Our own commands pass every job, and an empty, a partial or a hand-written answer does not."""
    tasks = shell_tasks("Root {root}, files:\n{files}", "\n\nUse commands.", 3, 4 * len(JOBS))
    assert len(tasks) >= 3 * len(JOBS) and all(t["files"] != t["want"] for t in tasks)
    for t in tasks:
        reply = "I'll do that.\n\n" + "\n".join(f"RUN {c}" for c in t["good"]) + "\n\nDone."
        assert shell_right(t, reply, allow=True), (t["ask"][-1]["content"], t["good"])
        assert not shell_right(t, "RUN ls", allow=True) and not shell_right(t, "It is done.", allow=True)
        assert not shell_right(t, reply + "\n--- notes.txt\nx\n---", allow=True) and not shell_right(t, reply + "\nRUN false", allow=True)
    assert tasks[0]["ask"][0]["content"].startswith("Root /Users/you/") and tasks[0]["ask"][1]["content"].endswith("Use commands.")
    assert tasks[0]["learn"] == tasks[0]["ask"] and not tasks[-1]["learn"][1]["content"].endswith("Use commands.")
    again, other = (shell_tasks("{root}{files}", "", s, 12) for s in (3, 4))
    assert [t["want"] for t in again] == [t["want"] for t in tasks[:12]] != [t["want"] for t in other]
    if sys.platform == "linux" and os.geteuid() == 0:  # on Kaggle: her commands are nobody's, and cannot write where the kernel does
        one = {"files": {"a.txt": "a\n"}, "want": {"a.txt": "a\n", "who.txt": "65534\n"}}
        assert shell_right(one, "RUN sh -c 'id -u > who.txt'", allow=True)
        outside = tempfile.mkdtemp(prefix="kernel-")
        assert not shell_right(dict(one, want=one["files"]), f"RUN touch {outside}/x", allow=True) and not os.listdir(outside)
        os.rmdir(outside)
    print("shell practice ok")


if __name__ == "__main__" and "--check" in sys.argv:
    shell_practice_check()
