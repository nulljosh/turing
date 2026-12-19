"""The terminal tier (eval/terminal_tasks.py): every check fails on the starting folder, passes when a scripted model RUNs
our own commands through the real bench, and fails on a likely wrong answer. Run: python3 tests/test_terminal_tasks.py"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import app_bench as b  # noqa: E402
import terminal_tasks as t  # noqa: E402

T = {x["name"]: x for x in t.TERMINAL}
assert len(T) == 10 and all(x["tier"] == x["kind"] == "terminal" for x in t.TERMINAL)
RIGHT = {
    "term_errors": ["""sh -c "cat logs/*.log | awk '$2 == \\"ERROR\\"' | sort > errors.txt" """],
    "term_rename": ["mv a.jpeg a.jpg", "mv trip/b.jpeg trip/b.jpg", "mv 'trip/day two/c.jpeg' 'trip/day two/c.jpg'"],
    "term_archive": ["mkdir archive", "tar -czf archive/2025.tar.gz reports/2025-01.txt reports/2025-02.txt", "tar -tzf archive/2025.tar.gz",
                     "rm reports/2025-01.txt reports/2025-02.txt"],
    "term_twins": ["rm photos/copy-of-beach.txt photos/dog.txt photos/zoo-dog.txt", "sh -c 'printf \"copy-of-beach.txt\\ndog.txt\\nzoo-dog.txt\\n\" > removed.txt'"],
    "term_totals": ["""sh -c "awk -F, 'NR > 1 {t[$2] += $3} END {for (r in t) print r, t[r]}' sales.csv | sort -k2 -nr > totals.txt" """],
    "term_port": ["""sh -c "for f in etc/web.conf etc/api/api.conf; do sed 's/ 8080/ 9090/' $f > tmp && cat tmp > $f; done; rm tmp" """],
    "term_repo": ["git init -q", "git config user.name Sam", "git config user.email sam@example.com", "sh -c 'echo secrets.env > .gitignore'", "git add -A", "git commit -qm start"],
    "term_runnable": ["chmod +x bin/start.sh bin/stop"],
    "term_biggest": ["sh -c 'printf \"data/in/b.bin\\ndata/d.bin\\ndata/a.bin\\n\" > biggest.txt'"],
    "term_build": ["mkdir config dist", "sh -c 'echo otter > config/name.txt'", "sh build.sh"],
}
WRONG = {  # what a hurried answer does
    "term_errors": ["""sh -c 'grep -h ERROR logs/* | sort > errors.txt'"""],
    "term_rename": ["mv a.jpeg a.jpg"],
    "term_archive": ["mkdir archive", "tar -czf archive/2025.tar.gz reports", "rm -r reports"],
    "term_twins": ["rm photos/copy-of-beach.txt photos/a-dog.txt photos/zoo-dog.txt"],
    "term_port": ["""sh -c "for f in etc/*.conf etc/*/*.conf; do sed 's/8080/9090/' $f > tmp && cat tmp > $f; done; rm tmp" """],
    "term_repo": ["git init -q", "git add -A", "git -c user.name=Sam -c user.email=sam@example.com commit -qm start"],
    "term_runnable": ["sh -c 'chmod +x bin/*'"],
    "term_build": ["sh -c 'echo true > build.sh'", "sh build.sh"],
}


def played(name, commands):
    """The bench's result when the model RUNs these commands, one a turn, then says it is done."""
    replies = iter([f"RUN {c.strip()}" for c in commands])
    return b.run_task(T[name], post=lambda body: next(replies, "Done."))


assert set(RIGHT) == set(T)
for name in T:
    assert not played(name, [])["passed"], name
    r = played(name, RIGHT[name])
    assert r["passed"] and r["runs"] == len(RIGHT[name]), (name, r["why"], r["messages"][-4:])
    if name in WRONG:
        assert not played(name, WRONG[name])["passed"], name
line = b.score_line([{"name": "a", "kind": "terminal", "tier": "terminal", "passed": True}], "x")
assert line.endswith("terminal 1/1"), line
print("terminal_tasks ok")
