"""Refresh the Kaggle samantha-hands dataset before a round, so each round is scored on something hard and trains on
everything new, with no leaks between the two.

- test.jsonl becomes a fixed hard set: HARD_N rows drawn with a fixed seed from the retired blind sets
  (eval/heldout*.jsonl, never the sealed ones). The old test set was the generator's own held-out templates, which
  every base scored 96 to 98 percent on, so no round could show a gain.
- train.jsonl keeps every row already in the dataset, adds the repo's teacher batches (training/teacher_batches,
  filtered by extra_to_data.keep), and drops any row whose sentence is in the hard set. valid and pairs drop those too.
  Old rows that taught "what's on github.com" as agent go as well: it is one step, read_page's (ONE_STEP).
- manifest.json names the hard set by a hash of its rows, so the nightly log only compares rounds scored on the
  same set.

    python3 training/kaggle/refresh_data.py DIR   # DIR holds the downloaded dataset; prints "changed" or "same"
    python3 training/kaggle/refresh_data.py DIR --feedback hands-data   # also add her rated turns and noted misses (by hand, opt in)
    python3 training/kaggle/refresh_data.py --check
"""
import glob
import hashlib
import json
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(REPO, d) for d in ("app", "eval", "training")]
os.environ.setdefault("SAMANTHA_HEADLESS", "1")
SEALED = ("heldout4", "heldout7")  # never read, never trained on
APART = ("heldout_macapps",)  # blind sets with their own score: in the hard set they would change it, and no round could be compared with an older one
HARD_N, HARD_SEED = 500, 15
FILES = ("train.jsonl", "valid.jsonl", "test.jsonl", "pairs.jsonl", "manifest.json")
# "what's on github.com", with nothing joined to it ("... and then ...", "... after that ...")
ONE_STEP = re.compile(r"^(?!.*\b(?:then|that|followed)\b).*\bwhat'?s (?:new )?on (?:[\w-]+\.)+[a-z]{2,}\b", re.I)


def norm(text):
    """A sentence reduced to lowercase words, the same key extra_to_data dedupes on."""
    import extra_to_data
    return extra_to_data.norm(text)


def user_text(row):
    """The user's sentence in a {"messages": [...]} row (train, valid, test or a DPO pair), or '' if there is none."""
    users = [m.get("content", "") for m in row.get("messages", []) if m.get("role") == "user"]
    return users[-1] if users else ""


def blind_sets():
    """The retired blind set files, sealed ones and the ones scored apart left out, in a fixed order."""
    return sorted(f for f in glob.glob(os.path.join(REPO, "eval", "heldout*.jsonl"))
                  if not any(s + ".jsonl" == os.path.basename(f) for s in SEALED + APART))


def hard_rows(n=HARD_N, seed=HARD_SEED):
    """A fixed sample of blind set rows as chat rows: the wanted tool (or null) and the set's argument hint.
    Rows whose tool no longer exists are left out; the same files give the same rows every time."""
    import tools
    from tools import HANDS_SYSTEM
    seen, pool = set(), []
    for path in blind_sets():
        for line in open(path):
            r = json.loads(line)
            key, tool = norm(r["text"]), r.get("tool")
            if key in seen or (tool is not None and tool not in tools.TOOLS):
                continue
            seen.add(key)
            call = json.dumps({"tool": tool, "arg": r.get("arg_hint", "") if tool else ""})
            pool.append({"messages": [{"role": "system", "content": HANDS_SYSTEM}, {"role": "user", "content": r["text"]},
                                      {"role": "assistant", "content": call}]})
    random.Random(seed).shuffle(pool)
    return pool[:n]


def teacher_rows(seen, misses=False):
    """Picker rows from training/teacher_batches that pass extra_to_data.keep; `seen` grows with each kept sentence.
    With misses, only the batches named misses*.jsonl (her labelled misses); without, only the others."""
    from extra_to_data import keep
    out = []
    for path in sorted(glob.glob(os.path.join(REPO, "training", "teacher_batches", "*.jsonl"))):
        if os.path.basename(path).startswith("misses") != misses:
            continue
        for line in open(path):
            row, _ = keep(json.loads(line), seen)
            if row:
                out.append(row)
    return out


def settle(train, rows, mark):
    """(train, new): each of these rows' sentences has their answer in train, and "from": mark. A train row that gives one
    of them another answer is dropped; the rows whose sentence train then lacks come back as new."""
    said = {norm(user_text(r)): r["messages"][-1]["content"] for r in rows}
    train = [r for r in train if said.get(norm(user_text(r)), r["messages"][-1]["content"]) == r["messages"][-1]["content"]]
    train = [{**r, "from": mark} if norm(user_text(r)) in said else r for r in train]
    have = {norm(user_text(r)) for r in train}
    return train, [{**r, "from": mark} for r in rows if norm(user_text(r)) not in have]


def read_rows(path):
    """Rows of a jsonl file, [] when it is missing; a malformed line is skipped, not fatal."""
    rows = []
    for line in open(path) if os.path.exists(path) else []:
        try:
            rows.append(json.loads(line))
        except ValueError:
            continue
    return rows


def fingerprint(d):
    """A hash of the dataset files in d, to tell whether a refresh changed anything."""
    h = hashlib.sha256()
    for name in FILES:
        p = os.path.join(d, name)
        h.update(name.encode() + (open(p, "rb").read() if os.path.exists(p) else b"-"))
    return h.hexdigest()


def fed_rows(path, seen, train=True):
    """Rows of a file training/feedback_to_data.py wrote (her rated turns), kept when their sentence is new to `seen`,
    which grows with each kept one. A train row whose pick the guard would refuse is dropped, as gen_hands_data.py
    drops it. A missing file gives []."""
    import tools
    out = []
    for r in read_rows(path):
        key = norm(user_text(r))
        if not key or key in seen:
            continue
        if train:
            pick = json.loads(r["messages"][-1]["content"])
            if pick["tool"] and not tools._sound(pick["tool"], pick["arg"], user_text(r)):
                continue
        seen.add(key)
        out.append(r)
    return out


def refresh(d, hard=None, extra=None, feedback=None, misses=None):
    """Rewrite the dataset in d in place. Returns (changed, manifest). `hard`, `extra` and `misses` override the repo's rows
    (the self-check passes its own). `feedback` is a folder of training/feedback_to_data.py's output (feedback.jsonl,
    pairs.jsonl, misses.jsonl), or None: only then are her rated turns and noted misses added, and never by the nightly job, which has no such folder.
    A rated turn or a labelled miss replaces a train row that gives its sentence another answer, so a correction is never
    lost to the old one; a rating wins over a miss. They are marked "from": "rating" or "miss", which later refreshes keep,
    so the kernel can count what it learned from."""
    from feedback_to_data import reserved_phrases
    before = fingerprint(d)
    hard = hard_rows() if hard is None else hard
    held = {norm(user_text(r)) for r in hard}
    leak = lambda rows: [r for r in rows if norm(user_text(r)) not in held]  # noqa: E731
    train = [r for r in leak(read_rows(os.path.join(d, "train.jsonl")))
             if not ('"tool": "agent"' in r["messages"][-1]["content"] and ONE_STEP.search(user_text(r)))]
    owned = held | {norm(t) for t in reserved_phrases()}
    for path in glob.glob(os.path.join(REPO, "eval", "heldout*.jsonl")):
        owned |= {norm(json.loads(line)["text"]) for line in open(path)}
    pairs, fed, fed_pairs = leak(read_rows(os.path.join(d, "pairs.jsonl"))), [], []
    if feedback:
        # a pair's sentence is often a train row already (her rating, added earlier), so only evals and old pairs rule it out
        fed_pairs = fed_rows(os.path.join(feedback, "pairs.jsonl"), owned | {norm(user_text(r)) for r in pairs}, train=False)
        fed = fed_rows(os.path.join(feedback, "feedback.jsonl"), set(owned))
    train, new = settle(train, fed, "rating")
    rated = owned | {norm(user_text(r)) for r in train + new if r.get("from") == "rating"}
    if misses is None:
        misses = teacher_rows(set(rated), misses=True) if extra is None else []
    if feedback:  # a miss labelled by hand wins over the router's label for the same sentence
        misses = misses + fed_rows(os.path.join(feedback, "misses.jsonl"), rated | {norm(user_text(r)) for r in misses})
    train, missed = settle(train, [r for r in misses if norm(user_text(r)) not in rated], "miss")
    new += missed
    seen = {norm(user_text(r)) for r in train + new} | owned
    new += teacher_rows(seen) if extra is None else [r for r in extra if norm(user_text(r)) not in seen]
    tag = "hard-" + hashlib.sha256("".join(json.dumps(r) for r in hard).encode()).hexdigest()[:8]
    out = {"train.jsonl": train + new, "valid.jsonl": leak(read_rows(os.path.join(d, "valid.jsonl"))), "test.jsonl": hard}
    if os.path.exists(os.path.join(d, "pairs.jsonl")) or fed_pairs:
        out["pairs.jsonl"] = pairs + fed_pairs
    for name, rows in out.items():
        with open(os.path.join(d, name), "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
    manifest = {"test": tag, "test_rows": len(hard), "train_rows": len(out["train.jsonl"])}
    with open(os.path.join(d, "manifest.json"), "w") as f:
        json.dump(manifest, f, sort_keys=True)
    return fingerprint(d) != before, dict(manifest, added=len(new))


def demo():
    """Self-check, no network: the hard set is fixed and unsealed, leaks are dropped, a second refresh changes nothing."""
    import tempfile
    a, b = hard_rows(), hard_rows()
    assert a == b and len(a) == HARD_N, "the hard set must be the same every time"
    assert not any(os.path.basename(f)[:-6] in SEALED for f in blind_sets()), "a sealed set was read"
    row = lambda t, c: {"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": t}, {"role": "assistant", "content": c}]}  # noqa: E731
    hard = [row("open the pod bay doors", '{"tool": null, "arg": ""}')]
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "train.jsonl"), "w") as f:
            f.write(json.dumps(row("Open the pod bay doors!", "x")) + "\n" + json.dumps(row("set a timer for 5 minutes", "y")) + "\n")
        changed, m = refresh(d, hard=hard, extra=[row("whats the battery at", "z"), row("set a timer for 5 minutes", "y")])
        texts = [user_text(r) for r in read_rows(os.path.join(d, "train.jsonl"))]
        assert changed and texts == ["set a timer for 5 minutes", "whats the battery at"], texts
        assert m["test"].startswith("hard-") and m["added"] == 1 and m["test_rows"] == 1
        assert refresh(d, hard=hard, extra=[])[0] is False, "a second refresh with nothing new must not publish"
    with tempfile.TemporaryDirectory() as d:
        job = '{"tool": "agent", "arg": ""}'
        with open(os.path.join(d, "train.jsonl"), "w") as f:
            f.writelines(json.dumps(row(t, job)) + "\n" for t in ("hey what's new on x.com pls", "what's on x.com and then mute it"))
        refresh(d, hard=hard, extra=[])
        texts = [user_text(r) for r in read_rows(os.path.join(d, "train.jsonl"))]
        assert texts == ["what's on x.com and then mute it"], "only the one-step ask stops being agent"
    with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as fb:
        with open(os.path.join(fb, "feedback.jsonl"), "w") as f:
            f.write(json.dumps(row("that was a lovely idea", '{"tool": null, "arg": ""}')) + "\n"
                    + json.dumps(row("open the pod bay doors", '{"tool": null, "arg": ""}')) + "\n")  # held-out: dropped
        with open(os.path.join(fb, "pairs.jsonl"), "w") as f:
            f.write(json.dumps({"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": "that was a lovely idea"}],
                                "chosen": '{"tool": null, "arg": ""}', "rejected": '{"tool": "open_app", "arg": "x"}'}) + "\n")
        _, m = refresh(d, hard=hard, extra=[], feedback=fb)
        assert [user_text(r) for r in read_rows(os.path.join(d, "train.jsonl"))] == ["that was a lovely idea"]
        assert len(read_rows(os.path.join(d, "pairs.jsonl"))) == 1 and m["added"] == 1
        os.remove(os.path.join(d, "pairs.jsonl"))
        with open(os.path.join(d, "train.jsonl"), "w") as f:
            f.write(json.dumps(row("That was a lovely idea!", '{"tool": "open_app", "arg": "x"}')) + "\n")
        refresh(d, hard=hard, extra=[], feedback=fb)
        kept = [r["messages"][-1]["content"] for r in read_rows(os.path.join(d, "train.jsonl"))]
        assert kept == ['{"tool": null, "arg": ""}'], "a correction must replace the old answer"
        assert len(read_rows(os.path.join(d, "pairs.jsonl"))) == 1, "a sentence already in train must still give its pair"
        assert refresh(d, hard=hard, extra=[], feedback=fb)[0] is False, "the same ratings twice must not publish"
        assert refresh(d, hard=hard, extra=[])[0] is False, "the nightly refresh must keep her ratings as they are"
        assert [r.get("from") for r in read_rows(os.path.join(d, "train.jsonl"))] == ["rating"], "a rated row must stay marked"
        with open(os.path.join(d, "train.jsonl"), "w") as f:
            f.write(json.dumps(row("that was a lovely idea", '{"tool": null, "arg": ""}')) + "\n")
        refresh(d, hard=hard, extra=[], feedback=fb)
        assert [r.get("from") for r in read_rows(os.path.join(d, "train.jsonl"))] == ["rating"], "a rating added before marks existed gets one"
        miss = [row("That was a lovely idea", '{"tool": "say", "arg": ""}'), row("whats the battery at", '{"tool": "battery", "arg": ""}'),
                row("how full is the disk", '{"tool": "disk_space", "arg": ""}'), hard[0]]
        with open(os.path.join(d, "train.jsonl"), "a") as f:
            f.write(json.dumps(row("Whats the battery at?", '{"tool": "uptime", "arg": ""}')) + "\n")
        refresh(d, hard=hard, extra=[], misses=miss)
        got = [(user_text(r), json.loads(r["messages"][-1]["content"])["tool"], r.get("from")) for r in read_rows(os.path.join(d, "train.jsonl"))]
        assert got == [("that was a lovely idea", None, "rating"), ("whats the battery at", "battery", "miss"),
                       ("how full is the disk", "disk_space", "miss")], got  # the old answer goes, a rating and the hard set stay
        assert refresh(d, hard=hard, extra=[], misses=miss)[0] is False, "the same misses twice must not publish"
        with open(os.path.join(d, "train.jsonl"), "w") as f:
            f.write(json.dumps(miss[1]) + "\n")
        refresh(d, hard=hard, extra=[], misses=miss[1:2])
        assert [r.get("from") for r in read_rows(os.path.join(d, "train.jsonl"))] == ["miss"], "a miss already in train is still counted"
        with open(os.path.join(fb, "misses.jsonl"), "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in (row("go ahead and toss a coin please", '{"tool": "flip_coin", "arg": ""}'), miss[0], hard[0]))
        refresh(d, hard=hard, extra=[], feedback=fb)
        got = {user_text(r): r.get("from") for r in read_rows(os.path.join(d, "train.jsonl"))}
        assert got == {"whats the battery at": "miss", "that was a lovely idea": "rating", "go ahead and toss a coin please": "miss"}, got
        assert refresh(d, hard=hard, extra=[])[0] is False, "the nightly refresh must keep her misses as they are"
    print("refresh_data ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        demo()
    else:
        fb = sys.argv[sys.argv.index("--feedback") + 1] if "--feedback" in sys.argv else None
        changed, manifest = refresh(sys.argv[1], feedback=fb)
        print("changed" if changed else "same", json.dumps(manifest, sort_keys=True))
