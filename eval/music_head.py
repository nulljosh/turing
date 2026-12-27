"""The music theory head's bar (SKILL_HEADS["music_theory"] in app/tools_learn.py), written before its first training run and
never loosened after: 21 topics in phrasings training/music_rows.py never uses, three for each of its 7 lessons.

A lesson passes when it has numbered steps, one worked example with notes in it, one new practice question on the topic asked,
and every claim it makes about notes recomputed here from semitone arithmetic. Spelling counts: a scale that uses a letter twice
fails, because that is the mistake a model actually makes. It cannot see a mistake made in words alone, so read a few lessons too.
Loads no model: the replies come from wherever the head ran.

    python3 eval/music_head.py --questions       # one {"topic", "messages"} line each, to put to the head
    python3 eval/music_head.py replies.jsonl     # one {"topic", "reply"} line each; exits 1 below the bar
"""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "app"), os.path.join(REPO, "training")]
import music_rows  # noqa: E402
import tools_learn  # noqa: E402

BAR_PASS = 19  # of the 21 topics
BAR_WRONG = 0  # lessons with a note that does not come out: a tutor may be plain, never wrong
# (what the practice question has to contain to be on the topic, the topics asked). Never train on these.
TOPICS = (
    (r"above|below|interval|semitone", ("the distance between two musical notes", "counting a musical interval",
                                        "what a major third means")),
    (r"major scale|notes of|scale", ("the notes in a major scale", "writing out a major scale", "which notes a major key uses")),
    (r"minor scale|natural minor|scale", ("the notes in a natural minor scale", "writing out a minor scale",
                                          "what makes a minor scale sound minor")),
    (r"chord|triad|notes", ("the three notes of a triad", "stacking a chord in thirds", "which notes make up a chord")),
    (r"seventh|chord|notes", ("adding a seventh to a chord", "the four notes of a seventh chord", "what a dominant seventh is")),
    (r"sharps?|flats?|signature|key", ("how many sharps a key has", "reading sharps and flats in a key signature",
                                       "the order sharps are written in")),
    (r"relative|minor|major|signature", ("which minor key shares a major key's signature", "finding the relative key",
                                         "why two keys share a key signature")),
)
# A scale claim that uses one letter twice: the spelling mistake a model makes, which wrong_notes cannot see on its own
# because it only checks the notes it can parse in the shapes the lessons use.
SCALE_CLAIM = re.compile(r"\b([A-G][#b]?(?: [A-G][#b]?){6})\b")


def repeated_letters(text):
    """Every seven-note run in the text that uses a letter twice, which no scale may do."""
    out = []
    for run in SCALE_CLAIM.findall(text):
        letters = [n[0] for n in run.split()]
        if len(set(letters)) != 7:
            out.append(run)
    return out


def fault(reply, needs):
    """What is wrong with a lesson, in a few words, or "" when it passes."""
    wrong = music_rows.wrong_notes(reply)
    if wrong:
        return f"wrong note: {wrong[0]}"
    if repeated_letters(reply):
        return f"a letter twice in one scale: {repeated_letters(reply)[0]}"
    if (reply.count("Example: "), reply.count("Your turn: ")) != (1, 1) or reply.index("Example: ") > reply.index("Your turn: "):
        return "not one example, then one practice question"
    steps, rest = reply.split("Example: ")
    example, turn = (part.strip() for part in rest.split("Your turn: "))
    if len(re.findall(r"^\d+\. ", steps, re.M)) < 2:
        return "no numbered steps"
    if not re.search(r"\b[A-G][#b]?\b", example):
        return "no notes in the example"
    if not re.search(needs, turn, re.I | re.S):
        return "practice question off the topic"
    return "practice question is the example again" if turn in example else ""


def score(replies):
    """(topics passed, wrong notes, [(topic, fault)]) for {topic: reply}. A missing reply is a fault."""
    faults = [(topic, fault(replies.get(topic) or "", needs)) for needs, topics in TOPICS for topic in topics]
    faults = [(topic, why) for topic, why in faults if why]
    total = sum(len(topics) for _, topics in TOPICS)
    return total - len(faults), sum(why.startswith(("wrong note", "a letter twice")) for _, why in faults), faults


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
                print(json.dumps({"topic": topic, "messages": tools_learn.skill_messages("music_theory", topic)}))
        return
    with open(sys.argv[1], encoding="utf-8") as f:
        rows = [json.loads(line) for line in f if line.strip()]
    passed, wrong, faults = score({row["topic"]: row["reply"] for row in rows})
    for topic, why in faults:
        print(f"{topic}: {why}")
    ok = meets_bar(passed, wrong)
    print(f"MUSICHEAD passed={passed} wrong_notes={wrong} bar={BAR_PASS}/{BAR_WRONG} {'met' if ok else 'missed'}")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
