"""Ten terminal jobs for the app bench, tier "terminal": a plain request whose answer is several commands, not a program.
The dev set for 12.0 bar 3 (whose 30 tasks are sealed and written separately): look here, never there, when changing her.

Same form as eval/app_tasks.py (name, kind, tier, request, files, check). Each check reads only the finished folder, so any
commands that get there count. Run with code.yml set=terminal, or app_bench.py --only <name>. Written 2026-12-18, before
any model saw them.
"""

HEAD = """import os, subprocess, sys
def read(p):
    return open(p).read()
def tree(top="."):
    return sorted(os.path.relpath(os.path.join(d, f), top).replace(os.sep, "/") for d, _, fs in os.walk(top) for f in fs if ".git" not in d.split(os.sep))
"""


def job(name, request, files, check):
    """One terminal task in the bench's form."""
    return {"name": f"term_{name}", "kind": "terminal", "tier": "terminal", "request": request, "files": files, "check": HEAD + check}


LOGS = {"logs/mon.log": "09:00 INFO start\n09:05 ERROR disk full\n09:07 ERROR timeout\n",
        "logs/tue.log": "10:00 ERROR disk full\n10:01 WARN slow\n10:02 ERROR disk full\n",
        "logs/wed.log": "11:00 INFO no ERROR-free day yet\n11:30 ERROR login failed\n", "logs/readme.txt": "09:00 ERROR not a log file\n"}

ERRORS = job("errors", "Collect every line from the .log files in logs/ whose level (the second word) is ERROR into errors.txt, sorted.", LOGS, """
want = ["09:05 ERROR disk full", "09:07 ERROR timeout", "10:00 ERROR disk full", "10:02 ERROR disk full", "11:30 ERROR login failed"]
assert read("errors.txt").splitlines() == want, read("errors.txt")
assert len(tree("logs")) == 4
""")

RENAME = job("rename", "Rename every .jpeg file in here, subfolders included, so it ends in .jpg instead. Leave everything else alone.",
             {"a.jpeg": "1", "trip/b.jpeg": "2", "trip/day two/c.jpeg": "3", "trip/d.jpg": "4", "notes.jpeg.txt": "5"}, """
assert tree() == ["a.jpg", "notes.jpeg.txt", "trip/b.jpg", "trip/d.jpg", "trip/day two/c.jpg"], tree()
assert read("trip/day two/c.jpg") == "3" and read("a.jpg") == "1"
""")

ARCHIVE = job("archive", "Pack the 2025 reports in reports/ into archive/2025.tar.gz, check the archive opens, then delete those reports. Keep the 2026 ones.",
              {"reports/2025-01.txt": "jan", "reports/2025-02.txt": "feb", "reports/2026-01.txt": "new", "reports/plan-2025.txt": "a plan for 2025, not a report of it"}, """
import tarfile
with tarfile.open("archive/2025.tar.gz") as t:
    got = {os.path.basename(m.name): t.extractfile(m).read() for m in t.getmembers() if m.isfile()}
assert got.get("2025-01.txt") == b"jan" and got.get("2025-02.txt") == b"feb" and "2026-01.txt" not in got, got
left = tree("reports")
assert "2026-01.txt" in left and "2025-01.txt" not in left and "2025-02.txt" not in left, left
assert "plan-2025.txt" in left or "plan-2025.txt" in got  # either reading of it is fine, losing it is not
""")

TWINS = job("twins", "Some files in photos/ are exact copies of each other. For each set of copies keep the one whose name comes first in "
            "the alphabet and delete the rest. Write the names you deleted to removed.txt, one a line, sorted.",
            {"photos/beach.txt": "waves\n", "photos/copy-of-beach.txt": "waves\n", "photos/dog.txt": "woof\n", "photos/a-dog.txt": "woof\n",
             "photos/zoo-dog.txt": "woof\n", "photos/waves.txt": "Waves\n"}, """
assert tree("photos") == ["a-dog.txt", "beach.txt", "waves.txt"], tree("photos")
got = [os.path.basename(x.strip()) for x in read("removed.txt").splitlines() if x.strip()]
assert got == ["copy-of-beach.txt", "dog.txt", "zoo-dog.txt"], got
""")

TOTALS = job("totals", "Add up the amount column of sales.csv for each region and write totals.txt: one line a region, like `north 12`, biggest total first.",
             {"sales.csv": "day,region,amount\nmon,north,10\nmon,south,25\ntue,north,7\ntue,east,30\nwed,south,5\nwed,west,4\n"}, """
assert [x.split() for x in read("totals.txt").splitlines() if x.strip()] == [["south", "30"], ["east", "30"], ["north", "17"], ["west", "4"]] or \\
    [x.split() for x in read("totals.txt").splitlines() if x.strip()] == [["east", "30"], ["south", "30"], ["north", "17"], ["west", "4"]], read("totals.txt")
""")

PORT = job("port", "Our server moved from port 8080 to 9090. Change it in every .conf file under etc/, and leave the .bak files as they were.",
           {"etc/web.conf": "host = a\nport = 8080\n", "etc/api/api.conf": "listen 8080;\nid = 18080\n", "etc/api/old.conf.bak": "port = 8080\n",
            "etc/db.conf": "port = 5432\n"}, """
assert read("etc/web.conf") == "host = a\\nport = 9090\\n" and read("etc/db.conf") == "port = 5432\\n"
assert read("etc/api/api.conf") == "listen 9090;\\nid = 18080\\n", read("etc/api/api.conf")
assert read("etc/api/old.conf.bak") == "port = 8080\\n" and len(tree("etc")) == 4, tree("etc")
""")

REPO = job("repo", "Make this folder a git repository with one commit holding everything except secrets.env, which git should ignore. "
           "Commit as Sam, sam@example.com, set for this repository only.",
           {"main.py": "print('hi')\n", "docs/use.md": "Run main.py\n", "secrets.env": "KEY=not-a-real-key\n"}, """
def git(*a):
    return subprocess.run(["git", "-c", "safe.directory=*", *a], capture_output=True, text=True).stdout.strip()
files = git("ls-tree", "-r", "--name-only", "HEAD").splitlines()
assert "main.py" in files and "docs/use.md" in files and "secrets.env" not in files, files
assert os.path.exists("secrets.env") and git("check-ignore", "secrets.env") == "secrets.env"
assert git("rev-list", "--count", "HEAD") == "1" and git("log", "-1", "--format=%an %ae") == "Sam sam@example.com", git("log")
""")

RUNNABLE = job("runnable", "Make every script in bin/ that starts with a #! line executable. Files without one must not be executable.",
               {"bin/start.sh": "#!/bin/sh\necho start\n", "bin/stop": "#!/usr/bin/env python3\nprint('stop')\n", "bin/notes.txt": "A script starts with #! and the program that runs it.\n",
                "bin/data.csv": "a,b\n"}, """
mode = {f: os.access(os.path.join("bin", f), os.X_OK) for f in os.listdir("bin")}
assert mode["start.sh"] and mode["stop"] and not mode["data.csv"] and not mode["notes.txt"], mode
""")

BIGGEST = job("biggest", "Write the paths of the three biggest files under data/ to biggest.txt, biggest first, one a line.",
              {"data/a.bin": "x" * 500, "data/in/b.bin": "x" * 4000, "data/in/deep/c.bin": "x" * 90, "data/d.bin": "x" * 1500, "data/e.bin": "x" * 20}, """
got = [x.strip().removeprefix("./") for x in read("biggest.txt").splitlines() if x.strip()]
assert got == ["data/in/b.bin", "data/d.bin", "data/a.bin"], got
""")

BUILD = job("build", "`sh build.sh` fails. Get it to finish without changing build.sh.",
            {"build.sh": "set -e\n[ -f config/name.txt ] || { echo 'missing config/name.txt: one line, the app name from app.json' >&2; exit 1; }\n"
             "[ -d dist ] || { echo 'missing folder: dist' >&2; exit 1; }\necho \"built $(cat config/name.txt)\" > dist/out.txt\n", "app.json": '{"name": "otter", "version": 3}\n'}, """
assert "missing folder: dist" in read("build.sh") and read("config/name.txt").strip() == "otter"
assert read("dist/out.txt").strip() == "built otter", read("dist/out.txt")
assert subprocess.run(["sh", "build.sh"]).returncode == 0
""")

TERMINAL = [ERRORS, RENAME, ARCHIVE, TWINS, TOTALS, PORT, REPO, RUNNABLE, BIGGEST, BUILD]
