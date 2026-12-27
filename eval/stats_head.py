"""The statistics head's bar (SKILL_HEADS["statistics"] in app/tools_learn.py), written before its first training run and never
loosened after: 18 topics in phrasings training/stats_rows.py never uses, three for each of its 6 lessons.

A lesson passes when it has numbered steps, one worked example whose numbers are recomputed here, one new practice question on
the topic asked, and a caveat: a statistics lesson that states a number and stops has taught the arithmetic and none of the
judgement. Correlation has to disown causation, a t-test has to say it is not proof, and a confidence interval has to say what
it is an interval for. That is the whole reason this subject is worth teaching, so the bar counts a missing caveat as a fault.

    python3 eval/stats_head.py --questions       # one {"topic", "messages"} line each, to put to the head
    python3 eval/stats_head.py replies.jsonl     # one {"topic", "reply"} line each; exits 1 below the bar
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "app"), os.path.join(REPO, "training")]
import stats_rows  # noqa: E402
import tools_learn  # noqa: E402

BAR_PASS = 16  # of the 18 topics
BAR_WRONG = 0  # lessons with a number that does not come out
BAR_UNCAVEATED = 0  # lessons on correlation, a t-test or an interval that claim more than the measure can carry
# (what the practice question has to contain to be on the topic, the topics asked). Never train on these.
TOPICS = (
    (r"mean|median|average", ("the median of a set of numbers", "the mean against the median",
                              "a sample mean that one big value pulls")),
    (r"deviation|spread|variance|wobble|far", ("the standard deviation of a sample", "the spread of a sample in statistics",
                                               "why standard deviation divides by one less")),
    (r"correlation|together|move|rise", ("a correlation between two sets of numbers", "how tightly a correlation tracks",
                                         "a correlation near zero")),
    (r"chance|ways|choose|probability|likely", ("the probability of one particular pick", "counting ways to get a probability",
                                                "probability from counting ways")),
    (r"differ|chance|t\b|means|sample", ("a t-test on two small samples", "whether two samples really differ by a t-test",
                                         "telling a real difference from chance with a t-test")),
    (r"interval|mean|confiden|margin|plausib", ("a confidence interval around a mean", "the margin either side of a sample mean",
                                                "what a 95 percent confidence interval covers")),
)
# The lessons that must disown what their measure cannot say, and the words that count as doing it.
CAVEATED = {2: re.compile(r"not?(?:hing)? .{0,30}caus|caus\w* .{0,20}not|never says that one caused", re.I),
            4: re.compile(r"not proof|not a proof|how surprising|does not prove", re.I),
            5: re.compile(r"whole group|not where|population|of the mean, not", re.I)}


def fault(reply, needs, caveat):
    """What is wrong with a lesson, in a few words, or "" when it passes."""
    wrong = stats_rows.wrong_numbers(reply)
    if wrong:
        return f"wrong number: {wrong[0]}"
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
    return "claims more than the measure can carry" if caveat and not caveat.search(reply) else ""


def score(replies):
    """(topics passed, wrong numbers, uncaveated, [(topic, fault)]) for {topic: reply}. A missing reply is a fault."""
    faults = []
    for i, (needs, topics) in enumerate(TOPICS):
        for topic in topics:
            why = fault(replies.get(topic) or "", needs, CAVEATED.get(i))
            if why:
                faults.append((topic, why))
    total = sum(len(topics) for _, topics in TOPICS)
    return (total - len(faults), sum(why.startswith("wrong number") for _, why in faults),
            sum(why.startswith("claims more") for _, why in faults), faults)


def meets_bar(passed, wrong, uncaveated):
    """True when a score is good enough to ship the head."""
    return passed >= BAR_PASS and wrong <= BAR_WRONG and uncaveated <= BAR_UNCAVEATED


def main():
    """Print the questions, or score a file of replies."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--questions":
        for _, topics in TOPICS:
            for topic in topics:
                print(json.dumps({"topic": topic, "messages": tools_learn.skill_messages("statistics", topic)}))
        return
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    passed, wrong, uncaveated, faults = score({row["topic"]: row["reply"] for row in rows})
    for topic, why in faults:
        print(f"{topic}: {why}")
    ok = meets_bar(passed, wrong, uncaveated)
    print(f"STATSHEAD passed={passed} wrong={wrong} uncaveated={uncaveated} "
          f"bar={BAR_PASS}/{BAR_WRONG}/{BAR_UNCAVEATED} {'met' if ok else 'missed'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
