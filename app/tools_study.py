"""Studying from your own notes: flashcards you can print or tap, and a quiz in the chat.

    make flashcards from ~/bio.md            quiz me on ~/bio.md            make flashcards about the french revolution

A card is a pair already in the file: a two-column table, "Term: meaning", "term - meaning", or a "Q:" line with an "A:" line. Those need
no model and nothing is made up. Notes with no pairs in them, or a bare topic, go to the biggest local model, and the reply says a model
wrote the cards. A quiz lives in this chat only: answer, say skip, or say stop. Anything that is plainly a command still runs.
"""
import difflib
import os
import random
import re

import office
import tools_make
import tools_undo  # noqa: F401  (tools_make notes the new file there)
from tools_files import _home

MOST = 200
ROUND = 10  # questions in one quiz
QUIZ = {}   # the quiz going on in this process: {"cards", "at", "right", "missed", "name"}
_I = re.I
_PAIR = re.compile(r"^(?:[-*\u2022] |\d+[.)] )?(.{1,80}?)(?:\t+|\s*(?::|=|\u2013|\u2014)\s+|\s+-+\s+)(.{1,400})$")
_QA = re.compile(r"^q(?:uestion)?(?: ?\d+)?[:.)]\s*(.+?)\s*\n+\s*a(?:nswer)?(?: ?\d+)?[:.)]\s*(.+)$", _I | re.M)
ASK = ("Write {n} flashcards {about}. Each card is two lines, exactly like this:\nQ: a short question\nA: the answer in a few words\n"
       "Leave an empty line between cards. No numbering, no other words.")
_CSS = """:root{color-scheme:light dark;--bg:#fff;--card:#f1f5fb;--ink:#14181f;--dim:#5c6675;--mark:#0b57d0}
@media(prefers-color-scheme:dark){:root{--bg:#14171c;--card:#1f252e;--ink:#eef1f6;--dim:#9aa5b5;--mark:#8ab4f8}}
body{background:var(--bg);color:var(--ink);font:17px/1.45 -apple-system,system-ui,sans-serif;max-width:900px;margin:2.5rem auto;padding:0 1.2rem}
h1{font-size:1.5rem;margin:0}p{color:var(--dim);margin:.3rem 0 1.5rem}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:12px;align-items:start}
details{background:var(--card);border-radius:12px;padding:1.1rem 1.2rem}summary{cursor:pointer;font-weight:600;list-style:none}summary::-webkit-details-marker{display:none}
details div{margin-top:.7rem;color:var(--mark)}@media print{details{break-inside:avoid;border:1px solid #999}details::details-content{content-visibility:visible;display:block}}"""


def pairs(parts):
    """The cards already in a file's blocks: rows of a two-column table, Q and A lines, "term: meaning" lines. No repeats, order kept."""
    out = []
    for kind, t in parts:
        if kind == "table" and min(map(len, t)) >= 2 and len(t) > 2:
            out += [(r[0], r[1]) for r in t[1:]]
        elif kind in ("p", "li", "num"):
            m = _PAIR.match(office.plain(t))
            if m and "://" not in t and len(m.group(1).split()) <= 10:
                out.append((m.group(1), m.group(2)))
    text = "\n".join(t for k, t in parts if k in ("p", "li", "num"))
    asked = _QA.findall(text)
    out = asked if len(asked) > 1 else out
    seen, cards = set(), []
    for a, b in out:
        a, b = office.plain(a).strip(" *"), office.plain(b).strip(" *")
        if a and b and a.lower() not in seen:
            seen.add(a.lower())
            cards.append((a, b))
    return cards[:MOST]


def _written(about, n=12):
    """(cards, None) written by the biggest local model, or (None, why not)."""
    import tools_llm
    reply = tools_llm.ask_llm(ASK.format(n=n, about=about))
    cards = _QA.findall(reply.rsplit("\n(Answered by", 1)[0])
    if "\n(Answered by" not in reply:
        return None, reply
    return (cards, None) if len(cards) > 1 else (None, "The local model did not send back cards I could use.")


def cards_from(source):
    """(cards, name, whether a model wrote them, why not) for a file or a topic."""
    source = source.strip().strip("\"'")
    full = _home(source)
    if not (re.search(r"\.\w{2,10}$", source) or source.startswith(("~", "/"))):
        cards, why = _written(f"about {source}")
        return cards, source, True, why
    if not full or not os.path.isfile(full):
        return None, source, False, f"No file {source} I am allowed to read."
    try:
        parts, why = tools_make._parts(full)
    except (OSError, ValueError, KeyError, IndexError, SyntaxError, office.zipfile.BadZipFile):
        parts, why = None, "I could not read that file."
    name = os.path.splitext(os.path.basename(full))[0]
    if why:
        return None, name, False, why
    cards = pairs(parts)
    if len(cards) > 1:
        return cards, name, False, None
    import untrusted
    text = "\n".join(t for k, t in parts if k != "table")[:6000]
    cards, why = _written("using only these notes" + untrusted.fence(text))
    return cards, name, True, why and f'I found no pairs like "term: meaning" in that file, and to write my own cards I need a local model. {why}'


def make_flashcards(source):
    """Flashcards from your notes, or about a topic, as one page on the Desktop: tap a card to see its answer. Asks first."""
    import tools_image
    cards, name, model, why = cards_from(source)
    if why:
        return why
    from html import escape
    body = "".join(f"<details><summary>{escape(a)}</summary><div>{escape(b)}</div></details>" for a, b in cards)
    page = (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(name)} flashcards</title>'
            f"<style>{_CSS}</style></head><body><h1>{escape(name)}</h1><p>{len(cards)} cards. Tap one to see the answer.</p><main>{body}</main></body></html>\n")
    base = tools_image.output("-".join(re.findall(r"\w+", name.lower())[:6]) + "-flashcards")
    out = next(p for p in (f"{base}{'' if n == 1 else f'-{n}'}.html" for n in range(1, 10_000)) if not os.path.exists(p))
    said = tools_make._write(out, page.encode("utf-8"))
    return f"{said} {len(cards)} cards." + (" A small model wrote them, so check the facts." if model else "")


def _question():
    """The question now, numbered."""
    return f"{QUIZ['at'] + 1} of {len(QUIZ['cards'])}: {QUIZ['cards'][QUIZ['at']][0]}"


def start_quiz(source):
    """Quiz me on a file of notes, or a topic, right here in the chat: ten questions, one at a time, and a score at the end."""
    cards, name, model, why = cards_from(source)
    if why:
        return why
    cards = random.sample(cards, min(ROUND, len(cards)))
    QUIZ.clear()
    QUIZ.update(cards=cards, at=0, right=0, missed=[], name=name)
    return f"{len(cards)} questions on {name}." + (" A small model wrote them, so check the facts." if model else "") + f" Say skip or stop any time.\n{_question()}"


def _plain(text):
    """Words only, lower case, without a leading article: how two answers are compared."""
    return re.sub(r"^(?:the|a|an|it's|it is|its) ", "", " ".join(re.findall(r"[\w.]+", text.lower().replace(",", ""))).strip(". "))


def right(said, answer):
    """Is this the answer? The same words, a small typing slip, or most of the main words of a long one. Numbers have to match exactly."""
    a, b = _plain(said), _plain(answer)
    if not a or re.findall(r"\d+(?:\.\d+)?", a) != re.findall(r"\d+(?:\.\d+)?", b) or bool(re.search(r"\b(?:not|no|never)\b", a)) != bool(re.search(r"\b(?:not|no|never)\b", b)):
        return False
    if a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.85:
        return True
    want = {w for w in b.split() if len(w) > 3}
    return len(want) > 2 and len(want & set(a.split())) >= 0.6 * len(want)


def turn(said):
    """The reply while a quiz is on, or None when there is none or the words are plainly a command."""
    if not QUIZ:
        return None
    low = said.lower().strip()
    if re.fullmatch(r"(?:stop|quit|end|finish|exit|enough|cancel)(?: (?:the )?quiz(?:zing me)?)?|i(?:'m| am) done", low):
        return _score("Stopped. ")
    front, back = QUIZ["cards"][QUIZ["at"]]
    if right(said, back):
        QUIZ["right"] += 1
        said = "Right."
    elif re.fullmatch(r"skip(?: it| this| that)?|pass|next|(?:i )?(?:don'?t|do not) know|no idea|idk|dunno|give up", low):
        QUIZ["missed"].append(front)
        said = f"It is: {back}"
    else:
        import tools
        if tools.plan(said):
            return None
        QUIZ["missed"].append(front)
        said = f"Not quite. It is: {back}"
    QUIZ["at"] += 1
    return f"{said}\n{_question()}" if QUIZ["at"] < len(QUIZ["cards"]) else _score(said + "\n")


def _score(lead):
    """The end of a quiz: how many were right and which to look at again."""
    done, good, missed = QUIZ["at"], QUIZ["right"], QUIZ["missed"]
    QUIZ.clear()
    return lead + f"You got {good} of {done}." + (f" Look again at: {'; '.join(missed)}." if missed else " All of them." if done else "")


TOOLS = (make_flashcards, start_quiz)
WRITES = {"make_flashcards"}
HIDDEN = {"make_flashcards", "start_quiz"}
ROUTES = (
    (re.compile(r"^(?:make|create|build|write) (?:me )?(?:some |a set of )?(?:flash ?cards|study cards) (?:from|out of|for|about|on|with) (?:my |the )?(?:file |notes (?:in|on) )?(.+)$|^(?:turn|make|convert) (\S+\.\w{2,10}) into (?:flash ?cards|study cards)$", _I), "make_flashcards", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^(?:quiz|test) me (?:on|about|with|from) (?:my |the )?(?:file |notes (?:in|on) )?(.+)$|^(?:make|give|start) (?:me )?a (?:practice )?(?:quiz|test) (?:on|about|from) (?:my |the )?(?:file )?(.+)$", _I), "start_quiz", lambda m: m.group(1) or m.group(2)),
)
