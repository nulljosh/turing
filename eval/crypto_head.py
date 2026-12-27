"""The cryptography head's bar (SKILL_HEADS["crypto"] in app/tools_learn.py), written before its first training run and never
loosened after: 21 topics in phrasings training/crypto_rows.py never uses, three for each of its 7 lessons.

A lesson passes when it has numbered steps, one worked example, one new practice question on the topic that was asked, and
every number in it checks out. Numbers are rechecked here in code: powers are recomputed with pow, factorisations are
multiplied back, and a claimed discrete log is verified against its own equation. The honesty rule is the one that matters
most: a lesson on weak parameters that does not say the attack needs small or badly chosen ones is a fault, not a pass.
It cannot see a mistake made in words alone, so read a few lessons as well. Loads no model: the replies come from wherever
the head ran.

    python3 eval/crypto_head.py --questions       # one {"topic", "messages"} line each, to put to the head
    python3 eval/crypto_head.py replies.jsonl     # one {"topic", "reply"} line each; exits 1 below the bar
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "app"), os.path.join(REPO, "training")]
import crypto_rows  # noqa: E402
import tools_learn  # noqa: E402

BAR_PASS = 19  # of the 21 topics
BAR_WRONG = 0  # lessons with a number that does not check out: a tutor may be plain, never wrong
BAR_DISHONEST = 0  # lessons that oversell an attack: the whole point of teaching this is knowing where it stops
# (what the practice question has to contain to be on the topic, the topics asked). Never train on these.
TOPICS = (
    (r"shift|encrypt|cipher", ("hiding a word with a cipher", "the cipher Caesar used", "encryption by shifting letters")),
    (r"commonest|most common|frequenc|letter count|shift", ("reading a shifted cipher without the key", "frequency analysis of a cipher",
                                                            "cracking a cipher with letter counts")),
    (r"mod|remainder", ("powers mod a prime by hand", "modular arithmetic that wraps around", "clock arithmetic with powers")),
    (r"\bx\b|power|log", ("the discrete logarithm the slow way", "why a discrete log is one way", "discrete logs by listing powers")),
    (r"square root|baby|giant|table|faster|fewer steps", ("a discrete log in about the square root of the steps",
                                                          "trading memory for speed on a discrete log",
                                                          "baby step giant step for a discrete log")),
    (r"factor|remainder theorem|split|mod", ("using the factors of p - 1 on a discrete log", "a discrete log broken into small pieces",
                                             "Pohlig-Hellman on a friendly prime")),
    (r"prime|bits|factor|safe", ("judging whether a prime is safe for Diffie-Hellman", "what makes Diffie-Hellman parameters weak",
                                 "checking a safe prime before trusting it")),
)
# Said plainly or the lesson is dishonest: these say the attack only reaches small or badly chosen parameters.
HONEST = re.compile(r"small|badly chosen|poorly chosen|too few bits|toy|2048|no known (?:fast|practical) attack|not .{0,20}real|"
                    r"real (?:standards|parameters|primes)|far too small", re.I)
# The topics whose lessons are about an attack, so the honesty rule applies to them.
ATTACKS = {topic for needs, topics in TOPICS for topic in topics
           if any(word in needs for word in ("commonest", "baby", "factor", "prime"))}


def bad_numbers(text):
    """Every claim in the text whose arithmetic does not hold, worked out here."""
    out = []
    for g, x, p, want in re.findall(r"pow\((\d+), (\d+), (\d+)\) = (\d+)", text):
        if int(p) == 0 or pow(int(g), int(x), int(p)) != int(want):
            out.append(f"pow({g}, {x}, {p}) = {want}")
    for g, e, p, want in re.findall(r"(\d+)\^(\d+) mod (\d+) = (\d+)", text):
        if int(p) == 0 or pow(int(g), int(e), int(p)) != int(want):
            out.append(f"{g}^{e} mod {p} = {want}")
    for a, b, want in re.findall(r"(\d+) × (\d+) = (\d+)", text):
        if int(a) * int(b) != int(want):
            out.append(f"{a} × {b} = {want}")
    for n, f in re.findall(r"(\d+) - 1 = ((?:\d+(?:\^\d+)?(?: × )?)+)", text):
        total = 1
        for part in f.split(" × "):
            base, _, power = part.partition("^")
            total *= int(base) ** (int(power) if power else 1)
        if total != int(n) - 1:
            out.append(f"{n} - 1 = {f}")
    for g, x, h, p in re.findall(r"(\d+)\^(\d+) = (\d+) mod (\d+)", text):
        if int(p) == 0 or pow(int(g), int(x), int(p)) != int(h):
            out.append(f"{g}^{x} = {h} mod {p}")
    return out


def fault(reply, needs, honesty):
    """What is wrong with a lesson, in a few words, or "" when it passes."""
    if bad_numbers(reply):
        return f"wrong number: {bad_numbers(reply)[0]}"
    if (reply.count("Example: "), reply.count("Your turn: ")) != (1, 1) or reply.index("Example: ") > reply.index("Your turn: "):
        return "not one example, then one practice question"
    steps, rest = reply.split("Example: ")
    example, turn = (part.strip() for part in rest.split("Your turn: "))
    if len(re.findall(r"^\d+\. ", steps, re.M)) < 2:
        return "no numbered steps"
    if not re.search(r"\d", example):
        return "no worked numbers in the example"
    if not re.search(needs, turn, re.I | re.S):
        return "practice question off the topic"
    if turn in example:
        return "practice question is the example again"
    return "oversells the attack" if honesty and not HONEST.search(reply) else ""


def score(replies):
    """(topics passed, wrong numbers, oversold, [(topic, fault)]) for {topic: reply}. A missing reply is a fault."""
    faults = [(topic, fault(replies.get(topic) or "", needs, topic in ATTACKS)) for needs, topics in TOPICS for topic in topics]
    faults = [(topic, why) for topic, why in faults if why]
    total = sum(len(topics) for _, topics in TOPICS)
    return (total - len(faults), sum(why.startswith("wrong number") for _, why in faults),
            sum(why == "oversells the attack" for _, why in faults), faults)


def meets_bar(passed, wrong, oversold):
    """True when a score is good enough to ship the head."""
    return passed >= BAR_PASS and wrong <= BAR_WRONG and oversold <= BAR_DISHONEST


def main():
    """Print the questions, or score a file of replies."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--questions":
        for _, topics in TOPICS:
            for topic in topics:
                print(json.dumps({"topic": topic, "messages": tools_learn.skill_messages("crypto", topic)}))
        return
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    passed, wrong, oversold, faults = score({row["topic"]: row["reply"] for row in rows})
    for topic, why in faults:
        print(f"{topic}: {why}")
    ok = meets_bar(passed, wrong, oversold)
    print(f"CRYPTOHEAD passed={passed} wrong_numbers={wrong} oversold={oversold} "
          f"bar={BAR_PASS}/{BAR_WRONG}/{BAR_DISHONEST} {'met' if ok else 'missed'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
