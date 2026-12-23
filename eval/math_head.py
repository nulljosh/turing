"""The math tutoring head's bar (SKILL_HEADS["math"] in app/tools_learn.py), written before its first training run and never
loosened after: 33 topics in phrasings training/math_rows.py never uses, three for each of its 11 lessons.

A lesson passes when it has numbered steps, one worked example with a sum in it, no wrong sum anywhere, and one new
practice question on the topic that was asked. Every sum is worked out in code. It cannot see a mistake made in words
alone, so read a few lessons as well. Loads no model: the replies come from wherever the head ran.

    python3 eval/math_head.py --questions       # one {"topic", "messages"} line each, to put to the head
    python3 eval/math_head.py replies.jsonl     # one {"topic", "reply"} line each; exits 1 below the bar
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "app"), os.path.join(REPO, "training")]
import math_rows  # noqa: E402
import tools_learn  # noqa: E402

BAR_PASS = 30  # of the 33 topics
BAR_WRONG = 0  # lessons with a wrong sum in them: a tutor may be plain, never wrong
# (what the practice question has to contain to be on the topic, the topics asked). Never train on these.
TOPICS = (
    (r"\d/\d", ("fractions with different bottoms", "how fractions add up", "the sum of two fractions")),
    (r"%|percent", ("percentages of a number", "what percentages mean", "how to find percentages of an amount")),
    (r"÷|divided by", ("long division with remainders", "long division step by step", "dividing with long division")),
    (r"×|times|multipl", ("multiplication of big numbers", "multiplication step by step", "how to do multiplication on paper")),
    (r"\d\.\d", ("how to line up decimals", "decimals and place value", "the sum of two decimals")),
    (r"\d[a-z]\b", ("linear equations with one unknown", "algebra with one unknown", "how to balance linear equations")),
    (r"[a-z]²", ("how to factor quadratic equations", "quadratic equations with two answers", "quadratic equations step by step")),
    (r"[a-z].*=.*[a-z].*=", ("simultaneous equations with two unknowns", "solving simultaneous equations", "how systems of equations work")),
    (r"area|perimeter|angle", ("geometry and the area of a triangle", "triangle area in geometry", "finding area with geometry")),
    (r"derivative|differentiate", ("derivatives in calculus", "calculus and the power rule", "how to find a derivative in calculus")),
    (r"\b(?:sin|sine|cos|cosine|tan|tangent)\b", ("sine in trigonometry", "trigonometry with right triangles", "how to find a sine with trigonometry")),
)


def has_wrong_sum(text):
    """True when a sum in the text is wrong; dividing by zero counts as wrong."""
    try:
        return bool(math_rows.wrong_sums(text))
    except ZeroDivisionError:
        return True


def fault(reply, needs):
    """What is wrong with a lesson, in a few words, or "" when it passes."""
    if has_wrong_sum(reply):
        return "wrong sum"
    if (reply.count("Example: "), reply.count("Your turn: ")) != (1, 1) or reply.index("Example: ") > reply.index("Your turn: "):
        return "not one example, then one practice question"
    steps, rest = reply.split("Example: ")
    example, turn = (part.strip() for part in rest.split("Your turn: "))
    if len(re.findall(r"^\d+\. ", steps, re.M)) < 2:
        return "no numbered steps"
    if not math_rows.SUM.search(example):
        return "no sum in the example"
    if not re.search(needs, turn, re.I | re.S):
        return "practice question off the topic"
    return "practice question is the example again" if turn in example else ""


def score(replies):
    """(topics passed, lessons with a wrong sum, [(topic, fault)]) for {topic: reply}. A missing reply is a fault."""
    faults = [(topic, fault(replies.get(topic) or "", needs)) for needs, topics in TOPICS for topic in topics]
    faults = [(topic, why) for topic, why in faults if why]
    total = sum(len(topics) for _, topics in TOPICS)
    return total - len(faults), sum(why == "wrong sum" for _, why in faults), faults


def meets_bar(passed, wrong):
    """True when a score is good enough to ship the head."""
    return passed >= BAR_PASS and wrong <= BAR_WRONG


def main():
    """Print the questions, or score a file of replies."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--questions":
        for _, topics in TOPICS:
            for topic in topics:
                print(json.dumps({"topic": topic, "messages": tools_learn.skill_messages("math", topic)}))
        return
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    passed, wrong, faults = score({row["topic"]: row["reply"] for row in rows})
    for topic, why in faults:
        print(f"{topic}: {why}")
    ok = meets_bar(passed, wrong)
    print(f"MATHHEAD passed={passed} wrong_sums={wrong} bar={BAR_PASS}/{BAR_WRONG} {'met' if ok else 'missed'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
