"""Training rows for her regular expression head (SKILL_HEADS["regex"] in app/tools_learn.py): short lessons on character
classes, quantifiers, anchors, groups, capturing, escaping and greedy against lazy.

This is the strictest checker of the three heads, because a lesson's own pattern is run against its own examples: a pattern
that does not do what the lesson says cannot be kept. Claims are written in three shapes, and `wrong_patterns` parses each
back out of the text and runs it.

    `PAT` matches "a" and "b", but not "c" or "d".     the whole string, re.fullmatch
    `PAT` finds "x" in "some sentence".                the first hit, re.search(...).group(0)
    `PAT` takes "y" out of "some sentence".            the first group, re.search(...).group(1)

A pattern from a model is not trusted: `risky` refuses a quantified group that holds its own quantifier, the shape that
backtracks forever ("(a+)+b" against thirty a's never returns), and nothing is compiled before that check passes. Test
strings stay short for the same reason.

    python3 training/regex_rows.py    # writes data/regex-head/train.jsonl and valid.jsonl, for the head's training run
"""
import json
import os
import random
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import tools_learn  # noqa: E402

OUT = os.path.join(REPO, "data", "regex-head")
TRAIN_EACH, VALID_EACH = 80, 8  # rows per topic
MAX_PATTERN, MAX_SUBJECT = 120, 60  # a pattern or a test string past these is not run
CLASSES = {r"\d": "a digit", r"[a-z]": "a lowercase letter", r"[A-Z]": "a capital letter", r"\w": "a letter, digit or underscore"}
COUNTS = {2: "two", 3: "three", 4: "four", 5: "five"}
# A claim may end in a full stop or carry on after a comma ("..., swallowing both tags."): either way it is run. The greedy
# lesson's claims ended in a comma and went unchecked until 2026-12-27, which is exactly what this checker exists to stop.
MATCHES = re.compile(r'`([^`\n]+)` matches "([^"\n]*)" and "([^"\n]*)", but not "([^"\n]*)" or "([^"\n]*)"(?=[.,])')
FINDS = re.compile(r'`([^`\n]+)` finds "([^"\n]*)" in "([^"\n]*)"(?=[.,])')
TAKES = re.compile(r'`([^`\n]+)` takes "([^"\n]*)" out of "([^"\n]*)"(?=[.,])')


def risky(pattern):
    """True when a pattern could backtrack forever: a quantified group that holds a quantifier of its own, or one too long
    to have come from a lesson. Checked before the pattern is ever compiled."""
    if len(pattern) > MAX_PATTERN:
        return True
    depth, bodies = 0, [""]
    for i, c in enumerate(pattern):
        if c == "(" and (i == 0 or pattern[i - 1] != "\\"):
            depth += 1
            bodies.append("")
        elif c == ")" and (i == 0 or pattern[i - 1] != "\\") and depth:
            depth -= 1
            body = bodies.pop()
            after = pattern[i + 1:i + 2]
            if after in ("*", "+", "{") and any(q in body for q in "*+{"):
                return True
        else:
            bodies[-1] += c
    return False


def check(pattern, subject, how):
    """Run a pattern one of the three ways and return what it gave, or None when it is refused or does not fit."""
    if risky(pattern) or len(subject) > MAX_SUBJECT:
        return None
    try:
        if how == "fullmatch":
            return bool(re.fullmatch(pattern, subject))
        hit = re.search(pattern, subject)
        if not hit:
            return ""
        return hit.group(0) if how == "finds" else (hit.group(1) if hit.re.groups else "")
    except re.error:
        return None


def wrong_patterns(text):
    """Every claim in the text whose pattern does not do what it says, run here. A refused pattern counts as wrong."""
    out = []
    for pattern, yes1, yes2, no1, no2 in MATCHES.findall(text):
        got = [check(pattern, s, "fullmatch") for s in (yes1, yes2, no1, no2)]
        if got[:2] != [True, True] or got[2:] != [False, False]:
            out.append(f'`{pattern}` matches "{yes1}" and "{yes2}", but not "{no1}" or "{no2}".')
    for pattern, want, subject in FINDS.findall(text):
        if check(pattern, subject, "finds") != want:
            out.append(f'`{pattern}` finds "{want}" in "{subject}".')
    for pattern, want, subject in TAKES.findall(text):
        if check(pattern, subject, "takes") != want:
            out.append(f'`{pattern}` takes "{want}" out of "{subject}".')
    return out


def character_classes(rng):
    """A fixed number of one kind of character."""
    cls, n = rng.choice(list(CLASSES)), rng.choice(list(COUNTS))
    pool = {r"\d": "0123456789", r"[a-z]": "abcdefghijklmnopqrstuvwxyz", r"[A-Z]": "ABCDEFGHIJKLMNOPQRSTUVWXYZ", r"\w": "abcdefghijklmnopqrstuvwxyz"}[cls]
    other = "!" if cls == r"\w" else ("a" if cls == r"\d" else "1")
    yes1, yes2 = ("".join(rng.choice(pool) for _ in range(n)) for _ in range(2))
    while yes2 == yes1:
        yes2 = "".join(rng.choice(pool) for _ in range(n))
    return (f"Write a pattern that matches exactly {COUNTS[n]} of {CLASSES[cls]}.",
            f"`{cls}` stands for {CLASSES[cls]}, and writing it {COUNTS[n]} times asks for {COUNTS[n]} in a row. "
            f'`{cls * n}` matches "{yes1}" and "{yes2}", but not "{yes1[:-1] + other}" or "{yes1 + pool[0]}". '
            f"The first is wrong in its last character and the second is one too long.")


def quantifiers(rng):
    """How many of the thing before: +, * and {n,m}."""
    cls = rng.choice([r"\d", r"[a-z]"])
    kind = rng.choice(("+", "*", "{2,4}"))
    said = {"+": "one or more", "*": "none or more", "{2,4}": "between two and four"}[kind]
    pool = "0123456789" if cls == r"\d" else "abcdefghijklmnopqrstuvwxyz"
    bad = "a" if cls == r"\d" else "1"
    yes1 = "".join(rng.choice(pool) for _ in range(2 if kind != "*" else 1))
    yes2 = "".join(rng.choice(pool) for _ in range(3))
    no1 = yes2 + bad
    no2 = yes1 + bad * 2 if kind != "{2,4}" else "".join(rng.choice(pool) for _ in range(5))
    return (f"Write a pattern that matches {said} of {CLASSES[cls]}, and nothing else.",
            f"`{kind}` after a thing means {said} of it. "
            f'`{cls}{kind}` matches "{yes1}" and "{yes2}", but not "{no1}" or "{no2}". '
            f"Both of those have a character the pattern was never told to allow.")


def anchors(rng):
    """Where in the string a pattern is allowed to sit."""
    word = rng.choice(("cat", "sun", "map", "bell", "ring", "tide"))
    longer = word + rng.choice(("alogue", "flower", "ping", "s"))
    sentence = f"the {word} is here"
    return (f"Write a pattern that finds {word!r} on its own, not inside a longer word.",
            f"`\\b` is a word boundary: the edge between a word character and anything else. "
            f'`\\b{word}\\b` finds "{word}" in "{sentence}". '
            f'Without the boundaries, `{word}` also sits inside "{longer}", which is not the word you asked for.')


def alternation(rng):
    """Either one thing or another, grouped."""
    a, b = rng.sample(["cat", "dog", "bird", "fish", "mouse", "horse"], 2)
    other = next(w for w in ("cow", "snake", "goat") if w not in (a, b))
    return (f"Write a pattern that matches {a!r} or {b!r}, with an optional 's' on the end.",
            f"`|` means either side, and the brackets keep it from swallowing the rest. `?` makes the 's' optional. "
            f'`({a}|{b})s?` matches "{a}" and "{b}s", but not "{other}" or "{a}es". '
            f"The last one fails because only a single 's' was allowed.")


def capturing(rng):
    """What the brackets hand back."""
    major, minor, patch = rng.randint(1, 20), rng.randint(0, 40), rng.randint(0, 9)
    version = f"v{major}.{minor}.{patch}"
    return (f"Write a pattern that pulls the first number out of {version!r}.",
            f"Brackets capture: whatever is inside them comes back as group one. "
            f'`v(\\d+)` takes "{major}" out of "{version}". '
            f'Without the brackets the pattern still matches, but `v\\d+` finds "v{major}" in "{version}", '
            f"the 'v' and all, because group zero is the whole hit.")


def escaping(rng):
    """A character that means something to the pattern, asked for literally."""
    pounds, pence = rng.randint(1, 99), rng.randint(10, 99)
    price = f"{pounds}.{pence}"
    return (f"Write a pattern that matches a price like {price!r}: some digits, a dot, then exactly two more.",
            f"A bare `.` means any character at all, so it has to be escaped with a backslash to mean a real dot. "
            f'`\\d+\\.\\d\\d` matches "{price}" and "{pounds}.00", but not "{pounds}{pence}" or "{pounds}.{pence // 10}". '
            f"The first has no dot and the second has only one digit after it.")


def greedy(rng):
    """How much a quantifier takes: everything it can, or as little as it can."""
    a, b = rng.sample(["a", "b", "i", "em", "p", "td"], 2)
    subject = f"<{a}><{b}>"
    return (f"Write a pattern that finds just the first tag in {subject!r}, not both of them.",
            f"`*` is greedy: it takes as much as it can and still match. Adding `?` makes it lazy, taking as little as it can. "
            f'`<.*>` finds "{subject}" in "{subject}", swallowing both tags. '
            f'`<.*?>` finds "<{a}>" in "{subject}", stopping at the first `>`.')


# (problem maker, the steps, topics trained on, a topic kept for valid)
LESSONS = (
    (character_classes, ("A character class stands for a set of characters.", "Write the class once for each character you want.",
                         "Test it on something that should fail as well."),
     ("character classes", "about character classes", "how character classes work", "regex character classes"),
     "character classes in a regular expression"),
    (quantifiers, ("A quantifier says how many of the thing before it.", "Put it straight after what it counts.",
                   "Check the edges: one too few, one too many."),
     ("quantifiers", "about quantifiers", "how quantifiers work", "regex quantifiers"), "quantifiers in a regular expression"),
    (anchors, ("Anchors match a place, not a character.", "A word boundary is the edge of a word.",
               "Put one at each end to stop a match inside a longer word."),
     ("word boundaries", "anchors in regex", "about word boundaries", "regex anchors"), "anchoring a regular expression"),
    (alternation, ("A pipe means either side.", "Brackets keep the choice from spreading.", "A question mark makes the thing before it optional."),
     ("alternation", "about alternation", "regex alternation", "how alternation works"), "choosing between two things in a regular expression"),
    (capturing, ("Brackets capture what they surround.", "Group zero is the whole match; group one is the first pair of brackets.",
                 "Ask for the group you want, not the whole hit."),
     ("capture groups", "about capture groups", "capturing groups", "how capture groups work"), "capturing part of a regular expression match"),
    (escaping, ("Some characters mean something to the pattern itself.", "A backslash asks for the character instead of its meaning.",
                "A bare dot is the one people forget."),
     ("escaping in regex", "about escaping in regex", "escaping special characters", "how escaping works in a regular expression"),
     "escaping a special character in a regular expression"),
    (greedy, ("A quantifier takes as much as it can by default.", "A question mark after it makes it take as little as it can.",
              "Compare the two on the same string to see it."),
     ("greedy and lazy matching", "greedy matching", "about greedy and lazy", "lazy matching in regex"),
     "greedy against lazy in a regular expression"),
)


def lesson(problem, steps, rng):
    """One lesson: the steps, a worked example, and a different problem of the same kind to try."""
    question, worked = problem(rng)
    turn = question
    while turn == question:
        turn = problem(rng)[0]
    numbered = "\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1))
    return f"{numbered}\n\nExample: {question} {worked}\n\nYour turn: {turn}"


def build(seed=7):
    """(train, valid) rows, the same for the same seed. Raises on a lesson whose own pattern does not do what it says."""
    rng, train, valid = random.Random(seed), [], []
    for problem, steps, topics, held in LESSONS:
        for i in range(TRAIN_EACH + VALID_EACH):
            text = lesson(problem, steps, rng)
            if wrong_patterns(text):
                raise ValueError(f"{problem.__name__}: {wrong_patterns(text)}")
            rows, topic = (train, topics[i % len(topics)]) if i < TRAIN_EACH else (valid, held)
            rows.append({"messages": tools_learn.skill_messages("regex", topic) + [{"role": "assistant", "content": text}]})
    rng.shuffle(train)
    return train, valid


def main():
    """Write both files."""
    os.makedirs(OUT, exist_ok=True)
    for name, rows in zip(("train", "valid"), build()):
        with open(os.path.join(OUT, f"{name}.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        print(f"{len(rows)} {name} rows in {OUT}")


if __name__ == "__main__":
    main()
