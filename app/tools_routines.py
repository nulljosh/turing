"""Routines: teach her a few steps once, then run them by name, the way other assistants have skills.

    when I say wrap up, turn on do not disturb; pause the music; what's on my calendar tomorrow
    wrap up                                  list my routines
    save that as a routine called tidy       forget the wrap up routine

A routine is only the sentences you typed, kept in ~/.samantha/routines.json. Each one goes back through the same router when it runs,
so a step that writes or sends still asks you first, every time. A step she would not understand is refused when you teach it, not
found out later, and a routine cannot be named after something she already does.
"""
import re

import keep

MOST_STEPS = 12
RECENT = []  # the commands run in this process, newest last: what "save that as a routine" means. Never a sentence she read.
_I = re.I
_NAME = r"[\"']?([\w][\w' -]{1,40}?)[\"']?"
TEACH = re.compile(rf"^(?:when(?:ever)? i say|(?:make|create|add|save|teach (?:you|yourself)|learn) a (?:new )?(?:routine|skill|shortcut phrase) (?:called|named)) {_NAME}(?:,|:| do| then| that does)+ (?:do |run )?(.+)$", _I | re.S)
# words that already mean something to a chat before any tool is asked
_TAKEN = re.compile(r"^(?:good|bad|wrong|yes|no|stop|exit|quit|voice|face|video|talk|again|history|skip|cancel|help|hi|hello|hey|thanks?|thank you)$", _I)


def _key(name):
    """A routine's name as it is looked up: lower case, one space between words."""
    return " ".join(re.sub(r"[^\w' -]", " ", name.lower()).split())


def split(words):
    """The steps in a sentence: a semicolon or a new line between them, else "then", else commas when every piece is a command."""
    import tools
    if re.search(r"[;\n]", words):
        parts = re.split(r"[;\n]", words)
    elif re.search(r"\bthen\b", words, _I):
        parts = re.split(r",? (?:and )?then ", words, flags=_I)
    else:
        parts = re.split(r",? and |, ", words)
        if not all(tools.plan(p.strip()) for p in parts):
            parts = [words]
    return [re.sub(r"^(?:and |then |do )+", "", p.strip(), flags=_I).rstrip(".") for p in parts if p.strip()]


def _refuse(name, steps):
    """Why this cannot be a routine, or None."""
    import tools
    if not name or _TAKEN.match(name) or tools.plan(name):
        return f'"{name}" already means something to me, so pick another name.'
    if not steps:
        return "What should it do? Put a semicolon between the steps."
    if len(steps) > MOST_STEPS:
        return f"That is {len(steps)} steps. I keep {MOST_STEPS} at most."
    for s in steps:
        if not tools.plan(s) or tools.plan(s)[0][0] in TOOL_NAMES:
            return f'I do not know how to do "{s}", so I did not save it. Try that step on its own first.'
    return None


def save_routine(request):
    """Teach her a routine: a name, then the steps to run when you say it. Takes 'name<TAB>step; step'. Asks first."""
    name, _, words = request.partition("\t")
    name = _key(name)
    steps = split(words)
    why = _refuse(name, steps)
    if why:
        return why
    kept = keep.load("routines", {})
    new = name not in kept
    kept[name] = steps
    keep.save("routines", kept)
    return f'{"Saved" if new else "Changed"}. Say "{name}" and I will: ' + "; ".join(steps) + "."


def keep_steps(request):
    """Save what she just did as a routine. Takes 'how many<TAB>name'. Asks first."""
    n, _, name = request.partition("\t")
    n = int(n) if n.isdigit() else 1
    if not RECENT:
        return "I have not done anything yet that I could save."
    return save_routine(f"{name}\t" + "; ".join(RECENT[-n:]))


def list_routines():
    """The routines you taught her, with their steps."""
    kept = keep.load("routines", {})
    return "\n".join(f"{n}: {'; '.join(s)}" for n, s in sorted(kept.items())) or 'No routines yet. Teach me one: "when I say wrap up, pause the music; turn on do not disturb".'


def forget_routine(name):
    """Forget one routine you taught her. Asks first."""
    kept, name = keep.load("routines", {}), _key(name)
    if name not in kept:
        return f"I have no routine called {name}."
    del kept[name]
    keep.save("routines", kept)
    return f"Forgot the {name} routine."


def steps(said):
    """The steps of the routine this sentence names, or None."""
    m = re.match(r"^(?:run |do |start )?(?:my |the )?(.+?)(?: routine| skill)?$", said.strip(), _I)
    kept = keep.load("routines", {}) if m else {}
    got = kept.get(_key(said)) or kept.get(_key(m.group(1))) if m else None
    return [s for s in got if isinstance(s, str)][:MOST_STEPS] if isinstance(got, list) else None


def ran(said):
    """Note a command that worked, so "save that as a routine" knows what "that" is."""
    import tools
    called = tools.plan(said)
    if called and called[0][0] not in TOOL_NAMES:
        RECENT.append(said)
        del RECENT[:-MOST_STEPS]


TOOLS = (save_routine, keep_steps, list_routines, forget_routine)
TOOL_NAMES = {f.__name__ for f in TOOLS}
WRITES = {"save_routine", "keep_steps", "forget_routine"}
HIDDEN = set(TOOL_NAMES)
ROUTES = (
    (TEACH, "save_routine", lambda m: f"{m.group(1)}\t{m.group(2)}"),
    (re.compile(rf"^(?:save|keep|remember|turn) (?:that|this|it|what (?:you|we|i) just did|(?:the|those|these) last (\d{{1,2}}) (?:steps|things|commands)) (?:as|into) a (?:routine|skill)(?: called| named) {_NAME}$", _I), "keep_steps", lambda m: f"{m.group(1) or 1}\t{m.group(2)}"),
    (re.compile(r"^(?:list|show(?: me)?|what are) (?:all )?(?:my |the )?(?:routines|skills)$|^what (?:routines|skills) (?:do i have|have i taught you|do you know)$", _I), "list_routines", None),
    (re.compile(rf"^(?:forget|delete|remove) (?:the |my )?(?:routine|skill) (?:called |named )?{_NAME}$|^(?:forget|delete|remove) (?:the |my )?{_NAME} (?:routine|skill)$", _I), "forget_routine", lambda m: m.group(1) or m.group(2)),
)
