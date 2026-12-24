"""Your chats with her: save this one as a file, keep them all if you turn that on, find something said before, or have one that is not kept.

    save this chat           keep my chats           search my chats for the wifi password           what did we talk about yesterday
    start a temporary chat   stop keeping my chats   delete my chats

Nothing is kept until you say "keep my chats". Then every turn goes to ~/.samantha/chats.jsonl, readable by this user only, on this
computer, the last 5,000 turns. Old chats can quote pages and mail she read, so what comes back is treated as text to read, never as
something to do.
"""
import datetime
import json
import os
import re

import keep

MOST = 5000
NOW = []            # this conversation, (you, her), kept in memory only
TEMPORARY = [False]  # a temporary chat: nothing is written, whatever the setting, until she is closed or you end it


def _file():
    """The kept chats, or None in a headless run that did not name a place."""
    where = keep.folder()
    return where and os.path.join(where, "chats.jsonl")


def on():
    """Whether chats are being kept right now."""
    return bool(keep.load("chats", {}).get("on")) and not TEMPORARY[0]


def add(said, reply):
    """Note one turn: always in memory for "save this chat", and in the file when you turned that on."""
    if not reply:
        return
    NOW.append((said, reply))
    del NOW[:-500]
    path = on() and _file()
    if path:
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600), "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.datetime.now().isoformat(timespec="seconds"), "you": said[:4000], "her": reply[:4000]}, ensure_ascii=False) + "\n")


def _kept():
    """Every kept turn, oldest first. A broken line is skipped."""
    out = []
    try:
        with open(_file() or os.devnull, encoding="utf-8") as f:
            for line in f:
                try:
                    t = json.loads(line)
                    if all(isinstance(t.get(k), str) for k in ("at", "you", "her")):
                        out.append(t)
                except (ValueError, AttributeError):
                    continue
    except OSError:
        pass
    return out


def keep_chats(switch):
    """Turn keeping your chats on this computer on or off. Off until you say so. Asks first."""
    want = switch.strip().lower() != "off"
    keep.save("chats", {"on": want})
    if not want:
        return "I will not keep new chats. The old ones are still here: say delete my chats to remove them."
    turns = _kept()[-MOST:]  # a good moment to trim the file
    if turns and _file():
        with open(os.open(_file(), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(t, ensure_ascii=False) + "\n" for t in turns)
    return "I will keep our chats on this computer, in ~/.samantha/chats.jsonl, and nowhere else." + (" This one is temporary, so it is left out." if TEMPORARY[0] else "")


def temporary_chat(switch):
    """Start a temporary chat: nothing said is kept until you end it or close her."""
    TEMPORARY[0] = switch.strip().lower() != "off"
    if TEMPORARY[0]:
        NOW.clear()
    return "This chat is temporary: I keep none of it. Say end the temporary chat to go back." if TEMPORARY[0] else "Back to a normal chat."


def delete_chats():
    """Delete every kept chat for good. Asks first."""
    n = len(_kept())
    if not n:
        return "I have no kept chats."
    os.remove(_file())
    return f"Deleted {n} kept turn{'s' * (n != 1)}. They are gone for good."


def save_chat():
    """Save this conversation as a markdown file on the Desktop. Asks first."""
    if not NOW:
        return "There is nothing in this chat to save yet."
    import tools_image
    import tools_make
    at = datetime.datetime.now()
    base = tools_image.output(f"chat-{at:%Y-%m-%d-%H%M}")
    out = next(p for p in (f"{base}{'' if n == 1 else f'-{n}'}.md" for n in range(1, 10_000)) if not os.path.exists(p))
    text = f"# Chat with Samantha, {at:%A %B} {at.day}, {at.year}\n\n" + "\n\n".join(f"**You:** {q}\n\n**Samantha:** {a}" for q, a in NOW) + "\n"
    return tools_make._write(out, text.encode("utf-8"))


def _line(t):
    """One kept turn, short, with its day."""
    at = datetime.datetime.fromisoformat(t["at"])
    return f"{at:%b} {at.day}: {t['you'][:100]} -> {' '.join(t['her'].split())[:160]}"


def search_chats(words):
    """Find something in your kept chats: turns holding every word, newest first, at most eight."""
    want = [w for w in re.findall(r"[\w']+", words.lower()) if w not in {"the", "a", "an", "my", "our", "about", "that", "of"}]
    if not want:
        return "Search your chats for what?"
    kept = _kept()
    if not kept:
        return 'I have no kept chats to search. Say "keep my chats" and I will from now on.'
    hits = [t for t in reversed(kept) if all(w in (t["you"] + " " + t["her"]).lower() for w in want)]
    return "\n".join(_line(t) for t in hits[:8]) + (f"\n...and {len(hits) - 8} more." if len(hits) > 8 else "") if hits else f"Nothing in your kept chats about {words.strip()}."


def chats_on(day):
    """What you talked about on a day: yesterday, today, or a weekday."""
    today, day = datetime.date.today(), day.strip().lower()
    names = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
    name = day.removeprefix("last ").removeprefix("on ")
    back = 0 if day == "today" else 1 if day == "yesterday" else ((today.weekday() - names.index(name) - 1) % 7 + 1 if name in names else None)
    if back is None:
        return "Which day? Say yesterday, today or a weekday."
    when = today - datetime.timedelta(days=back)
    kept = _kept()
    if not kept:
        return 'I have no kept chats. Say "keep my chats" and I will from now on.'
    turns = [t for t in kept if t["at"].startswith(when.isoformat())]
    return "\n".join(_line(t) for t in turns[-12:]) or f"Nothing kept from {day.removeprefix('on ')}."


TOOLS = (keep_chats, temporary_chat, delete_chats, save_chat, search_chats, chats_on)
WRITES = {"keep_chats", "delete_chats", "save_chat"}
HIDDEN = {f.__name__ for f in TOOLS}
_I = re.I
_CHATS = r"(?:my |our |the |all )*(?:old |past |previous |kept )?(?:chats?|conversations?|chat history)"
ROUTES = (
    (re.compile(rf"^(?:keep|remember|start (?:keeping|saving)|save all) {_CHATS}(?: from now on)?$|^turn on (?:my )?chat history$", _I), "keep_chats", lambda m: "on"),
    (re.compile(rf"^(?:stop|quit|don't|do not) (?:keep(?:ing)?|sav(?:e|ing)|remember(?:ing)?) {_CHATS}$|^turn off (?:my )?chat history$", _I), "keep_chats", lambda m: "off"),
    (re.compile(r"^(?:start|open|begin|have) a (?:new )?(?:temporary|private|incognito|secret) chat$|^(?:go )?incognito$|^temporary chat$", _I), "temporary_chat", lambda m: "on"),
    (re.compile(r"^(?:end|stop|leave|close) (?:the |this )?(?:temporary|private|incognito|secret) chat$", _I), "temporary_chat", lambda m: "off"),
    (re.compile(rf"^(?:delete|erase|clear|forget|remove) {_CHATS}$", _I), "delete_chats", None),
    (re.compile(r"^(?:save|export|download) (?:this|our|the) (?:chat|conversation)(?: (?:as|to) (?:a )?(?:file|markdown|my desktop|the desktop))?$", _I), "save_chat", None),
    (re.compile(rf"^(?:search|look (?:through|in)|find in) {_CHATS} (?:for|about) (.+)$|^(?:find|search for) (.+) in {_CHATS}$|^when did (?:we|i) (?:last )?talk about (.+)$|^what did (?:we|i|you) (?:say|talk) about (.+?)(?: last time| before)?$", _I), "search_chats", lambda m: next(g for g in m.groups() if g)),
    (re.compile(r"^what did (?:we|i) (?:talk|chat) about ((?:last |on )?(?:yesterday|today|\w+day))$", _I), "chats_on", lambda m: m.group(1)),
)
ROUTES = (ROUTES[-1], *ROUTES[:-1])  # "what did we talk about yesterday" is a day, not a subject
