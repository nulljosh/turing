"""Things to do at a time: "every weekday at 8am, what's the weather". Honest about what that means here: nothing of hers runs while
she is closed, so a scheduled ask happens the first time you talk to her (or open her) after its time, once, and says so.

    every day at 8am, give me my morning brief        every monday at 9, how much disk space do i have
    every hour, check my watched pages                 what's scheduled          cancel the 8am one

Only asks that read or look things up can be scheduled. Anything that writes, sends or deletes needs your yes at that moment, so it is
refused when you schedule it. Kept in ~/.samantha/schedule.json. A real alarm at a real time is new_reminder's job: Reminders is always on.
"""
import datetime
import re

import keep

MOST = 20
_I = re.I
_DAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
_AT = r"(\d{1,2})(?::(\d\d))? ?(am|pm|a\.m\.|p\.m\.)?|(noon|midnight)"
WHEN = re.compile(rf"^(?:every|each) (hour|day|morning|evening|night|weekday|weekend|{'|'.join(_DAYS)})s?(?: at (?:{_AT}))?(?:,|:)? (?:please |go |do )*(.+)$|^(?:daily|hourly)(?: at (?:{_AT}))?(?:,|:)? (.+)$", _I | re.S)
_USUAL = {"morning": (8, 0), "evening": (18, 0), "night": (21, 0)}


def now():
    """This moment. The tests put a clock of their own here."""
    return datetime.datetime.now()


def _parse(words):
    """({"on", "h", "m", "ask"}, None) for a schedule sentence, or (None, why not)."""
    m = WHEN.match(words.strip())
    if not m:
        return None, 'Say it like "every weekday at 8am, what\'s the weather".'
    if m.group(1):
        on, h, mins, half, named, ask = (m.group(i) for i in range(1, 7))
        ask = m.group(6)
    else:
        on, h, mins, half, named, ask = ("hour" if words.strip().lower().startswith("hourly") else "day"), m.group(7), m.group(8), m.group(9), m.group(10), m.group(11)
    on = on.lower()
    if named:
        h, mins, half = (12 if named.lower() == "noon" else 0), 0, None
    elif h:
        h, mins = int(h), int(mins or 0)
        half = (half or "").replace(".", "").lower()
        if h > 23 or mins > 59 or (half and not 1 <= h <= 12):
            return None, "That is not a time I know. Say it like 8am or 17:30."
        h = h % 12 + 12 * (half == "pm") if half else h
    else:
        h, mins = _USUAL.get(on, (0 if on == "hour" else 8, 0))
    return {"on": on if on not in _USUAL else "day", "h": h, "m": mins, "ask": ask.strip().rstrip(".")}, None


def _last_time(job, at):
    """The latest moment at or before `at` when a job was due."""
    if job["on"] == "hour":
        return at.replace(minute=0, second=0, microsecond=0)
    t = at.replace(hour=job["h"], minute=job["m"], second=0, microsecond=0)
    for back in range(8):
        d = t - datetime.timedelta(days=back)
        right = job["on"] == "day" or (job["on"] == "weekday" and d.weekday() < 5) or (job["on"] == "weekend" and d.weekday() > 4) or job["on"] == _DAYS[d.weekday()]
        if d <= at and right:
            return d
    return t - datetime.timedelta(days=7)


def _said(job):
    """A job as you would say it."""
    if job["on"] == "hour":
        return f"every hour: {job['ask']}"
    clock = datetime.time(job["h"], job["m"]).strftime("%I:%M %p").lstrip("0").replace(":00 ", " ")
    return f"every {job['on'].capitalize() if job['on'] in _DAYS else job['on']} at {clock}: {job['ask']}"


def _jobs():
    """The kept jobs that are whole; a line someone broke by hand is skipped."""
    return [j for j in keep.load("schedule", []) if isinstance(j, dict) and all(k in j for k in ("on", "h", "m", "ask", "since"))]


def schedule_ask(request):
    """Ask her something at a set time, over and over: 'every weekday at 8am, what's the weather'. It runs the next time you open her after that time, never in the background. Only things that look something up. Asks first."""
    import tools
    job, why = _parse(request)
    if why:
        return why
    import tools_routines
    steps = tools_routines.steps(job["ask"]) or [job["ask"]]
    called = [c for s in steps for c in tools.plan(s)]
    if not called:
        return f'I do not know how to do "{job["ask"]}" on my own. Try it now first, then schedule it.'
    if any(name in tools.WRITES for name, _ in called):
        return "I only schedule things that look something up. Anything that writes or sends needs your yes when it happens. For a nudge at a time, ask me to remind you."
    jobs = _jobs()
    if len(jobs) >= MOST:
        return f"I keep {MOST} scheduled asks at most. Cancel one first."
    job["since"] = now().isoformat(timespec="seconds")
    if any(_said(j) == _said(job) for j in jobs):
        return "That is already scheduled."
    keep.save("schedule", jobs + [job])
    return f"Scheduled, {_said(job)}. I do not run in the background: I answer it the first time you open me or talk to me after that."


def list_schedule():
    """What is scheduled."""
    return "\n".join(f"{i}. {_said(j)}" for i, j in enumerate(_jobs(), 1)) or "Nothing is scheduled."


def cancel_schedule(which):
    """Cancel scheduled asks: by number, by words from it, or all of them. Asks first."""
    jobs, which = _jobs(), which.strip().lower()
    if which in ("all", "everything", "all of them"):
        gone = jobs
    elif which.isdigit():
        gone = jobs[int(which) - 1:int(which)] if int(which) else []
    else:
        gone = [j for j in jobs if which.replace(" ", "") in _said(j).lower().replace(" ", "")] if which else []
        if len(gone) > 1:
            return "That matches more than one:\n" + "\n".join(_said(j) for j in gone)
    if not gone:
        return f"Nothing scheduled matches {which or 'that'}."
    keep.save("schedule", [j for j in jobs if j not in gone])
    return "Cancelled: " + "; ".join(_said(j) for j in gone) + "."


def due(ask):
    """Run what came due since each job last ran, and return the answers as one piece of text ("" when nothing was due). ask(sentence)
    answers one; a job is marked as done before it runs, so one that breaks never repeats on every turn. A week away is still one answer."""
    jobs, at, out = _jobs(), now(), []
    ready = [j for j in jobs if _last_time(j, at).isoformat() > j["since"]]
    if not ready:
        return ""
    for j in ready:
        j["since"] = at.isoformat(timespec="seconds")
    keep.save("schedule", jobs)
    for j in ready:
        out.append(f"Scheduled, {_said(j)}\n{ask(j['ask']) or 'I had no answer.'}")
    return "\n\n".join(out)


def late(log):
    """due(), answered by a session that says no to every write: what chat and the apps call once a turn. A job that breaks is a sentence."""
    import harness
    try:
        return due(harness.Session(log=log).ask)
    except (OSError, ValueError, TypeError, KeyError) as e:
        return f"A scheduled ask did not work: {e}."


TOOLS = (schedule_ask, list_schedule, cancel_schedule)
WRITES = {"schedule_ask", "cancel_schedule"}
HIDDEN = {f.__name__ for f in TOOLS}
ROUTES = (
    (WHEN, "schedule_ask", lambda m: m.group(0)),
    (re.compile(r"^(?:what(?:'s| is)|show(?: me)?|list)(?: all)?(?: my| the)? (?:scheduled(?: (?:asks|tasks|things))?|schedules|scheduled tasks)$", _I), "list_schedule", None),
    (re.compile(r"^(?:cancel|delete|remove|stop) (?:the |my )?(?:scheduled (?:ask|task|thing)s? )(?:number |#)?(.+)$|^(?:cancel|delete|remove|stop) (all)(?: of)?(?: my| the)? scheduled (?:asks|tasks|things)$|^(?:cancel|delete|remove|stop) (?:the |my )?(\d{1,2}(?::\d\d)? ?(?:am|pm)) one$", _I), "cancel_schedule", lambda m: m.group(1) or m.group(2) or m.group(3)),
)
