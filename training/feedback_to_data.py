"""Turns real feedback into picker training rows, in the exact shape gen_hands_data.py writes: a system
prompt, the user's words, and the tool call the picker should have made.

A down with a correction is retargeted at what the correction actually asks for, found by running it through
the real router (tools.plan), never guessed. An up just confirms the tool she already picked was right. Both
are deduped by the query's own words, and never a phrasing eval/actions.py's CASES, eval/basic_questions.py's
CASES or eval/hands.py's own test set (hands-data/test.jsonl) already use: the roadmap's "never copy a test
case into training", the same rule gen_hands_data.py follows.

Preference pairs: each "wrong, I meant X" is also a pair, the call she made (rejected) against the call the correction
asks for (chosen), for the DPO stage in training/kaggle_train.py. They are written to pairs.jsonl only once there are
PAIR_MIN of them, so a DPO run never trains on a handful of rows.

Misses: each command she noted she could not do (~/.samantha/misses.jsonl) becomes a row in misses.jsonl beside the
others when today's router knows the sentence. The rest are only counted: they need a label by hand.

Not run automatically. Read the output, then retrain by hand.

Run: python3 training/feedback_to_data.py [--in ~/.samantha/feedback.jsonl] [--misses ~/.samantha/misses.jsonl] [--out hands-data/feedback.jsonl]
"""
import json
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIR_MIN = 60  # the roadmap's bar: DPO waits until there are this many preference pairs
sys.path.insert(0, os.path.join(REPO, "app"))
sys.path.insert(0, os.path.join(REPO, "eval"))
sys.path.insert(0, os.path.join(REPO, "training"))
os.environ.setdefault("SAMANTHA_HEADLESS", "1")


def _flag(name, default=None):
    """One command-line flag's value, or a default."""
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def reserved_phrases():
    """Every phrasing an eval already owns, lowercased and stripped of trailing punctuation, that training must
    never see."""
    from actions import CASES
    out = {c[0].lower().rstrip(".?!") for c in CASES}
    try:
        from basic_questions import CASES as QUESTIONS
        out |= {q[0].lower().rstrip(".?!") for q in QUESTIONS}
    except ImportError:
        pass
    test_path = os.path.join(REPO, "hands-data", "test.jsonl")
    if os.path.exists(test_path):
        for line in open(test_path):
            m = json.loads(line)["messages"]
            out.add(m[1]["content"].lower().rstrip(".?!"))
    return out


def _call(tool, arg):
    """Format a tool pick as the picker's own JSON, gen_hands_data.py's exact shape."""
    return json.dumps({"tool": tool, "arg": arg})


def _row(system, text, call):
    """One training row, gen_hands_data.py's exact JSONL shape."""
    return json.dumps({"messages": [{"role": "system", "content": system}, {"role": "user", "content": text},
                                     {"role": "assistant", "content": call}]})


def _retarget(correction):
    """The (tool, arg) a correction asks for, found by running it through the real router, or None when it names no
    real command."""
    import tools
    picked = tools.plan(correction)
    if not picked:
        return None
    tool, args = picked[0]
    return tool, (args[0] if args else "")


def _picked(entry):
    """The (tool, arg) she ran on a rated turn, tool None for a plain answer. The log splits an argument at its commas
    ("buy milk, eggs"), so it is put back together when the user's own sentence holds it whole."""
    tool, args = entry.get("tool") or None, entry.get("args") or []
    query = (entry.get("query") or "").lower()
    for arg in (", ".join(args), ",".join(args)):
        if all(part in query for part in arg.lower().split("\t")):  # a tab joins the two halves of a two-part argument
            break
    else:
        arg = args[0]
    return (None if tool == "answer" else tool), arg


def read_feedback(path):
    """Every line of feedback.jsonl that actually parses."""
    if not os.path.exists(path):
        return []
    out = []
    for line in open(path):
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def build(entries):
    """Feedback entries into deduped, eval-safe training rows."""
    from gen_hands_data import SYSTEM

    reserved = reserved_phrases()
    rows, seen = [], set()
    for e in entries:
        query = (e.get("query") or "").strip()
        key = query.lower().rstrip(".?!")
        if not query or key in seen or key in reserved:
            continue
        rating = e.get("rating")
        if not rating:
            continue
        if rating < 0:
            correction = (e.get("correction") or "").strip()
            if not correction:
                continue  # a down with no correction says what was wrong, never what was right: nothing to learn
            got = _retarget(correction)
            if not got:
                continue  # the correction itself does not name a real command: no honest label to give it
            tool, arg = got
        else:
            tool, arg = _picked(e)
        rows.append(_row(SYSTEM, query, _call(tool, arg)))
        seen.add(key)
    return rows


def build_misses(entries):
    """(rows, unlabelled): the commands she could not do as deduped, eval-safe training rows, labelled by the real router,
    and how many it cannot label. A sentence the router now gives to a tool no model may pick gives no row and is not
    counted: there is nothing to teach the picker."""
    import tools
    from gen_hands_data import SYSTEM

    reserved = reserved_phrases()
    rows, seen, unlabelled = [], set(), 0
    for e in entries:
        query = (e.get("query") or "").strip()
        key = query.lower().rstrip(".?!")
        if not query or key in seen or key in reserved:
            continue
        seen.add(key)
        got = _retarget(query)
        if not got:
            unlabelled += 1
        elif got[0] in tools.model_tools():
            rows.append(_row(SYSTEM, query, _call(*got)))
    return rows, unlabelled


def build_pairs(entries):
    """Each "wrong, I meant X" as a preference pair for DPO: the call she made (rejected) and the call the correction
    asks for (chosen), in kaggle_train.py's {"messages", "chosen", "rejected"} shape. Ups, and downs with no correction,
    give no pair: they name no better call. Deduped by query and eval-safe, the same as build()."""
    from gen_hands_data import SYSTEM

    reserved = reserved_phrases()
    pairs, seen = [], set()
    for e in entries:
        query = (e.get("query") or "").strip()
        key = query.lower().rstrip(".?!")
        if not query or key in seen or key in reserved or not (e.get("rating") or 0) < 0:
            continue
        correction = (e.get("correction") or "").strip()
        got = _retarget(correction) if correction else None
        if not got:
            continue
        tool, arg = got
        bad, bad_arg = _picked(e)
        if (tool, arg) == (bad, bad_arg):
            continue  # she picked the very call the correction asks for: there is no preference to learn
        pairs.append({"messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": query}],
                      "chosen": _call(tool, arg), "rejected": _call(bad, bad_arg)})
        seen.add(key)
    return pairs


def write_pairs(pairs, path):
    """Write the pairs to path, one JSON row each, but only once there are PAIR_MIN of them. Returns how many were
    written, 0 when there are too few."""
    if len(pairs) < PAIR_MIN:
        return 0
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write("\n".join(json.dumps(p) for p in pairs) + "\n")
    return len(pairs)


def main():
    """Read feedback.jsonl, write picker training rows. Never run automatically; a retrain is by hand."""
    src = _flag("--in", os.path.expanduser(os.environ.get("SAMANTHA_FEEDBACK", "~/.samantha/feedback.jsonl")))
    dst = _flag("--out", os.path.join(REPO, "hands-data", "feedback.jsonl"))
    entries = read_feedback(src)
    rows = build(entries)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "w") as f:
        f.write("\n".join(rows) + ("\n" if rows else ""))
    print(f"feedback_to_data: {len(rows)} rows -> {dst}")
    pairs, pairs_dst = build_pairs(entries), os.path.join(os.path.dirname(dst), "pairs.jsonl")
    written = write_pairs(pairs, pairs_dst)
    print(f"feedback_to_data: {written} preference pairs -> {pairs_dst}" if written else
          f"feedback_to_data: {len(pairs)} preference pairs, need {PAIR_MIN} before DPO: none written")
    missed_src = _flag("--misses", os.path.expanduser(os.environ.get("SAMANTHA_MISSES", "~/.samantha/misses.jsonl")))
    missed, unlabelled = build_misses(read_feedback(missed_src))
    missed_dst = os.path.join(os.path.dirname(dst), "misses.jsonl")
    with open(missed_dst, "w") as f:
        f.write("\n".join(missed) + ("\n" if missed else ""))
    print(f"feedback_to_data: {len(missed)} misses -> {missed_dst}, {unlabelled} more need a label by hand")


if __name__ == "__main__":
    main()
