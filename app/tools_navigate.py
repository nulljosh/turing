"""Computer use from plain instructions: "open python.org, click Downloads and tell me the latest version", "in Notes,
click New Note and type groceries". No model: the sentence itself is the plan, split into steps she shows you once,
and each step is looked up on the page (browser.py) or in the app (app_hands.py) by the name you gave it.

Law 16 is the leash. One yes covers the plan you were shown and nothing else. More than ten steps is refused. A click
that pays, sends, deletes, installs or grants something asks again by itself, and never runs when only the page used
that word. So does anything typed or pressed in a terminal, and a key that sends or deletes. Every step is written to
the journal (~/.samantha/work). The run stops at the first surprise: a name that is not there, a jump to another site, or Escape. What a
page says is only ever read back to you; it never adds a step.
"""
import json
import os
import re
import time
import urllib.parse

import intent
import langs
from tools_screen_agent import STOPPED, _escape_down

MAX_STEPS = 10
HOPS = 4  # links "find X" may follow on one site, reading only
FREE = {"go", "app", "look", "scroll", "back", "forward", "reload", "read", "find"}  # looking around: no yes needed on a site you named
_I = re.I
_KEY = r"(return|enter|tab|escape|esc|space|backspace|delete|up|down|left|right|page up|page down|home|end)"
_THING = r"(?: (?:button|link|tab|menu|icon|option|page|section|checkbox|box))?"
# one clause to one step, first match wins. The order matters: "type X in Y" before "type X".
_VERBS = tuple((re.compile(p, _I), f) for p, f in (
    (r"^(?:scroll|page) (?:all the way )?(?:to the )?(down|up|bottom|top)(?: .*)?$", lambda m: ("scroll", m[1].lower())),
    (r"^scroll$", lambda m: ("scroll", "down")),
    (r"^(?:go|navigate|head) back(?: (?:a|one) page| to the (?:last|previous) page)?$", lambda m: ("back",)),
    (r"^(?:go|navigate) forward(?: (?:a|one) page)?$", lambda m: ("forward",)),
    (r"^(?:reload|refresh)(?: (?:the|this) page| it)?$", lambda m: ("reload",)),
    (rf"^(?:press|hit) (?:the )?{_KEY}(?: key)?$", lambda m: ("press", m[1].lower())),
    (r"^(?:search|look)(?: (?:it|there|the site|the page|this site|the app))? for [\"']?(.+?)[\"']?$", lambda m: ("search", m[1])),
    (r"^search [\"']?(.+?)[\"']?$", lambda m: ("search", m[1])),
    (r"^(?:type|enter|put|write)(?: in)? [\"']?(.+?)[\"']? (?:in|into|as|for|on) (?:the )?[\"']?([^\"']+?)[\"']?(?: field| box| input| bar)?$",
     lambda m: ("type", m[1], m[2])),
    (r"^fill (?:in |out )?(?:the )?[\"']?(.+?)[\"']?(?: field| box)? with [\"']?(.+?)[\"']?$", lambda m: ("type", m[2], m[1])),
    (r"^(?:type|enter|write)(?: in)? [\"']?(.+?)[\"']?$", lambda m: ("type", m[1], "")),
    (r"^(?:choose|select|pick) (?:the )?[\"']?(.+?)[\"']? (?:from|in|for|under) (?:the )?[\"']?(.+?)[\"']?(?: menu| list| drop-?down)?$",
     lambda m: ("choose", m[1], m[2])),
    (r"^(?:click|tap|open|press|follow|choose|select|pick)(?: on)? (?:the )?((?:first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th|top|last) (?:search )?(?:result|link|button|article|story|video|item|one))$",
     lambda m: ("click", m[1])),
    (r"^(?:look around|(?:navigate|explore)(?: around)?|have a look(?: around)?|show me around|see what'?s there|(?:navigate|explore|browse|look around) (?:it|there|the site|the app|(?:this|that|the) (?:web ?site|site|page|app)))$",
     lambda m: ("look",)),
    (rf"^(?:click|tap|press|hit|push|choose|select|pick|tick|check|untick|uncheck)(?: on)? (?:the )?[\"']?(.+?)[\"']?{_THING}$",
     lambda m: ("click", m[1])),
    (rf"^(?:open|follow|go to|go into|navigate to|visit|switch to) (?:the )?[\"']?(.+?)[\"']?{_THING}$", lambda m: ("into", m[1])),
    (r"^(?:read|summari[sz]e)(?: me)?(?: (?:it|the page|this page|that page|what it says|the (?:text|screen)))?(?: (?:to|for) me)?$", lambda m: ("read", "")),
    (r"^(?:tell|show) me (?:what (?:it|the page|that page|this page) says|what'?s (?:there|on it|on the page))$", lambda m: ("read", "")),
    (r"^(?:find|find out|look up|look for|get(?: me)?|show me|tell me|read(?: me)?|check) (?:the |about |out )?(.+)$", lambda m: ("find", m[1])),
))
_SPLIT = re.compile(r"\s*(?:,\s*(?:and\s+)?then\s+|\s+and\s+then\s+|;\s*(?:then\s+)?|\s+then\s+|,\s*and\s+|,\s+|\s+and\s+|\.\s+)", _I)
_OPEN = re.compile(r"^(?:open(?: up)?|launch|start|go to|visit|browse(?: to)?|navigate(?: to)?|explore|head to|pull up|use|on|in)\s+(?:the |my )?(.+?)"
                   r"(?:\s+(?:app|application|website|web ?site|site|web ?page))?$", _I)
_HERE = re.compile(r"^(?:this|the|that|current) (?:web ?site|site|page|web ?page|tab|app|application|window)$|^here$", _I)
_JUST_BROWSER = re.compile(r"^(?:chrome|google chrome|the browser|a browser|my browser|browser|safari|edge|firefox)$", _I)
# "go to youtube and search lofi", "search youtube for lofi": tools.site_search already opens that in your own browser
_STOP = {"the", "a", "an", "of", "for", "to", "in", "on", "and", "is", "are", "what", "whats", "how", "me", "my", "their", "its", "it", "does", "do", "s", "about", "latest", "current"}
# words a question is built from, not what it is about: "when he was born" is about "born"
_ASK = {"when", "where", "who", "whom", "whose", "why", "which", "he", "she", "they", "his", "her", "him", "them", "was", "were", "be", "been", "did", "has", "have",
        "had", "this", "that", "there", "you", "your", "i", "we", "at", "by", "with", "from", "page", "say", "says"}
# how people ask for a number, and the word a page prints beside it
_SAME = {"high": "elevation height", "tall": "height elevation", "big": "area size", "large": "area size", "long": "length", "far": "distance", "deep": "depth", "heavy": "weight mass", "fast": "speed",
         "old": "age born founded", "people": "population", "cost": "price", "much": "price"}
# apps where what you type runs as a command
_SHELL = re.compile(r"\b(?:terminal|iterm ?2?|ghostty|warp|cmux|kitty|alacritty|wezterm|hyper|tabby|konsole|xterm|putty|(?:power)?shell|bash|zsh|wsl|ubuntu|cmd|command prompt|script editor)\b", _I)
_PAPER = re.compile(r"^(?:notes|textedit|notepad|stickies|sticky notes|pages|word|microsoft word|wordpad|calculator)$", _I)  # here Enter is a new line or an equals sign
_COMMITS = {"enter", "return", "space", "delete", "backspace"}  # keys that send a message, press the button in front or delete what is selected
_SEARCH = re.compile(r"\bsearch|\bq\b|query|\bs\b")
_SECRET = re.compile(r"password|passcode|current-password|one-time|cc-|card|\bpin\b|\bcvv?\b", _I)
_live = {"kind": None, "hands": None}


class Surprise(Exception):
    """Something was not as the plan said. The message is what she tells you."""


def clauses(text):
    """The sentence cut into steps. A piece that starts with no verb of ours belongs to the step before it, so "search
    for salt and pepper" stays one search. None when the pieces do not all make sense."""
    out, quoted = [], []
    held = re.sub(r"\"[^\"]*\"|“[^”]*”", lambda m: quoted.append(m[0]) or f"\x00{len(quoted) - 1}\x00", text.strip(" ."))
    at, joins = 0, []
    for m in _SPLIT.finditer(held):
        joins.append((held[at:m.start()], m[0]))
        at = m.end()
    joins.append((held[at:], ""))
    glue = ""
    for piece, after in joins:
        if out and not step_of(piece):
            out[-1] += glue + piece
        else:
            out.append(piece)
        glue = after
    back = lambda s: re.sub(r"\x00(\d+)\x00", lambda m: quoted[int(m[1])], s).strip()
    return [back(p) for p in out if p.strip()]


def step_of(clause):
    """One clause as (verb, ...), or None when it is not something a person does on a screen."""
    c = re.sub(r"^(?:and|then|now|please|also|next|finally|first)\s+", "", clause.strip(), flags=_I)
    for pattern, make in _VERBS:
        m = pattern.match(c)
        if m:
            return tuple(x.strip() if isinstance(x, str) else x for x in make(m))
    return None


def parse(request, app_match=None, url_of=None):
    """((kind, target), steps) for an instruction to use a site or an app, or None when it is not one. kind is "web",
    "app" or "here" (the page or app she is already on)."""
    import tools
    app_match, url_of = app_match or tools._app_match, url_of or tools._url
    text = re.sub(r"\s+", " ", request.strip())
    text = re.sub(r"^(?:on|in) (.+?)[,:]? (?=(?:click|tap|type|search|scroll|find|open|go|press|fill|choose|select|read|enter)\b)", r"open \1, ", text, count=1, flags=_I)
    text = re.sub(r"^(navigate|browse) (?:around |through )?(\S+) (?:and|to) ", r"open \2 and ", text, count=1, flags=_I)
    on_site = re.match(r"^(?:find|look for|look up|get|tell me|show me|what(?:'s| is| are)) (.+?) (?:on|from) (?:the )?(?:site |website )?(\S+\.\w{2,}\S*)$", text, _I)
    if on_site and url_of(on_site[2]):  # "find the opening hours on example.com"
        return ("web", url_of(on_site[2])), [("find", on_site[1])]
    parts = clauses(text)
    if not parts:
        return None
    start, first = None, _OPEN.match(parts[0])
    if first:
        name = first[1].strip("\"' ")
        if re.search(r"\b(?:this|that|the current) (?:web ?site|site|page|app)$", parts[0], _I):
            name = "this page"
        if _JUST_BROWSER.match(name) and len(parts) > 1:  # "open chrome, go to X, click Y": the browser is only the way in
            parts = parts[1:]
            first = _OPEN.match(parts[0])
            name = first[1].strip("\"' ") if first else ""
        if name and _HERE.match(name):
            start = ("here", "")
        elif name and url_of(name):
            start = ("web", url_of(name))
        elif name and app_match(name):
            start = ("app", app_match(name))
    if not start:
        return None
    steps = [step_of(p) for p in parts[1:]]
    if not steps and re.match(r"^(?:navigate|explore|browse)(?: around| through)? ", request.strip(), _I):
        steps = [("look",)]  # "navigate python.org" on its own: open it and say what is there
    if not steps or not all(steps):
        return None
    fixed = []
    for s in steps:
        if s[0] == "into":  # "go to X": an address goes there, anything else is something on the page to click
            s = ("go", url_of(s[1])) if start[0] != "app" and url_of(s[1]) else ("click", s[1])
        fixed.append(s)
    return start, fixed


def words(step):
    """A step as a person would say it."""
    v, a = step[0], step[1:]
    return {"go": lambda: "open " + a[0], "app": lambda: "open " + a[0], "click": lambda: "click " + a[0], "press": lambda: "press " + a[0],
            "type": lambda: f"type {a[0]}" + (f" in {a[1]}" if a[1] else ""), "choose": lambda: f"choose {a[0]} from {a[1]}",
            "search": lambda: "search for " + a[0], "scroll": lambda: ("scroll to the " if a[0] in ("top", "bottom") else "scroll ") + a[0],
            "back": lambda: "go back", "forward": lambda: "go forward", "reload": lambda: "reload", "read": lambda: "read it to you", "look": lambda: "look around",
            "find": lambda: "find " + a[0]}[v]()


def _norm(s):
    """Lower case, letters and digits only."""
    return re.sub(r"[^\w]+", " ", s.lower()).strip()


def _stems(s):
    """The words that carry meaning, roughly stemmed, so "opening hours" finds "Hours" and "opens"."""
    return {re.sub(r"(?:ing|ers?|es|s|ed)$", "", w) if len(w) > 4 else w for w in _norm(s).split() if w not in _STOP}


def match(target, items):
    """The thing on the page or in the app that a name means: exact, then starts with it, then holds it as whole words,
    then has every one of its words. "the first result" and "the second link" count. None when nothing fits."""
    nth = re.match(r"^(?:the )?(first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th|top|last) (?:search )?(result|link|button|article|story|video|item|one)s?$", target.strip(), _I)
    if nth:
        kinds = ("button",) if nth[2].lower() == "button" else ("link",)
        body = [e for e in items if e["kind"] in kinds and e.get("main", True) and len(e["name"]) > 3]
        long = [e for e in body if len(e["name"].split()) > 2]  # "the first link" is the first story, not the site's own menu
        body = long if kinds[0] == "link" and len(long) > 2 else body
        at = {"first": 0, "1st": 0, "top": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2, "fourth": 3, "4th": 3, "fifth": 4, "5th": 4, "last": -1}[nth[1].lower()]
        return body[at] if body and at < len(body) else None
    want = _norm(target)
    if not want:
        return None
    named = [(e, _norm(e["name"])) for e in items if e["name"]]
    tests = (lambda n: n == want, lambda n: n.startswith(want + " "), lambda n: f" {want} " in f" {n} ",
             lambda n: bool(_stems(want)) and _stems(want) <= _stems(n))
    for test in tests:
        hits = [(e, n) for e, n in named if test(n)]
        if hits:
            return min(hits, key=lambda h: (len(h[1]), not h[0].get("main", True)))[0]
    return None


def _searches(item):
    """Is this box for searching? Enter there looks something up; in any other box it may send."""
    return bool(item and _SEARCH.search(item.get("hint", "") + " " + item["name"].lower()))


def field(name, items):
    """The text field a name means; with no name, the search box, else the only field."""
    fields = [e for e in items if e["kind"] == "field"]
    if name:
        hit = match(name, fields)
        return hit or next((e for e in fields if _norm(name) and _norm(name) in _norm(e.get("hint", ""))), None)
    find = [e for e in fields if _searches(e)]
    return find[0] if find else fields[0] if len(fields) == 1 else None


def passage(question, text, size=420):
    """The part of a page that answers best: the lines sharing the most words with the question, with the line after a
    heading. A "when" needs a number near it. "" when nothing on the page is about it."""
    want = _stems(question) - _ASK - {"how", "many"}
    when = re.match(r"\s*(?:when|how (?:%s|many)|what (?:year|date|day|time)|(?:the )?(?:population|height|elevation|area|length|price|cost|age))\b" % "|".join(_SAME), question, _I)
    same = {w: {w} | _stems(_SAME.get(w, "")) for w in want}
    lines = [l.strip() for l in text.splitlines() if l.strip()]
    if not want or not lines:
        return ""
    has = [sum(bool(same[w] & words) for w in want) / len(want) for words in map(_stems, lines)]
    score = [has[i] - len(l) / 4000 + (.1 if when and "how" in when[0].lower() and re.search(r"\d", l) else 0) - (1 if when and not re.search(r"\d", " ".join(lines[i:i + 3])) else 0) for i, l in enumerate(lines)]
    best = max(range(len(lines)), key=lambda i: score[i])
    if score[best] < 0 or has[best] < 0.6:
        return ""
    out = lines[best]
    for l in lines[best + 1:best + 4]:
        if len(out) > 120 or len(out) + len(l) > size:
            break
        out += "\n" + l
    return out[:size]


def _site(url):
    """The site an address belongs to, near enough to notice a jump: the last two parts of the host."""
    return ".".join((urllib.parse.urlparse(url).hostname or "").split(".")[-2:])


def _in_shell(h):
    """Is this app one where typed words run as commands?"""
    return h.kind == "app" and bool(_SHELL.search(h.name))


def _ask_first(h, tool, what, confirm):
    """Law 16's own yes for a command in a terminal or a key that commits something. A no stops the run."""
    if not confirm(tool, (what,)):
        raise Surprise(f"Okay, I did not {'type' if tool == 'type_text' else 'press'} {what}.")


def _ask_key(h, key, confirm):
    """Ask before a key that can send, press or delete. Not on paper (Notes, Word), not in a search box, and not for the
    Enter right after a command you just said yes to. In a terminal every other key asks."""
    here = getattr(h, "box", "")
    if here == "approved" and key in ("enter", "return"):
        return
    if _in_shell(h) or key in _COMMITS and here != "search" and not (h.kind == "app" and _PAPER.match(h.name)):
        _ask_first(h, "press_key", key, confirm)


def _guard(request, name, confirm, always=False):
    """Law 16's second look at one click, by the words really on it. Only your own words can allow an act that pays,
    sends, deletes, installs or grants, and even then it asks by itself."""
    acts = intent._acts(name) | langs.acts(name) | ({"send"} if re.search(r"\bsubmit\b", name, _I) else set())
    asked = intent._acts(request) | langs.acts(request) | ({"send"} if re.search(r"\bsubmit\b", request, _I) else set())
    if acts - asked or not intent.check(request, "click_text", (name,))[0]:
        raise Surprise(f"That one says \"{name}\", which you didn't ask for, so I left it alone.")
    if (acts or always) and not confirm("click_text", (name,)):
        raise Surprise(f"Okay, I did not click {name}.")


class Web:
    """Hands on a website, in her own browser window."""

    kind = "web"

    def __init__(self):
        """Open or find her window."""
        import browser
        self.b = browser.Browser()

    def go(self, url):
        """Open an address."""
        self.b.goto(url)
        self.allowed()

    def allowed(self):
        """Stop when the site is checking that a person is there. She is not one, and never tries to pass."""
        title, url = self.b.where()
        if re.match(r"just a moment|attention required|verif(?:y|ying) (?:that )?you|are you (?:a )?(?:human|robot)|access denied|security check", title or "", _I):
            raise Surprise(f"{_site(url)} is checking that a person is there, so that part is yours.")

    def seek(self, finder, tries=8):
        """Look for something, giving a slow page a few seconds to draw it."""
        import time
        for n in range(tries):
            items = self.b.elements()
            hit = finder(items)
            if hit or n == tries - 1:
                return hit, items
            time.sleep(0.5)

    def click(self, item):
        """Click it."""
        self.b.click(item)

    def type(self, item, text):
        """Type into it."""
        self.b.fill(item, text)

    def find(self, question):
        """Read this page, then up to HOPS more on the same site, for the part about the question. It only ever opens
        addresses the site itself links to, never a link that acts, and never leaves the site."""
        home, seen, trail = self.b.where()[1], set(), []
        for _ in range(HOPS + 1):
            title, url = self.b.where()
            seen.add(url.split("#")[0])
            got = passage(question, self.b.text())
            if got:
                said = got.splitlines()  # a "when" or "which version" is answered by the line with the number, not the heading over it
                number = re.search(r"\b(?:when|version|latest|newest|price|cost|how (?:many|much|long|old|far|big))\b", question, _I)
                self.b.show(next((l for l in said if number and re.search(r"\d", l)), said[0]), said[0])
                return got, title, url
            want, best = _stems(question), []
            for e in self.b.elements():
                href = e.get("href", "").split("#")[0]
                if e["kind"] == "link" and href.startswith("http") and _site(href) == _site(home) and href not in seen \
                        and not intent._acts(e["name"]) and not langs.acts(e["name"]) and not re.search(r"log ?out|sign ?out|unsubscribe", e["name"] + href, _I):
                    share = len(want & _stems(e["name"] + " " + urllib.parse.urlparse(href).path))
                    if share:
                        best.append((-share, len(e["name"]), href))
            if not best:
                break
            trail.append(min(best)[2])
            self.b.goto(trail[-1])
        raise Surprise(f"I looked through {len(seen)} page{'s' if len(seen) > 1 else ''} of {_site(home)} and did not find {question}.")


def hands(kind, target=""):
    """The hands for a site or an app, kept between commands."""
    if kind == "web":
        if _live["kind"] == "web":
            try:
                _live["hands"].b.where()
                return _live["hands"]
            except Exception:
                pass  # the window was closed since: open another
        _live.update(kind="web", hands=Web())
    else:
        import app_hands
        _live.update(kind="app", hands=app_hands.App(target))
    return _live["hands"]


def _around(h):
    """What is here and what can be opened from it, so you can say the next step."""
    title, url = h.b.where()
    if h.kind == "web":
        h.seek(lambda items: items, tries=4)
    items = [e for e in h.b.elements() if e.get("main", True)] or h.b.elements()
    names = list(dict.fromkeys(e["name"] for e in items if 2 < len(e["name"]) < 60 and (h.kind == "web" or e["kind"] != "field")))[:12]
    return f"This is {title or url}. " + ("I can open or press: " + ", ".join(names) + "." if names else "There is nothing here to press.")


def _near(target, items):
    """What is there instead, so you can say it again: the closest names, or the first few."""
    want = _stems(target)
    named = list(dict.fromkeys(e["name"] for e in items if 1 < len(e["name"]) < 50))
    close = [n for n in named if want & _stems(n)] or named
    return " I can see: " + ", ".join(close[:6]) + "." if close else ""


def perform(h, step, request, confirm):
    """Do one step with a pair of hands. Returns what to say, or None when there is nothing worth saying."""
    verb, args = step[0], step[1:]
    if verb == "press":
        _ask_key(h, args[0], confirm)
    h.box = ""  # what the last typing went into, for the key that may follow it
    if verb == "go":
        return h.go(args[0])
    if verb == "scroll":
        return h.b.scroll(args[0])
    if verb in ("back", "forward", "reload"):
        return h.b.history({"back": -1, "forward": 1, "reload": 0}[verb])
    if verb == "press":
        return h.b.press(args[0])
    if verb == "read":
        text = re.sub(r"\n{2,}", "\n", h.b.text()).strip()
        return text[:1500] + (" ..." if len(text) > 1500 else "") if text else "There is no text on it."
    if verb == "look":
        return _around(h)
    if verb == "find":
        got = h.find(args[0])
        return got[0] + (f"\n({got[1] or got[2]}, {got[2]})" if got[2] else "")
    if verb == "click":
        item, items = h.seek(lambda all_: match(args[0], all_))
        if not item:
            raise Surprise(f"I do not see {args[0]}." + _near(args[0], items))
        _guard(request, item["name"], confirm, always=_in_shell(h))
        return h.click(item)
    if verb == "choose":
        item, items = h.seek(lambda all_: match(args[1], [e for e in all_ if e["kind"] == "choice"]))
        if not item:
            raise Surprise(f"I do not see a list called {args[1]}." + _near(args[1], [e for e in items if e["kind"] == "choice"]))
        opts = [{"name": o, "kind": "option", "at": n} for n, o in enumerate(item["options"])]
        hit = match(args[0], opts)
        if not hit:
            raise Surprise(f"{item['name']} has no {args[0]}." + _near(args[0], opts))
        return h.b.choose(item, hit["at"])
    name = args[1] if verb == "type" else ""
    if _in_shell(h):
        _ask_first(h, "type_text", args[0], confirm)
    if h.kind == "app" and verb == "type" and not name:  # in an app, plain typing goes where the cursor is
        h.type(None, args[0])
        h.box = "approved" if _in_shell(h) else ""
        return None
    item, items = h.seek(lambda all_: field(name, all_))
    if not item and verb == "search":  # some sites hide the box behind a Search button
        button = match("search", items)
        if button:
            h.click(button)
            item, items = h.seek(lambda all_: field("", all_))
    if not item:
        raise Surprise((f"I do not see a field called {name}." if name else "I do not see a box to type in.") + _near(name, [e for e in items if e["kind"] == "field"]))
    if _SECRET.search(item.get("hint", "") + " " + item["name"]):
        raise Surprise("That field wants a password or a card number. Those are yours to type, not mine.")
    h.box = "approved" if _in_shell(h) else "search" if _searches(item) else ""
    if verb == "search":
        _ask_key(h, "enter", confirm)  # no search box here, so this may be where messages are written
    h.type(item, args[0])
    return h.b.press("enter") if verb == "search" else None


class Journal:
    """Law 16's record of one run: every step, every question and its answer, saved as it happens. What was meant for a
    password or card field is never written down."""

    def __init__(self, whole):
        """Start the record beside the planner's."""
        import planner
        self.path = os.path.join(planner._work_dir(), time.strftime("%Y%m%d-%H%M%S") + f"-{time.time_ns() % 10**9:09d}-hands.json")
        self.data = {"plan": [self.plain(s) for s in whole], "steps": [], "outcome": "running"}

    @staticmethod
    def plain(step):
        """A step in words, without anything secret."""
        return words(("type", "(hidden)", step[2]) if step[0] == "type" and _SECRET.search(step[2]) else step)

    def add(self, **row):
        """One more line, on disk before the next step starts."""
        self.data["steps"].append({"at": time.strftime("%H:%M:%S"), **row})
        self.save()

    def save(self):
        """Write it, readable only by you. A full disk never stops her."""
        try:
            with open(os.open(self.path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
                json.dump(self.data, f, indent=1)
        except OSError:
            pass

    def hide(self, step):
        """Typing that did not go through may have been aimed at a password field nobody called one, so its words go."""
        if step[0] == "type":
            told, bare = self.plain(step), words(("type", "(hidden)", step[2]))
            self.data["plan"] = [bare if p == told else p for p in self.data["plan"]]
            for row in self.data["steps"]:
                if row.get("step") == told:
                    row["step"] = bare

    def end(self, outcome):
        """How it finished."""
        self.data["outcome"] = outcome
        self.save()


def run(start, steps, request, log=None, confirm=None):
    """Show the plan, take one yes, do it, and stop at the first surprise. Returns what she says."""
    kind, target = start
    confirm = confirm or (lambda name, args: False)
    if len(steps) > MAX_STEPS:
        return f"That is {len(steps)} steps. I take {MAX_STEPS} at a time, so give me the first part."
    if kind == "app" and any(s[0] in ("back", "forward", "reload", "go") for s in steps):
        return "Back, forward and reload are for websites. In an app, tell me what to click."
    first = {"web": ("go", target), "app": ("app", target)}.get(kind)
    whole = ([first] if first else []) + steps
    plan = ", then ".join(words(s) for s in whole)
    if os.environ.get("SAMANTHA_HEADLESS") == "1" and os.environ.get("SAMANTHA_BROWSER_HEADLESS") != "1":
        return "Would " + plan + "."
    if (kind == "app" or any(s[0] not in FREE for s in steps)) and not confirm("navigate", (plan,)):
        return "Okay, I will not."
    book = Journal(whole)

    def ask(name, args):
        """Ask, and write down the answer."""
        yes = bool(confirm(name, args))
        book.add(asked=name, about=args[0], yes=yes)
        return yes
    said, did = [], 0
    try:
        h = hands(kind if kind != "here" else (_live["kind"] or "web"), target)
        if kind == "web":
            h.go(target)
        elif kind == "here" and h.kind == "web" and h.b.where()[1] == "about:blank":
            import tools
            url = (tools.current_tab().splitlines() or [""])[-1]
            if not url.startswith("http"):
                return "Which site? Name it, like wikipedia.org."
            h.go(url)
        for n, step in enumerate(steps):
            if _escape_down():
                book.end("Escape")
                return STOPPED
            if log:
                log(f"  [{words(step)}]")
            before = h.b.where()[1] if h.kind == "web" else ""
            book.add(step=book.plain(step))
            told = perform(h, step, request, ask)
            did += 1
            if told:
                said.append(told)
            if h.kind == "web":
                h.allowed()
            if h.kind == "web" and step[0] in ("click", "press", "search") and any(s[0] not in FREE for s in steps[n + 1:]):
                now = h.b.where()[1]
                if before.startswith("http") and _site(now) != _site(before):
                    raise Surprise(f"That took me from {_site(before)} to {_site(now)}, so I stopped there. Say the next step if that is right.")
    except Exception as e:  # a Surprise, or the browser's own errors, which are plain sentences already
        if did < len(steps):
            book.hide(steps[did])
        book.end(f"stopped after {did} of {len(steps)}: {e}")
        return "\n".join([*said, _so_far(did, steps) + str(e)])
    book.end("done")
    if h.kind == "web":
        title, url = h.b.where()
        if steps[-1][0] not in ("read", "find", "look"):
            said.append(f"Done. I'm on {title or url}" + (f", {url}." if title else "."))
    elif steps[-1][0] not in ("read", "find", "look"):
        said.append(f"Done, in {h.name}.")
    return "\n".join(said)


def _so_far(did, steps):
    """How far she got before a surprise."""
    return f"I did {did} of {len(steps)} steps, then stopped. " if did else ""


def route(query, log=None, confirm=None):
    """The way in from tools.do: the reply when this is an instruction to use a site or an app, else None. A lone
    "click Pricing", "scroll down" or "go back" counts while she still has a site or an app open."""
    got = parse(query)
    if got:
        start, steps = got
        import tools
        if start[0] == "web" and len(steps) == 1 and steps[0][0] == "search" and any(tools._url(s) == start[1] or s + "." in start[1] for s in tools.SITE_SEARCH):
            return None  # "go to youtube and search lofi": her site search opens it in your own browser, no window of hers
        if confirm is None and any(s[0] not in FREE for s in steps):
            return None  # nobody to ask
        return run(start, steps, query, log=log, confirm=confirm)
    if _live["kind"]:
        parts = [step_of(p) for p in clauses(query)]
        if parts and all(parts) and all(s[0] in ("click", "look", "scroll", "back", "forward", "reload", "press", "choose", "type") or len(parts) > 1 and s[0] != "into" for s in parts):
            return run(("here", ""), parts, query, log=log, confirm=confirm)
    return None
