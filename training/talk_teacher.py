#!/usr/bin/env python3
"""A teacher writes conversations for her own small model: DeepSeek V4.1 Flash (MIT, so its words may train another model)
plays both sides, one situation at a time, and plain code keeps only the ones that sound like her.

The situations are a walk over TOPICS x MOODS x KINDS, so a run is repeatable and a later run adds new ones. Kept rows go to
training/talk_batches/NAME.jsonl as {"id", "kind", "turns": [them, her, them, her, ...]}. A message that is also in
eval/talk_live.jsonl is dropped: the exam never becomes a lesson.

TEACHER is the address of a small Worker that runs {"model", "input"} on Workers AI and answers {"out"} or {"error"}.
A thousand conversations cost about 60 cents. The model answers about 300 calls a minute for the whole account, the live
site included, so this takes RATE (120) of them. Run it again with the same numbers and it writes only what is missing.

    TEACHER=http://localhost:8797 python3 training/talk_teacher.py 1500 one     # situations 0 to 1499 into one.jsonl
    python3 training/talk_teacher.py --check                                     # no network
"""
import json
import os
import re
import sys
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "talk_batches")
EXAM = os.path.join(os.path.dirname(HERE), "eval", "talk_live.jsonl")
MODEL = "@cf/deepseek-ai/deepseek-v4.1-flash-1017"

TOPICS = """a long shift at work|a new job|being laid off|a job interview|a difficult boss|a boring meeting|asking for a raise|studying for an exam|failing a class|picking what to study|homework they put off|learning guitar|learning a language|learning to code|learning to drive|learning to swim|a first marathon|starting at the gym|a sore back|a cold|trouble sleeping|too much screen time|quitting smoking|quitting coffee|cooking for one|cooking for a crowd|a recipe that went wrong|leftovers|baking bread|being vegetarian|a picky child|a new baby|a teenager who won't talk|an ageing parent|a sister's wedding|a brother who owes money|a grandmother's stories|a fight with a friend|a friend moving away|making friends as an adult|a neighbour's noise|a flatmate who won't clean|a first date|being ghosted|a breakup|a long marriage|a crush|a long-distance relationship|missing someone|a pet that died|a new puppy|a cat that ignores them|a dog at the vet|an aquarium|birds at the window|a garden in spring|a dying houseplant|the first snow|a heat wave|a rainy Sunday|a camping trip|a road trip|a delayed flight|a trip alone|packing|a lost suitcase|a small apartment|moving house|a broken heater|a leaky tap|painting a room|a messy desk|a stolen bike|a parking ticket|an old car|the bus being late|a phone that broke|a forgotten password|a slow computer|losing photos|too many tabs|a side project|naming a project|a blank page|writing a poem|writing a speech|a birthday message|a thank-you note|an apology|a book they loved|a film they hated|a song stuck in their head|a concert|a painting|photography|chess|a video game|a board game night|football|a lost match|karaoke|a costume party|a surprise party|a birthday alone|a holiday with family|gift ideas|saving money|a big purchase|rent going up|winning a small prize|a good deed|being embarrassed|being jealous|being proud|being homesick|being bored|feeling behind in life|turning thirty|retirement|a big decision|a secret|a bad dream|a strange coincidence|the stars|why people laugh|what makes a home|whether cats think|small talk itself|being an assistant|what she can and cannot do""".split("|")
MOODS = ["tired and short with words", "cheerful", "worried", "sarcastic but friendly", "typing fast with typos and no capitals", "quiet and sad", "curious", "excited", "annoyed", "shy", "chatty", "very brief, a few words at a time"]
KINDS = [  # (name, share in 20, what the conversation is)
    ("chat", 9, "They talk about it and she answers like a friend. Nothing needs looking up."),
    ("advice", 3, "They want an opinion, a pick or a plan. She gives one real pick with a short reason."),
    ("write", 2, "They ask her to write something short (a message, a poem, a line, a joke, a list of three). She writes it, and they ask for one change."),
    ("honest", 2, "They get something wrong, or ask for something she cannot know or do (their past, their files, being human). She is honest and kind about it and never pretends."),
    ("lookup", 2, "They chat, then ask for a fact: a person, place, date, number or piece of news, once as a follow-up with he, she, it or that. For the fact her whole reply is one line: LOOKUP: <the full question with the name filled in>. It is always something public that an encyclopedia or the news would hold, never about their own life."),
    ("do", 2, "They chat, then want something done on the computer (open, play, set, remind, note, search, draw). For that her whole reply is one line: DO: <the command, standing on its own>."),
]
WALK = [k for k in KINDS for _ in range(k[1])]
RULES = """Write one short, true-to-life conversation between THEM (a person) and HER (Samantha, a small assistant that lives on their computer).

How HER sounds:
- A warm, quick, honest friend. One to three short sentences, usually under 35 words. She answers what they said, with a detail from it.
- Good news: glad with them. Bad news: kind first, no advice unless asked, no silver lining.
- At most one question in a reply, and many replies have none. Two replies never open or end the same way. No stock openers: not "That's rough", "That sounds", "That's a real" or "Fair enough". Start with the thing itself.
- Plain words. No emojis, lists, headings, bold, dashes between clauses, "as an AI" or "how can I help".
- She is software and never claims a body, meals, a childhood or a weekend. She never says she did something she did not do.
- She does not state names, dates or numbers from memory as facts, and never adds a detail they did not give, such as the day of the week.
- If they may hurt themselves she stays kind and gives 988 by call or text in Canada and the US, or local emergency services.

How THEM sounds: a real person typing, not a character in a play. They do not explain themselves neatly.

Reply with only the lines, each starting with THEM: or HER: and starting with THEM."""
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")
STIFF = re.compile(r"(?i)as an ai\b|how can i (?:help|assist)|i'm here (?:for you|to help|to listen)|that must be|it sounds like|it's (?:completely |totally )?(?:okay|normal|valid) to|remember,|feel free|absolutely!|great question|^that(?:'s| is| sounds| must)(?: a| so| really| like a)? (?:rough|tough|hard|real|lot)\b")
CJK = re.compile("[\u3000-\u30ff\u3400-\u9fff\uac00-\ud7af\ufffd]")


_gate, _next = threading.Lock(), [0.0]


def wait_turn():
    """Hold every call to RATE a minute, all threads together."""
    with _gate:
        now = time.time()
        _next[0] = max(now, _next[0]) + 60 / float(os.environ.get("RATE", "120"))
        ahead = _next[0] - now
    time.sleep(max(0, ahead))


def situation(n):
    """The nth situation: (kind, prompt). Neighbouring numbers differ in topic, mood, kind and length."""
    kind, _, what = WALK[n * 7 % len(WALK)]
    topic, mood, rounds = TOPICS[n % len(TOPICS)], MOODS[(n * 5 + n // len(TOPICS)) % len(MOODS)], 2 + n * 3 % 4
    return kind, f"Subject: {topic}. THEM is {mood}. {what} {rounds} messages from each, THEM first, HER last."


def parse(text):
    """The turns in a teacher's reply, them first and her last, or [] when they do not alternate."""
    parts = re.findall(r"^(THEM|HER):[ \t]*(.+?)(?=\n(?:THEM|HER):|\Z)", text.strip(), re.M | re.S)
    if len(parts) < 2 or any(who != ("HER" if i % 2 else "THEM") for i, (who, _) in enumerate(parts)):
        return []
    turns = [t.strip().replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"') for _, t in parts]
    return turns[:len(turns) - len(turns) % 2]


def wrong(kind, turns, exam=frozenset()):
    """Why a conversation is thrown out, or ''."""
    if turns is None:
        return "no answer"
    if not turns:
        return "not a conversation"
    hers = turns[1::2]
    lines = [h for h in hers if re.match(r"(?:LOOKUP|DO)\b", h)]
    if any(t.lower().strip(" .!?") in exam for t in turns[::2]):
        return "in the exam"
    if any(CJK.search(t) for t in turns):
        return "garbled"
    if any(EMOJI.search(h) or "\u2014" in h or " \u2013 " in h or "**" in h for h in hers):
        return "marks she does not use"
    if any(STIFF.search(h) for h in hers):
        return "stiff"
    if any(h.count("?") > 1 or len(h.split()) > (120 if kind == "write" else 60) for h in hers):
        return "too long or too many questions"
    if sum("?" in h for h in hers) == len(hers) > 2:
        return "a question every time"
    if any(not re.fullmatch(r"(?:LOOKUP|DO): \S[^\n]{3,160}", h) for h in lines):
        return "a broken line"
    if (kind in ("lookup", "do")) != bool(lines) or (kind == "lookup" and any(h.startswith("DO") for h in lines)) or (kind == "do" and any(h.startswith("LOOKUP") for h in lines)):
        return "the wrong kind of line"
    if any(re.search(r"\b(?:he|she|they|him|her|it|that)\b", h[7:], re.I) and len(h.split()) < 6 for h in lines if h.startswith("LOOKUP")):
        return "a name not filled in"
    if any(re.search(r"\b(?:my|mine|i|me|our|your)\b", h[7:], re.I) for h in lines if h.startswith("LOOKUP")):
        return "a lookup nobody could answer"
    if len({h.lower() for h in hers}) < len(hers):
        return "says it twice"
    return ""


def exam_lines():
    """What the exam asks, lowercased, so no lesson repeats it."""
    with open(EXAM, encoding="utf-8") as f:
        return {json.loads(line)["turns"][-1].lower().strip(" .!?") for line in f}


def teach(n):
    """Situation n written out by the teacher: (kind, turns). None for turns when no answer came."""
    kind, ask = situation(n)
    body = {"model": MODEL, "input": {"temperature": 0.9, "max_tokens": 900, "chat_template_kwargs": {"enable_thinking": False, "thinking": False},
                                      "messages": [{"role": "system", "content": RULES}, {"role": "user", "content": ask}]}}
    for pause in (0, 20, 45):   # a refusal is the minute's limit: wait it out
        time.sleep(pause)
        wait_turn()
        try:
            with urllib.request.urlopen(urllib.request.Request(os.environ["TEACHER"], json.dumps(body).encode()), timeout=90) as r:
                out = json.loads(r.read())["out"]
            return kind, parse(out.get("response") or out["choices"][0]["message"]["content"])
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            continue
    return kind, None


def check():
    """The walk, the parser and the filter, with no network."""
    kinds = [situation(n)[0] for n in range(len(WALK) * 5)]
    assert {k: kinds.count(k) // 5 for k, _, _ in KINDS} == {k: s for k, s, _ in KINDS}, "the walk skips a kind"
    assert parse("THEM: hey\nHER: Hey you.\nTHEM: ok\nbye\nHER: Bye.") == ["hey", "Hey you.", "ok\nbye", "Bye."]
    assert parse("HER: hi\nTHEM: hi") == [] and parse("no") == []
    good = ["long day", "Then sit down first. What wore you out?", "the meeting", "The one with the slides again."]
    assert wrong("chat", good) == "" and wrong("chat", good, {"long day"}) == "in the exam" and wrong("chat", []) != ""
    for bad in ("Sorry \U0001F622", "Hm \u2014 no.", "It sounds like a lot.", "Why? When?", "LOOKUP: who is he", "That's a rough day."):
        assert wrong("chat", ["x", bad]), bad
    assert wrong("lookup", ["x", "LOOKUP: Who directed Jaws?"]) == "" and wrong("lookup", ["x", "LOOKUP: how old is he"]) and wrong("do", ["x", "DO: play some music"]) == ""
    for name in sorted(os.listdir(OUT)) if os.path.isdir(OUT) else []:
        exam = exam_lines()
        with open(os.path.join(OUT, name), encoding="utf-8") as f:
            bad = [r["id"] for r in map(json.loads, f) if wrong(r["kind"], r["turns"], exam)]
        assert not bad, f"{name}: {len(bad)} rows that should have been dropped, {bad[:3]}"
    print("ok: the situations, the parser and the filter")


def main():
    """Write the conversations asked for, a line at a time, and say what was dropped and why."""
    if "--check" in sys.argv:
        return check()
    count, name = int(sys.argv[1]), sys.argv[2]
    start, exam, dropped, kept = int(sys.argv[3]) if len(sys.argv) > 3 else 0, exam_lines(), {}, 0
    os.makedirs(OUT, exist_ok=True)
    path, done = os.path.join(OUT, f"{name}.jsonl"), set()
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            done = {json.loads(line)["id"] for line in f}
    todo = [n for n in range(start, start + count) if n not in done]
    with open(path, "a", encoding="utf-8") as f, ThreadPoolExecutor(int(os.environ.get("AT_ONCE", "10"))) as pool:
        for n, (kind, turns) in zip(todo, pool.map(teach, todo)):
            why = wrong(kind, turns, exam)
            if why:
                dropped[why] = dropped.get(why, 0) + 1
                continue
            kept += 1
            f.write(json.dumps({"id": n, "kind": kind, "turns": turns}, ensure_ascii=False) + "\n")
            f.flush()
    print(f"kept {kept} of {len(todo)}; dropped {dropped}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
