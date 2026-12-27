"""Samantha's word tools: what she remembers for you (remember, recall, forget) and what a word means (define_word,
the Mac's own dictionary, offline). Split out of tools_util.py, which re-exports every name here, so callers and the
ROUTES table are unchanged."""
import ctypes
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request


def _mac_definition(word):
    """The Mac dictionary's entry for a word, "" when it has none. Asked directly through ctypes: a Swift script took 27 s
    to compile on its first call (then read as "no entry"), and needs Apple's developer tools, which most Macs lack."""
    class Range(ctypes.Structure):
        """CFRange: where the word starts in the text, and its length."""
        _fields_ = [("location", ctypes.c_long), ("length", ctypes.c_long)]

    utf8, ref = 0x08000100, ctypes.c_void_p
    cf, cs = (ctypes.CDLL(f"/System/Library/Frameworks/{n}.framework/{n}") for n in ("CoreFoundation", "CoreServices"))
    for call, gives, takes in ((cf.CFStringCreateWithCString, ref, [ref, ctypes.c_char_p, ctypes.c_uint32]),
                               (cf.CFStringGetLength, ctypes.c_long, [ref]), (cf.CFRelease, None, [ref]),
                               (cf.CFStringGetCString, ctypes.c_bool, [ref, ctypes.c_char_p, ctypes.c_long, ctypes.c_uint32]),
                               (cs.DCSCopyTextDefinition, ref, [ref, ref, Range])):
        call.restype, call.argtypes = gives, takes
    asked = cf.CFStringCreateWithCString(None, word.encode(), utf8)
    if not asked:
        return ""
    found = cs.DCSCopyTextDefinition(None, asked, Range(0, cf.CFStringGetLength(asked)))
    cf.CFRelease(asked)
    if not found:
        return ""
    text = ctypes.create_string_buffer(4 * cf.CFStringGetLength(found) + 1)
    read = cf.CFStringGetCString(found, text, len(text), utf8)
    cf.CFRelease(found)
    return text.value.decode() if read else ""


def define_word(word):
    """What a word means, from the Mac's own dictionary, offline. Takes one word or a short phrase."""
    word = " ".join(re.sub(r"[^\w' -]", " ", word).split())[:60]
    if not word:
        return 'Define what? Say it like "define serendipity".'
    if sys.platform != "darwin":
        return "Definitions come from the Mac's dictionary, and this machine has none."
    try:
        out = _mac_definition(word)
    except (OSError, AttributeError):
        return "I couldn't open this Mac's dictionary just now."
    if not out:
        return f"The dictionary on this Mac has no entry for {word}."
    # ponytail: first sense only, the word's history (ORIGIN) and phrases dropped; a --full flag if people ask
    return " ".join(out.split(" ORIGIN ")[0].split(" PHRASES ")[0].split())[:400]


MEANS = re.compile(r"^(?:so )?(?:what(?:'s| is) the (?:meaning|definition) of|what does|what is meant by) (?:the word )?[\"']?([a-z][a-z'-]{2,})[\"']?(?: mean| stand for)?\??$", re.I)


def made_up(question, opener=urllib.request.urlopen):
    """The word a question asks the meaning of, when neither this Mac's dictionary nor Wiktionary has it, else None. A small model
    explains such a word anyway: it called flurbix a drug for depression. No answer from Wiktionary is never a no."""
    word = MEANS.match(question.strip())
    word = word and word.group(1)
    try:
        if not word or sys.platform == "darwin" and _mac_definition(word):
            return None
        opener(urllib.request.Request("https://en.wiktionary.org/api/rest_v1/page/definition/" + urllib.parse.quote(word), headers={"User-Agent": "Samantha"}), timeout=6).close()
    except urllib.error.HTTPError as e:
        return word if e.code == 404 else None
    except (OSError, AttributeError):
        pass
    return None


def _memory_path():
    """Where her memory lives: SAMANTHA_MEMORY (the tests use it), else the place ~/.samantha/memory-location names (the
    iCloud Drive folder, only after the person asked for it: app/tools_profile.py), else ~/.samantha/memory.json."""
    if os.environ.get("SAMANTHA_MEMORY"):
        return os.path.expanduser(os.environ["SAMANTHA_MEMORY"])
    try:
        with open(os.path.expanduser("~/.samantha/memory-location")) as f:
            where = f.read().strip()
        if where.startswith("/") and where.endswith("memory.json"):
            return where
    except OSError:
        pass
    return os.path.expanduser("~/.samantha/memory.json")


def _facts():
    """Everything she has been told to remember, oldest first."""
    try:
        got = json.load(open(_memory_path()))
    except (OSError, ValueError):
        return []
    return [f for f in got if isinstance(f, str)] if isinstance(got, list) else []


def _save(facts):
    """Write the memory file, creating its folder. Only ever the last 500 facts."""
    path = _memory_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(facts[-500:], open(path, "w"), indent=1)


def _words(text):
    """The words worth matching on: lowercase, longer than two letters."""
    return {w for w in re.findall(r"[a-z0-9']+", text.lower()) if len(w) > 2}


def recall_lines(query):
    """The remembered facts that share the most words with a query, best first, at most three."""
    want = _words(query)
    scored = sorted(((len(want & _words(f)), i, f) for i, f in enumerate(_facts())), key=lambda t: (-t[0], -t[1]))
    return [f for n, _, f in scored if n][:3]


_COMMON = {"the", "and", "you", "are", "was", "what", "who", "when", "where", "why", "how", "does", "did", "can", "could", "would", "should",
           "with", "for", "this", "that", "have", "has", "had", "not", "but", "his", "her", "its", "your", "our", "from", "about", "tell", "please"}


def memory_context(question):
    """The remembered facts that bear on a question, to read back into her answer: up to three that share a real word with it
    (not "the" or "what"), best first. Nothing when she remembers nothing relevant. In headless mode (tests, evals, CI) it reads
    nothing unless SAMANTHA_MEMORY names a file, so no run ever pulls in the real memory file by accident."""
    if os.environ.get("SAMANTHA_HEADLESS") and not os.environ.get("SAMANTHA_MEMORY"):
        return []
    want = _words(question) - _COMMON
    scored = sorted(((len(want & (_words(f) - _COMMON)), i, f) for i, f in enumerate(_facts())), key=lambda t: (-t[0], -t[1]))
    return [f for n, _, f in scored if n][:3]


def remember(text):
    """Remember a fact across sessions, in a file on this Mac. Asks first, and only when told to, never chosen by a model."""
    fact = " ".join(text.split())[:300]
    if not fact:
        return "Tell me what to remember."
    facts = _facts()
    if fact.lower() in (f.lower() for f in facts):
        return "I already know that."
    _save(facts + [fact])
    return f"Remembered: {fact}"


def recall(query):
    """Say what she remembers about a subject. Private, so only asked for by name."""
    found = recall_lines(query)
    return "\n".join(found) if found else f"I do not remember anything about {query.strip() or 'that'}."


def forget(query):
    """Forget the facts that mention every word of a phrase. Asks first, never chosen by a model."""
    want = _words(query)
    if not want:
        return "Say what to forget."
    facts = _facts()
    hit = [f for f in facts if want <= _words(f)]
    if not hit:
        return f"I do not remember anything about {query.strip()}."
    if len(hit) > 5:
        return f"That matches {len(hit)} things. Be more specific."
    _save([f for f in facts if f not in hit])
    return f"Forgot {len(hit)} thing{'s' * (len(hit) != 1)}."
