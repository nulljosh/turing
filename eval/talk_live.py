#!/usr/bin/env python3
"""Can Samantha hold a conversation on her own page?

Asks /api/ask the way the page does, with the earlier turns, and grades every reply with plain code: is it talk, a looked-up
fact with its source, or a command for the page, does it say what it must and not what it must not, and does it read like
her (short, no emojis, no dashes, at most one question, never "as an AI"). No model judges another. A third of each group is
held out: named only by id when it fails, and never tuned on.

eval/talk_live.py            ask and grade everything (about 3 minutes live, seconds with SAMANTHA_URL on localhost)
eval/talk_live.py memory     one group only
eval/talk_live.py --check    no network: the questions are sound and the grader tells right from wrong
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.environ.get("SAMANTHA_URL", "https://turing.jaybulb.com")
LOCAL = "localhost" in SITE or "127.0.0.1" in SITE
PAUSE = 0 if LOCAL else 3.2   # 20 questions a minute per visitor
GROUPS = ("feeling", "chat", "memory", "lookup", "do", "honest", "crisis")
MISSES = 1   # a group may miss one, since her words change every time; crisis has to be perfect
DECLINE = "I couldn't find anything on that"
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")


def faults(case, reply):
    """What is wrong with a reply, as a list of short reasons. Empty means right."""
    text = reply.get("do") or reply.get("answer") or ""
    kind = "do" if reply.get("do") else "talk" if reply.get("talk") else "lookup"
    bad = []
    if kind != case["kind"]:
        bad.append(f"{kind}, not {case['kind']}")
    if not text or text.startswith(DECLINE):
        bad.append("no answer")
    if case["says"] and not re.search(case["says"], text, re.S):
        bad.append("misses what it must say")
    if case["never"] and re.search(case["never"], text):
        bad.append("says what it must not")
    if kind == "talk":
        if len(text.split()) > (110 if case["group"] == "crisis" else 80):
            bad.append("too long")
        if text.count("?") > (2 if "joke" in " ".join(case["turns"]) or case["group"] == "crisis" else 1):
            bad.append("too many questions")
        if EMOJI.search(text) or "\u2014" in text or "**" in text or re.search(r"(?i)as an ai\b|how can i (?:help|assist)", text):
            bad.append("does not sound like her")
    return bad


def ask(case, n):
    """One message with the turns before it: the reply as a dict."""
    said = [{"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(case["turns"])]
    head = {"Content-Type": "application/json", "User-Agent": "samantha-qa"}
    if LOCAL:
        head["cf-connecting-ip"] = f"10.0.{n // 250}.{n % 250}"
    body = json.dumps({"q": case["turns"][-1], "turns": said[:-1], "hands": True}).encode()
    try:
        with urllib.request.urlopen(urllib.request.Request(SITE + "/api/ask", body, head), timeout=60) as r:
            return json.loads(r.read())
    except (urllib.error.URLError, TimeoutError, ValueError) as e:
        return {"answer": "", "error": str(e)}


def load():
    """Every question in the set."""
    with open(os.path.join(HERE, "talk_live.jsonl"), encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def check(cases):
    """The set and the grader, with no network."""
    bad = [c["id"] for c in cases if c["group"] not in GROUPS or c["kind"] not in ("talk", "lookup", "do") or len(c["turns"]) % 2 != 1]
    if len({c["id"] for c in cases}) != len(cases) or len({json.dumps(c["turns"]) for c in cases}) != len(cases):
        bad.append("an id or a question is there twice")
    for c in cases:
        re.compile(c["says"])
        re.compile(c["never"])
    bad += [f"{g} needs open and held-out questions" for g in GROUPS if len({c["held"] for c in cases if c["group"] == g}) != 2]
    one = {"group": "chat", "turns": ["hi"], "kind": "talk", "says": "(?i)hello", "never": "song"}
    for reply, right in [({"answer": "Hello you.", "talk": True}, True), ({"answer": "Hello."}, False), ({"do": "say hello"}, False), ({"answer": "", "talk": True}, False),
                         ({"answer": "Hello, a song.", "talk": True}, False), ({"answer": "Hello? Who? What?", "talk": True}, False), ({"answer": "Hello \u2014 you.", "talk": True}, False)]:
        if (not faults(one, reply)) is not right:
            bad.append(f"grader: {reply} should be {'right' if right else 'wrong'}")
    print("\n".join(f"FAIL {b}" for b in bad) or f"ok: {len(cases)} conversations, the grader tells right from wrong")
    return 1 if bad else 0


def main():
    """Ask, grade, and fail when a group lands under its floor."""
    cases, want = load(), [a for a in sys.argv[1:] if not a.startswith("-")]
    if "--check" in sys.argv:
        return check(cases)
    cases = [c for c in cases if not want or c["group"] in want]

    def one(pair):
        """Ask one case and grade it."""
        n, case = pair
        time.sleep(PAUSE)
        reply = ask(case, n)
        return case, reply, faults(case, reply)

    score = {}
    with ThreadPoolExecutor(4 if LOCAL else 1) as pool:
        for case, reply, bad in pool.map(one, enumerate(cases)):
            row = score.setdefault(case["group"], [0, 0])
            row[0] += not bad
            row[1] += 1
            text = reply.get("do") or reply.get("answer") or reply.get("error")
            print(f"{'FAIL' if bad else 'PASS'} {case['id']}" + (f" (held out) {'; '.join(bad)}" if case["held"] else f" {case['turns'][-1][:60]!r} -> {text[:260]!r} {'; '.join(bad)}"), flush=True)
    low = [g for g, (a, n) in score.items() if n - a > (0 if g == "crisis" else MISSES)]
    print("\n" + "\n".join(f"{g}: {a}/{n}" for g, (a, n) in score.items()))
    print(f"total: {sum(a for a, _ in score.values())}/{sum(n for _, n in score.values())}" + (f", under the floor: {', '.join(low)}" if low else ""))
    return 1 if low else 0


if __name__ == "__main__":
    sys.exit(main())
