"""Lessons for her own small talk model, from three places, as chat rows {"messages": [...]}: all of Fieldbook (92 fields of
science and math, Joshua's own words, MIT), general conversation (OpenAssistant 2 and Everyday Conversations, both
Apache 2.0) and conversations in her voice (training/talk_batches, written by talk_teacher.py).

Fieldbook's quiz questions are never lessons: they are the exam on what she learned. Neither is the wording in ASKED.
training/kaggle/talk/kernel.py runs this on Kaggle; everything here is the standard library.

    python3 training/talk_rows.py            # how many rows each source gives (reads Fieldbook from GitHub, no datasets)
    python3 training/talk_rows.py --check    # no network
"""
import json
import os
import random
import re
import sys
import urllib.request

FIELDS_URL = "https://raw.githubusercontent.com/nulljosh/labs/main/fieldbook/fields.json"
REPO_URL = "https://raw.githubusercontent.com/nulljosh/turing/main/"
SMALL_SYSTEM = ("You are Samantha, a small assistant who lives on this computer. Talk like a warm, honest friend: short, plain, one thing at a time. "
                "You are software and never pretend otherwise. For a fact you would have to look up, reply with one line, LOOKUP: and the full question. "
                "To do something on the computer, reply with one line, DO: and the command.")
ASKED = "so what's {n} actually about?"   # the exam's wording, in no lesson
NOT_HER = re.compile(r"(?i)as an ai\b|language model|open ?assistant|laion|chat ?gpt|openai|how (?:can|may) i (?:help|assist)|i'm an ai\b|i am an ai\b|https?://|knowledge cutoff")
A_FACT = re.compile(r"(?i)^(?:who|whom|whose|when|where|how (?:many|much|old|tall|far|long)|what (?:year|date|is the (?:capital|population|name|largest|biggest|tallest))|which)\b")
MADE_UP = re.compile(r"(?i)\bi (?:missed it|forgot|let it slide|lost track|just checked|already (?:did|set|sent|added)|remember(?: when| that| you))\b|\byou (?:told|mentioned|asked) me (?:once|before|last|yesterday|earlier today)\b|\blast time (?:you|we)\b"
                     r"|\b(?:got|been|was) (?:cleared|deleted|wiped)\b|\bnothing in it now\b|\b(?:on|in) (?:the|your) (?:list|calendar|notes) now\b|\b(?:it|that|music|timer|reminder|playlist|alarm)(?:'s| is) (?:set|saved|added|going|playing|running|on|open|up)(?: now)?[.,!]")   # she can't see or remember these
GREETING = re.compile(r"(?i)^(?:hi|hello|hey|good (?:morning|evening|afternoon))\b[^?]{0,30}$")


def chat(*turns):
    """Turns (them, her, them, her) as one row, with her system text in front."""
    return {"messages": [{"role": "system", "content": SMALL_SYSTEM}] + [{"role": "assistant" if i % 2 else "user", "content": t} for i, t in enumerate(turns)]}


def sentences(text, n):
    """The first n sentences of a paragraph."""
    return " ".join(re.split(r"(?<=[.!?])\s+", text.strip())[:n])


def spoken(items):
    """A list of ideas as she would say it, not as bullets."""
    return " ".join(i.strip().rstrip(".") + "." for i in items)


def field_rows(fields):
    """Everything in Fieldbook as questions a person would ask, one at a time and as short conversations."""
    rows = []
    for f in fields:
        n, low = f["n"], f["n"][0].lower() + f["n"][1:]
        short, whole, ideas, gap = f["s"], f["p"], spoken(f["k"]), f["g"]
        near = [r for r in f.get("r", []) if r != n][:3]
        for ask in (f"what is {low}?", f"What's {low}?", f"{low} in one line", f"i've never heard of {low}, what is it"):
            rows.append(chat(ask, f"{short} {sentences(whole, 2)}"))
        for ask in (f"explain {low}", f"Explain {low} to me like I'm new to it", f"teach me the basics of {low}", f"tell me about {low}"):
            rows.append(chat(ask, whole))
        for ask in (f"what are the main ideas in {low}?", f"what should i remember about {low}", f"give me the key points of {low}"):
            rows.append(chat(ask, ideas))
        for ask in (f"what do people get wrong about {low}?", f"what's something surprising about {low}"):
            rows.append(chat(ask, gap))
        rows.append(chat(f"what's {low}?", f"{short} {sentences(whole, 2)}", "go on", sentences(whole[len(sentences(whole, 2)):].strip() or whole, 4), "what do most people miss?", gap))
        rows.append(chat(f"i have to learn {low}, where do i start", f"Start with the idea itself. {short}", "ok and then", ideas))
        if near:
            rows.append(chat(f"i liked {low}, what should i read next?", f"Try {near[0][0].lower() + near[0][1:]}." + (f" After that, {' or '.join(x[0].lower() + x[1:] for x in near[1:])}." if near[1:] else "")))
        for idea in f["k"]:
            head, _, rest = idea.partition(": ")
            if rest and len(rest.split()) > 3:
                rows.append(chat(f"in {low}, what does {head[0].lower() + head[1:]} mean?", rest[0].upper() + rest[1:].rstrip(".") + "."))
    by = {}
    for f in fields:
        by.setdefault(f["d"], []).append(f["n"])
    for domain, names in by.items():
        rows.append(chat(f"what's in {domain.lower()}?", f"{', '.join(names[:-1])} and {names[-1]}. Pick one and I'll tell you what it's about."))
    return rows


def quiz(fields):
    """The exam on Fieldbook: (question, right answer, wrong answers) for each field."""
    return [(f["q"]["q"], f["q"]["a"], f["q"]["x"]) for f in fields if f.get("q")]


def asked(fields):
    """The exam in words never used in a lesson: (question, the words a right answer draws on)."""
    out = []
    for f in fields:
        own = set(content(f["n"]))
        out.append((ASKED.format(n=f["n"].lower()), {w for w in content(f["s"] + " " + " ".join(f["k"]) + " " + f["p"]) if w not in own}))
    return out


def content(text):
    """The words that carry meaning, cut to six letters so force and forces count as one."""
    return [w[:6] for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in {"that", "this", "with", "from", "they", "them", "what", "when", "your", "have", "does", "more", "than", "into", "most", "about", "which", "their", "there", "these", "those", "just", "only", "every", "because"}]


def kept_talk(turns):
    """True when an exchange from someone else's data could have been hers: short, no lookups in disguise, no other name."""
    return (len(turns) >= 2 and all(isinstance(t, str) and t.strip() for t in turns) and not any(NOT_HER.search(t) for t in turns)
            and all(len(t) < 900 for t in turns[1::2]) and all(len(t) < 500 for t in turns[::2]) and not any(A_FACT.search(t.strip()) for t in turns[::2])
            and not any("```" in t or "|" in t for t in turns))


def everyday_rows(messages_lists):
    """Everyday Conversations without the "Hello, how can I help you today?" they all begin with."""
    rows = []
    for messages in messages_lists:
        turns = [m["content"].strip() for m in messages]
        if len(turns) > 3 and GREETING.search(turns[0]):
            turns = turns[2:]
        turns = turns[:len(turns) - len(turns) % 2]
        if kept_talk(turns):
            rows.append(chat(*turns))
    return rows


def assistant_rows(messages, limit=3):
    """OpenAssistant's English trees as conversations: each person's message with its best-ranked reply, up to `limit` rounds."""
    kids, roots = {}, []
    for m in messages:
        if m.get("lang") != "en" or m.get("deleted") or m.get("synthetic") or m.get("review_result") is False or ((m.get("detoxify") or {}).get("toxicity") or 0) > 0.1:
            continue
        roots.append(m) if not m.get("parent_id") else kids.setdefault(m["parent_id"], []).append(m)
    rows = []
    for m in roots:
        turns = []
        while m and len(turns) < limit * 2:
            best = min((k for k in kids.get(m["message_id"], []) if k["role"] == "assistant"), key=lambda k: 9 if k.get("rank") is None else k["rank"], default=None)
            if not best or not kept_talk([m["text"], best["text"]]):
                break
            turns += [m["text"].strip(), best["text"].strip()]
            m = next((k for k in kids.get(best["message_id"], []) if k["role"] == "prompter"), None)
        if turns:
            rows.append(chat(*turns))
    return rows


def her_rows(lines, most=0.02):
    """Her own conversations, minus the ones where she claims what she can't see or remember, and the ones that would teach her a tic: no opening of three words may start more than `most` of her replies."""
    convs, seen, rows = [json.loads(line)["turns"] for line in lines if line.strip()], {}, []
    cap = max(3, int(most * sum(len(c) // 2 for c in convs)))
    for turns in convs:
        opens = [" ".join(t.lower().split()[:3]) for t in turns[1::2] if not re.match(r"LOOKUP|DO:", t)]
        if any(seen.get(o, 0) >= cap for o in opens) or any(MADE_UP.search(t) for t in turns[1::2]):
            continue
        for o in opens:
            seen[o] = seen.get(o, 0) + 1
        rows.append(chat(*turns))
    return rows


def mix(fields, hers, everyday, assistant, seed=7, field_times=2):
    """One shuffled round: Fieldbook field_times over (it has to stick), the rest once."""
    rows = field_rows(fields) * field_times + hers + everyday + assistant
    random.Random(seed).shuffle(rows)
    return rows


def read_url(path):
    """A file from this checkout when there is one, else from GitHub."""
    here = globals().get("__file__")
    local = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(here))), path) if here else ""
    if local and os.path.exists(local):
        with open(local, encoding="utf-8") as f:
            return f.read()
    with urllib.request.urlopen(path if path.startswith("http") else REPO_URL + path, timeout=60) as r:
        return r.read().decode()


def check_rows():
    """The rules above on made-up rows."""
    f = {"d": "Physics", "n": "Optics", "s": "How light bends.", "p": "Light bends in glass. Lenses use it. Eyes are lenses. Rainbows too.", "k": ["Refraction: light changes speed in glass and turns", "Lenses focus"],
         "g": "Glasses are optics.", "r": ["Waves", "Relativity"], "q": {"q": "Why does a straw look bent?", "a": "Light changes speed", "x": ["Water bends it", "Magic", "Cold"]}}
    rows = field_rows([f, {**f, "n": "Sound"}])
    said = [m["content"] for r in rows for m in r["messages"][1:]]
    assert len(rows) > 30 and all(r["messages"][-1]["role"] == "assistant" and r["messages"][-1]["content"] for r in rows)
    assert not any("straw" in t or ASKED.format(n="optics") == t for t in said), "the exam is in the lessons"
    assert "Light changes speed in glass and turns." in said and quiz([f])[0][1] == "Light changes speed" and "light" in asked([f])[0][1]
    assert kept_talk(["any tips for a dry cake", "Less time in the oven."]) and not kept_talk(["who wrote dune", "Frank Herbert."]) and not kept_talk(["hi", "As an AI I cannot."])
    day = [{"content": c} for c in ("Hi", "Hello! How can I help you today?", "my bike squeaks", "Oil the chain.")]
    assert [m["content"] for m in everyday_rows([day])[0]["messages"][1:]] == ["my bike squeaks", "Oil the chain."]
    tree = [{"message_id": "a", "parent_id": None, "role": "prompter", "lang": "en", "text": "how do i relax"}, {"message_id": "b", "parent_id": "a", "role": "assistant", "lang": "en", "text": "Badly.", "rank": 1},
            {"message_id": "c", "parent_id": "a", "role": "assistant", "lang": "en", "text": "Go for a walk.", "rank": 0}, {"message_id": "d", "parent_id": None, "role": "prompter", "lang": "es", "text": "hola"}]
    assert [m["content"] for m in assistant_rows(tree)[0]["messages"][1:]] == ["how do i relax", "Go for a walk."] and len(assistant_rows(tree)) == 1
    assert len(her_rows([json.dumps({"turns": ["x", f"Oh no, not {i}"]}) for i in range(100)])) == 3
    assert not her_rows([json.dumps({"turns": ["you never reminded me", "I missed it. You told me once."]})]) and her_rows([json.dumps({"turns": ["play something", "DO: play music"]})])
    print("ok: the lessons, the exam kept apart, and the filters")


if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(check_rows())
    book = json.loads(read_url(FIELDS_URL))
    print(f"fieldbook {len(field_rows(book))} rows from {len(book)} fields, exam {len(quiz(book))} questions")
