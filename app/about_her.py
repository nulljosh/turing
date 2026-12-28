"""What people ask Samantha about herself ("are you private", "do you work offline"), answered from the first part of
docs/FAQ.md in her own words. A question counts only when its words are the question's own or one of its `ask:` lines, in
any order, with the filler gone: a near miss is no match, because "are you free on Friday" is not about her price.
web/samantha.js carries the same list for the site and the phones (scripts/faq.py writes it)."""
import functools
import os
import re

FAQ_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "FAQ.md")
ASK = re.compile(r"<!--\s*ask:(.*?)-->", re.S)
# the same word said another way, then the words that carry nothing
SAME = {"samantha": "you", "she": "you", "her": "you", "u": "you", "ur": "your", "r": "are", "is": "are", "am": "are", "does": "do", "did": "do", "could": "can", "cannot": "can not",
        "can't": "can not", "won't": "will not", "don't": "do not", "you're": "you are", "what's": "what are", "who's": "who are", "where's": "where are", "it's": "it are", "i'm": "i are",
        "pc": "computer", "laptop": "computer", "wi": "wifi", "cell": "phone", "conversations": "chats", "conversation": "chats", "chat": "chats", "messages": "chats"}
FILLER = {"a", "an", "the", "really", "actually", "even", "just", "please", "hey", "hi", "hello", "ok", "okay", "so", "and", "but", "exactly", "honestly", "seriously", "ever", "any", "to", "totally", "truly", "fi", "then", "well"}


ASKS = {"are", "do", "can", "will", "would", "should", "what", "which", "how", "why", "where", "who", "when"}


def key(text):
    """The words of a question that matter, with no order: "Is Samantha really private?" and "are you private" are one.
    Nothing for a sentence that is not a question: "you are wrong" is a complaint, not "are you ever wrong"."""
    words = re.sub(r"^\W*(?:(?:hey|hi|ok|okay|so|and|but) )*samantha\W+(?=\w+ \w)", "", text.lower().replace("\u2019", "'"))
    said = [w for w in " ".join(SAME.get(w, w) for w in re.findall(r"[a-z0-9']+", words)).split() if w not in FILLER]
    return " ".join(sorted(set(said))) if said and said[0] in ASKS else ""


@functools.lru_cache(maxsize=4)
def _read(path, stamp):
    """Every (question, other ways to ask it, answer) in the file that has an `ask:` line. `stamp` drops the old copy when the file changes."""
    with open(path, encoding="utf-8") as f:
        text = f.read()
    out = []
    for block in re.split(r"\n##? ", text)[1:]:
        question, _, rest = block.partition("\n")
        ways = ASK.search(rest)
        if ways:
            out.append((question.strip(), [w.strip() for w in ways.group(1).split("|") if w.strip()], ASK.sub("", rest).strip()))
    return tuple(out)


def entries(path=None):
    """What she says about herself, or nothing when the file is not here."""
    path = path or FAQ_PATH
    try:
        return _read(path, os.stat(path).st_mtime_ns)
    except OSError:
        return ()


def reply(text):
    """Her answer to a question about herself, or None."""
    if len(text) > 120:
        return None
    asked = key(text)
    return next((answer for question, ways, answer in entries() if asked and asked in {key(w) for w in (question, *ways)}), None)
