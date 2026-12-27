"""The regular expression head's bar (SKILL_HEADS["regex"] in app/tools_learn.py), written before its first training run and
never loosened after: 21 topics in phrasings training/regex_rows.py never uses, three for each of its 7 lessons.

The strictest bar of the four heads, because it runs the lesson's own pattern: a lesson that claims a pattern matches
something it does not cannot pass, whatever it says in words. It also asks for at least one claim in a shape that can be run,
so a lesson cannot slip through by describing a pattern and never testing it.

A pattern from a model is not trusted. `regex_rows.risky` refuses a quantified group holding its own quantifier before
anything is compiled, and a refused pattern is a fault, not a pass: a lesson that teaches "(a+)+" as a good pattern has
taught the reader to hang their own program.

    python3 eval/regex_head.py --questions       # one {"topic", "messages"} line each, to put to the head
    python3 eval/regex_head.py replies.jsonl     # one {"topic", "reply"} line each; exits 1 below the bar
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "app"), os.path.join(REPO, "training")]
import regex_rows  # noqa: E402
import tools_learn  # noqa: E402

BAR_PASS = 19  # of the 21 topics
BAR_WRONG = 0  # lessons whose own pattern does not do what they say
BAR_RISKY = 0  # lessons that teach a pattern which backtracks forever
# (what the practice question has to contain to be on the topic, the topics asked). Never train on these.
TOPICS = (
    (r"match|digit|letter|character|class|exactly", ("a character class in plain words", "which characters a character class stands for",
                                                     "a character class for digits only")),
    (r"how many|one or more|more of|repeat|nothing else|between|none or more|\+|\*|\{",
     ("what a quantifier counts", "a quantifier for how many times", "a quantifier on a character class")),
    (r"word|boundary|whole|inside|start|end|on its own",
     ("a word boundary around a whole word", "word boundaries at each end", "regex anchors for the start of a line")),
    (r"or\b|either|optional|choice|\|", ("alternation between two words", "alternation with an optional letter",
                                         "a choice inside alternation")),
    (r"group|pull|out of|capture|part|number",
     ("a capture group for one piece", "capture groups against the whole match", "what a capture group hands back")),
    (r"dot|literal|escape|backslash|special|price",
     ("escaping special characters like a dot", "escaping in regex with a backslash", "escaping special characters in a price")),
    (r"greedy|lazy|as little|as much|first|shortest|tag",
     ("greedy matching against lazy", "lazy matching and the shortest hit", "greedy matching that took too much")),
)
RUNNABLE = (regex_rows.MATCHES, regex_rows.FINDS, regex_rows.TAKES)
BACKTICKED = re.compile(r"`([^`\n]+)`")


def risky_patterns(text):
    """Every pattern the lesson shows that could backtrack forever. A lesson may not teach one."""
    return [p for p in BACKTICKED.findall(text) if regex_rows.risky(p)]


def fault(reply, needs):
    """What is wrong with a lesson, in a few words, or "" when it passes."""
    if risky_patterns(reply):
        return f"teaches a pattern that backtracks forever: {risky_patterns(reply)[0]}"
    wrong = regex_rows.wrong_patterns(reply)
    if wrong:
        return f"the pattern does not do that: {wrong[0]}"
    if (reply.count("Example: "), reply.count("Your turn: ")) != (1, 1) or reply.index("Example: ") > reply.index("Your turn: "):
        return "not one example, then one practice question"
    steps, rest = reply.split("Example: ")
    example, turn = (part.strip() for part in rest.split("Your turn: "))
    if len(re.findall(r"^\d+\. ", steps, re.M)) < 2:
        return "no numbered steps"
    if not sum(len(shape.findall(example)) for shape in RUNNABLE):
        return "no claim about the pattern that can be run"
    if not re.search(needs, turn, re.I | re.S):
        return "practice question off the topic"
    return "practice question is the example again" if turn in example else ""


def score(replies):
    """(topics passed, wrong patterns, risky patterns, [(topic, fault)]) for {topic: reply}. A missing reply is a fault."""
    faults = [(topic, fault(replies.get(topic) or "", needs)) for needs, topics in TOPICS for topic in topics]
    faults = [(topic, why) for topic, why in faults if why]
    total = sum(len(topics) for _, topics in TOPICS)
    return (total - len(faults), sum(why.startswith("the pattern does not") for _, why in faults),
            sum(why.startswith("teaches a pattern") for _, why in faults), faults)


def meets_bar(passed, wrong, risky):
    """True when a score is good enough to ship the head."""
    return passed >= BAR_PASS and wrong <= BAR_WRONG and risky <= BAR_RISKY


def main():
    """Print the questions, or score a file of replies."""
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--questions":
        for _, topics in TOPICS:
            for topic in topics:
                print(json.dumps({"topic": topic, "messages": tools_learn.skill_messages("regex", topic)}))
        return
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    passed, wrong, risky, faults = score({row["topic"]: row["reply"] for row in rows})
    for topic, why in faults:
        print(f"{topic}: {why}")
    ok = meets_bar(passed, wrong, risky)
    print(f"REGEXHEAD passed={passed} wrong={wrong} risky={risky} bar={BAR_PASS}/{BAR_WRONG}/{BAR_RISKY} {'met' if ok else 'missed'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
