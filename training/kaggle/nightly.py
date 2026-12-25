"""Train forever on Kaggle, no Claude and no Mac: run by .github/workflows/train.yml through rotate.py on the picker's days.

Each run: if the Kaggle kernel is still busy, do nothing. Otherwise read the finished run's log, append one line to
eval/kaggle-nightly.log (when it ran, base, seed, the in-kernel SFT and DPO scores), then push the next round with
the next base and seed in the rotation. Kaggle's free GPU quota (about 30 hours a week) is the only limit; a run
that hits it errors out and is logged like any other.

The scores are the kernel's own check on the hard set refresh_data.py writes (500 rows from the retired blind sets,
named test=hard-xxxx in the log): a nightly signal, not a ship decision. Each line also records the Kaggle kernel
version that ran (v=N; its output, weights included, stays on that version) and marks "best" when it beats every
earlier round on the same test set, so the best weights can always be fetched from Kaggle. Shipping a picker
still means the pooled dev sets, one sealed-set read and a yes from Joshua. Base, seed and data are logged, so any
winning run can be trained again to fetch its weights.

    python3 training/kaggle/nightly.py           # needs KAGGLE_API_TOKEN
    python3 training/kaggle/nightly.py --check   # self-check, no network
    python3 training/kaggle/nightly.py --compare < LOG   # each base with and without recorded human steps first, and the family first
    python3 training/kaggle/nightly.py --used 58 < LOG   # before shipping kernel version 58: fails unless it trained on her ratings and misses
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LOG = os.path.join(ROOT, "eval", "kaggle-nightly.log")
KERNEL = json.load(open(os.path.join(HERE, "kernel-metadata.json")))["id"]
# ponytail: a fixed rotation; add a base here when one earns a slot. Gemma 4 E2B (Apache, built-in function calling) is
# the best new candidate, then Granite 4.2 3B (Apache), then LFM3-1.7B (LFM licence with a revenue cap: read it before
# shipping one); a base the Kaggle image cannot load just logs an error round and the rotation moves on.
REFUSED = " (next round refused, retrying)"
WAIT = " (logged, waiting for its day)"  # rotate.py: the round is logged, the next one waits for the picker's day
BASES = ["google/gemma-4-E2B-it", "ibm-granite/granite-4.2-3b", "LiquidAI/LFM3-1.7B",
         "Qwen/Qwen3.5-2B", "Qwen/Qwen2.5-1.5B-Instruct", "Qwen/Qwen3.5-0.8B"]


def kaggle(*args):
    """Run the kaggle CLI, return its stdout ('' on failure, after printing what Kaggle said)."""
    done = subprocess.run(["kaggle", *args], capture_output=True, text=True, timeout=600)
    if done.returncode:
        print("kaggle", args[0], args[1], "failed:", (done.stdout + done.stderr).strip()[-400:])
    return done.stdout if done.returncode == 0 else ""


def scores(text):
    """(base, sft, dpo) from a kernel log; any of them None when the run did not get that far."""
    base = re.search(r"base (\S+?)(?:\\n|\"|\s|$)", text)
    sft = re.search(r"SFT picks the right tool on ([\d.]+)%", text)
    dpo = re.search(r"DPO picks the right tool on ([\d.]+)%", text)
    return (base.group(1) if base else None, float(sft.group(1)) if sft else None, float(dpo.group(1)) if dpo else None)


def test_tag(text):
    """The hard set's name the kernel printed ("test set hard-1a2b3c4d"), or "easy" for a round before refresh_data."""
    found = re.search(r"test set (\S+?)(?:\\n|\"|\s|$)", text)
    return found.group(1) if found else "easy"


def line_score(line):
    """A logged round's better score (SFT or DPO), or None when it scored nothing."""
    got = [float(x) for x in re.findall(r"(?:sft|dpo)=([\d.]+)", line)]
    return max(got) if got else None


def is_best(lines, tag, score):
    """True when this score beats every earlier round scored on the same hard set (the first such round counts)."""
    if score is None or tag in ("easy", "unnamed"):
        return False
    prior = [line_score(x) for x in lines if f" test={tag} " in x + " "]
    return all(p is None or score > p for p in prior)


def ran_version(lines):
    """The kernel version the last push started ("next=v57" on the newest line), or "?" when it was not recorded."""
    found = re.search(r" next=v(\d+)", lines[-1]) if lines else None
    return found.group(1) if found else "?"


def next_round(lines):
    """(base, seed) for the next run: walk the rotation by how many rounds are logged, a new seed each lap."""
    n = len(lines)
    return BASES[n % len(BASES)], 100 + n


def pretrain_rows(seed):
    """How many recorded human steps this round learns before the task rows: none on even laps of the rotation, 600 on odd
    ones, so each base gets a round with and a round without them on the same hard set."""
    return 600 * ((seed - 100) // len(BASES) % 2)


def pretrained(text):
    """How many recorded steps the kernel really learned first, 0 when it printed none."""
    found = re.search(r"pretrain: (\d+) recorded steps", text)
    return int(found.group(1)) if found else 0


def family_map(seed):
    """Each tool's family (tools_agent.TOOL_FAMILIES) when this round trains two-step picking, {} when it does not: two laps
    off, then two on, so each base gets it both with and without the recorded steps."""
    if (seed - 100) // len(BASES) // 2 % 2 == 0:
        return {}
    sys.path.insert(0, os.path.join(ROOT, "app"))
    os.environ.setdefault("SAMANTHA_HEADLESS", "1")
    import tools  # noqa: F401  (first: tools.py imports tools_agent as it loads)
    import tools_agent
    return {tool: family for family, members in tools_agent.TOOL_FAMILIES.items() for tool in members}


def family_first(text):
    """1 when the kernel really trained her to name the family before the tool, else 0."""
    return int(bool(re.search(r"family first: [1-9]\d* tools", text)))


def learned_from(text):
    """(ratings, misses): how many of her saved ratings and labelled misses the kernel really trained on, 0 when it printed none."""
    found = re.search(r"learned from: (\d+) ratings, (\d+) misses", text)
    return (int(found.group(1)), int(found.group(2))) if found else (0, 0)


def unfed(lines, version):
    """Why the round that ran as this kernel version may not ship: it is not in the log, did not finish, or trained on none
    of her saved ratings or labelled misses. "" when it used both. A line with no counts is from before they were logged."""
    line = next((x for x in lines if f" v={version} " in x + " "), None)
    if line is None:
        return f"no round v={version} in the log"
    if " complete " not in line:
        return f"round v={version} did not finish"
    none = [name for name in ("ratings", "misses") if not re.search(rf" {name}=[1-9]", line)]
    return f"round v={version} trained on no {' and no '.join(none)}" if none else ""


WAYS = {"pretrain": "recorded steps", "family": "the family"}  # what a round can do first, by its field in the log


def compare(lines):
    """One line per base and hard set scored both ways, for each of WAYS: the mean score with it first, the mean without, and
    the gap, only between rounds that agree on the other one. Rounds that scored nothing are left out; a line with no
    pretrain= or family= is from before that stage existed, so it had none."""
    rounds = {}
    for line in lines:
        base, tag, score = re.search(r" base=(\S+)", line), re.search(r" test=(\S+)", line), line_score(line)
        if score is None or not base or not tag or tag.group(1) in ("easy", "unnamed"):
            continue
        on = {way: bool(re.search(rf" {way}=[1-9]", line)) for way in WAYS}
        for way in WAYS:
            also = "".join(f", both with {WAYS[w]} first" for w in WAYS if w != way and on[w])
            rounds.setdefault((base.group(1), tag.group(1), way, also), ([], []))[on[way]].append(score)
    out = []
    for (base, tag, way, also), (without, first) in rounds.items():
        if without and first:
            a, b = sum(first) / len(first), sum(without) / len(without)
            out.append(f"{base} on {tag}: {a:.1f} with {WAYS[way]} first ({len(first)} rounds), {b:.1f} without ({len(without)}), {a - b:+.1f}{also}")
    return out


def launch(base, seed):
    """Push kaggle_train.py with this base and seed baked in (a script kernel has no environment of its own)."""
    with tempfile.TemporaryDirectory() as d:
        src = open(os.path.join(ROOT, "training", "kaggle_train.py")).read()
        head = (f'import os\nos.environ.setdefault("BASE", "{base}")\nos.environ.setdefault("SEED", "{seed}")\n'
                f'os.environ.setdefault("PRETRAIN", "{pretrain_rows(seed)}")\n'
                f'os.environ.setdefault("FAMILIES", {json.dumps(family_map(seed))!r})\n'
                'os.environ.setdefault("SCORE_N", "500")\n')  # the whole hard set, not the first 200 rows
        open(os.path.join(d, "kernel.py"), "w").write(head + src)
        shutil.copy(os.path.join(HERE, "kernel-metadata.json"), d)
        return kaggle("kernels", "push", "-p", d)


def resume(lines):
    """(lines, retry): when the last line says Kaggle refused the next round, drop that note and retry the push
    without logging the old run again (its output is still the last finished run, so it would log twice)."""
    for mark in (REFUSED, WAIT):
        if lines and lines[-1].endswith(mark):
            return lines[:-1] + [lines[-1][: -len(mark)]], True
    return lines, False


def write(lines):
    """Save the round log."""
    with open(LOG, "w") as f:
        f.write("\n".join(lines) + "\n")


def main(may_launch=True):
    """Log the finished round, then start the next one when may_launch (rotate.py says it is the picker's day).
    Prints one line saying which; returns True only when a round was pushed."""
    status = kaggle("kernels", "status", KERNEL)
    if not status:
        return print("no answer from Kaggle (token or network): nothing logged")
    if re.search(r"RUNNING|QUEUED", status):
        return print("busy:", status.strip())
    lines, retry = resume(open(LOG).read().splitlines() if os.path.exists(LOG) else [])
    if not retry:
        with tempfile.TemporaryDirectory() as d:
            kaggle("kernels", "output", KERNEL, "-p", d, "-o", "--file-pattern", r".*\.log$")
            text = "".join(open(os.path.join(d, f), errors="replace").read() for f in os.listdir(d) if f.endswith(".log"))
        base, sft, dpo = scores(text)
        state, tag, ran = "error" if "ERROR" in status else "complete", test_tag(text), ran_version(lines)
        best = " best" if is_best(lines, tag, line_score(f"sft={sft} dpo={dpo}")) else ""
        ratings, misses = learned_from(text)
        lines.append(f"{time.strftime('%Y-%m-%d %H:%M', time.gmtime())} {state} base={base} sft={sft} dpo={dpo} pretrain={pretrained(text)} family={family_first(text)} ratings={ratings} misses={misses} test={tag} v={ran}{best}")
        print("\n".join([lines[-1], *compare(lines)]))
    if not may_launch:
        if not retry:
            write(lines[:-1] + [lines[-1] + WAIT])
        return print("picker: not its day, next round waits")
    base, seed = next_round(lines)
    pushed = launch(base, seed).strip()
    if "successfully pushed" not in pushed:
        lines[-1] += REFUSED  # weekly GPU quota or a push error: the next wake retries this push, it does not re-log
    else:
        found = re.search(r"[Vv]ersion (\d+)", pushed)
        lines[-1] += f" next=v{found.group(1) if found else '?'}"
    write(lines)
    print("launched" if not lines[-1].endswith(REFUSED) else "not launched", base, "seed", seed, "->", pushed[:120])
    return not lines[-1].endswith(REFUSED)


def demo():
    """Self-check of the log parsing and the rotation, no network."""
    log = '{"data": "7644 train rows, 80 valid rows, base Qwen/Qwen3.5-2B\\n"}{"data": "SFT picks the right tool on 91.5% of 200 held rows"}'
    assert scores(log) == ("Qwen/Qwen3.5-2B", 91.5, None), scores(log)
    assert scores("nothing") == (None, None, None)
    assert scores("DPO picks the right tool on 92.0%")[2] == 92.0
    assert next_round([]) == (BASES[0], 100) and next_round(["a"] * 7) == (BASES[1], 107)
    a = "2026-12-02 13:52 complete base=x sft=96.0 dpo=96.0"
    assert resume([a]) == ([a], False) and resume(["b", a + REFUSED]) == (["b", a], True)
    assert next_round(resume([a + REFUSED])[0]) == next_round([a])  # a retry pushes the same base and seed
    assert resume([a + WAIT]) == ([a], True)  # a round logged on another track's day is not logged again
    assert test_tag('{"data": "test set hard-1a2b3c4d\\n"}') == "hard-1a2b3c4d" and test_tag("x") == "easy"
    h = "2026-12-10 01:00 complete base=x sft=60.0 dpo=62.5 test=hard-1 v=58 best next=v59"
    assert line_score(h) == 62.5 and line_score("base=x sft=None dpo=None") is None
    assert is_best([], "hard-1", 50.0) and is_best([h], "hard-1", 63.0) and not is_best([h], "hard-1", 62.5)
    assert is_best([h], "hard-2", 10.0) and not is_best([h], "easy", 99.0)  # another set starts its own record
    assert ran_version([h]) == "59" and ran_version([a]) == "?" and ran_version([]) == "?"
    lap = len(BASES)
    assert [pretrain_rows(next_round(["a"] * n)[1]) for n in (0, lap - 1, lap, 2 * lap - 1, 2 * lap)] == [0, 0, 600, 600, 0]
    assert pretrained('{"data": "pretrain: 587 recorded steps\\n"}') == 587 and pretrained("x") == 0
    assert line_score(h.replace(" test=", " pretrain=600 test=")) == 62.5  # the count is never read as a score
    p = h.replace(" test=", " pretrain=600 test=").replace("62.5", "64.5")
    assert compare([h, p]) == ["x on hard-1: 64.5 with recorded steps first (1 rounds), 62.5 without (1), +2.0"], compare([h, p])
    failed = "2026-12-10 01:00 error base=x sft=None dpo=None pretrain=600 test=hard-1 v=60"
    assert compare([h, failed]) == compare([h, p.replace("hard-1", "hard-2")]) == compare([a, p]) == []  # no fair pair yet
    assert [bool(family_map(next_round(["a"] * n)[1])) for n in (0, 2 * lap - 1, 2 * lap, 4 * lap - 1, 4 * lap)] == [False, False, True, True, False]
    assert family_map(100 + 2 * lap)["find_file"] == "files"
    assert family_first('{"data": "family first: 150 tools\\n"}') == 1 and family_first("family first: 0 tools") == family_first("x") == 0
    assert learned_from('{"data": "learned from: 12 ratings, 30 misses\\n"}') == (12, 30) and learned_from("x") == (0, 0)
    assert line_score(h.replace(" test=", " ratings=120 misses=300 test=")) == 62.5  # nor are these counts
    fed = h.replace(" test=", " ratings=12 misses=30 test=")
    assert unfed([a, fed], "58") == "" and unfed([fed], "59") == "no round v=59 in the log"  # next=v59 has not run yet
    assert unfed([h], "58") == "round v=58 trained on no ratings and no misses"
    assert unfed([fed.replace("misses=30", "misses=0")], "58") == "round v=58 trained on no misses"
    assert unfed([fed.replace("complete", "error")], "58") == "round v=58 did not finish"
    f = h.replace(" test=", " pretrain=0 family=1 test=").replace("62.5", "66.5")
    assert compare([h, f]) == ["x on hard-1: 66.5 with the family first (1 rounds), 62.5 without (1), +4.0"], compare([h, f])
    both = p.replace(" test=", " family=1 test=")
    assert compare([p, both]) == ["x on hard-1: 64.5 with the family first (1 rounds), 64.5 without (1), +0.0, both with recorded steps first"]
    assert compare([h, both]) == []  # two things changed at once: not a fair pair
    print("nightly ok")


if __name__ == "__main__":
    if "--compare" in sys.argv:
        print("\n".join(compare(sys.stdin.read().splitlines())) or "no base has been scored both ways on one hard set yet")
    elif "--used" in sys.argv:
        ran = sys.argv[sys.argv.index("--used") + 1].lstrip("v")
        sys.exit(unfed(sys.stdin.read().splitlines(), ran) or print(f"round v={ran} trained on her ratings and her misses"))
    else:
        demo() if "--check" in sys.argv else main()
