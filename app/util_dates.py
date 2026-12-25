"""Samantha's time and date tools: the time in a city, today's date, days until a date, and exact date arithmetic.
Split out of tools_util.py, which re-exports every name here, so callers and the ROUTES table are unchanged."""
import re
from datetime import date, datetime
from zoneinfo import ZoneInfo, available_timezones


# ---------- time and dates ----------

_ZONES = {"tokyo": "Asia/Tokyo", "london": "Europe/London", "paris": "Europe/Paris", "berlin": "Europe/Berlin",
          "new york": "America/New_York", "los angeles": "America/Los_Angeles", "vancouver": "America/Vancouver",
          "toronto": "America/Toronto", "chicago": "America/Chicago", "denver": "America/Denver", "sydney": "Australia/Sydney",
          "dubai": "Asia/Dubai", "singapore": "Asia/Singapore", "hong kong": "Asia/Hong_Kong", "mumbai": "Asia/Kolkata",
          "delhi": "Asia/Kolkata", "moscow": "Europe/Moscow", "seoul": "Asia/Seoul", "beijing": "Asia/Shanghai",
          "shanghai": "Asia/Shanghai", "cairo": "Africa/Cairo", "sao paulo": "America/Sao_Paulo",
          "mexico city": "America/Mexico_City", "auckland": "Pacific/Auckland", "honolulu": "Pacific/Honolulu"}


_ZONE_SHORT = {"nyc": "America/New_York", "new york city": "America/New_York", "la": "America/Los_Angeles", "sf": "America/Los_Angeles",
               "san francisco": "America/Los_Angeles", "dc": "America/New_York", "washington": "America/New_York", "washington dc": "America/New_York",
               "seattle": "America/Los_Angeles", "las vegas": "America/Los_Angeles", "san diego": "America/Los_Angeles", "boston": "America/New_York",
               "miami": "America/New_York", "atlanta": "America/New_York", "philadelphia": "America/New_York", "houston": "America/Chicago",
               "dallas": "America/Chicago", "austin": "America/Chicago", "montreal": "America/Toronto", "ottawa": "America/Toronto", "calgary": "America/Edmonton",
               "barcelona": "Europe/Madrid", "milan": "Europe/Rome", "munich": "Europe/Berlin", "frankfurt": "Europe/Berlin", "geneva": "Europe/Zurich",
               "edinburgh": "Europe/London", "manchester": "Europe/London", "kyiv": "Europe/Kyiv", "osaka": "Asia/Tokyo", "kyoto": "Asia/Tokyo",
               "bangalore": "Asia/Kolkata", "kolkata": "Asia/Kolkata", "abu dhabi": "Asia/Dubai", "tel aviv": "Asia/Jerusalem", "hanoi": "Asia/Bangkok",
               "ho chi minh city": "Asia/Ho_Chi_Minh", "bali": "Asia/Makassar", "kathmandu": "Asia/Kathmandu", "shenzhen": "Asia/Shanghai", "cape town": "Africa/Johannesburg",
               "rio": "America/Sao_Paulo", "rio de janeiro": "America/Sao_Paulo", "buenos aires": "America/Argentina/Buenos_Aires", "wellington": "Pacific/Auckland",
               "hawaii": "Pacific/Honolulu", "california": "America/Los_Angeles", "texas": "America/Chicago", "florida": "America/New_York",
               # countries on one clock
               "japan": "Asia/Tokyo", "india": "Asia/Kolkata", "china": "Asia/Shanghai", "south korea": "Asia/Seoul", "korea": "Asia/Seoul", "uk": "Europe/London",
               "england": "Europe/London", "scotland": "Europe/London", "ireland": "Europe/Dublin", "france": "Europe/Paris", "germany": "Europe/Berlin",
               "italy": "Europe/Rome", "spain": "Europe/Madrid", "greece": "Europe/Athens", "turkey": "Europe/Istanbul", "netherlands": "Europe/Amsterdam",
               "belgium": "Europe/Brussels", "switzerland": "Europe/Zurich", "austria": "Europe/Vienna", "sweden": "Europe/Stockholm", "norway": "Europe/Oslo",
               "denmark": "Europe/Copenhagen", "finland": "Europe/Helsinki", "poland": "Europe/Warsaw", "ukraine": "Europe/Kyiv", "egypt": "Africa/Cairo",
               "israel": "Asia/Jerusalem", "thailand": "Asia/Bangkok", "vietnam": "Asia/Ho_Chi_Minh", "philippines": "Asia/Manila", "pakistan": "Asia/Karachi",
               "nigeria": "Africa/Lagos", "kenya": "Africa/Nairobi", "south africa": "Africa/Johannesburg", "iceland": "Atlantic/Reykjavik"}


# what people type for a zone. Pacific, Mountain, Central and Eastern follow daylight time: "3pm PST" in July means
# Pacific time, the way everyone uses it, not a fixed UTC-8.
_TZ_ABBR = {"pst": "America/Los_Angeles", "pdt": "America/Los_Angeles", "pt": "America/Los_Angeles", "pacific": "America/Los_Angeles",
            "mst": "America/Denver", "mdt": "America/Denver", "mt": "America/Denver", "mountain": "America/Denver",
            "cst": "America/Chicago", "cdt": "America/Chicago", "ct": "America/Chicago", "central": "America/Chicago",
            "est": "America/New_York", "edt": "America/New_York", "et": "America/New_York", "eastern": "America/New_York",
            "gmt": "UTC", "utc": "UTC", "bst": "Europe/London", "cet": "Europe/Paris", "cest": "Europe/Paris",
            "jst": "Asia/Tokyo", "kst": "Asia/Seoul", "ist": "Asia/Kolkata", "aest": "Australia/Sydney", "hst": "Pacific/Honolulu"}


def _zone(key):
    """The clock for a city, a country that keeps one, or a zone's own name, or None. Every city the zone list names works
    ("rome", "nairobi"), and "here" is this Mac's own."""
    if key == "here":
        return datetime.now().astimezone().tzinfo
    name = key.replace(" ", "_")
    try:
        return ZoneInfo(_TZ_ABBR.get(key) or _ZONES.get(key) or _ZONE_SHORT.get(key) or next((z for z in sorted(available_timezones()) if "/" in z and name in (z.lower(), z.lower().split("/")[-1])), ""))
    except Exception:
        return None


def _shown(key):
    """A place the way it is written: NYC, New York, CEST, here."""
    return key if key == "here" else key.upper() if len(key) <= (4 if key in _TZ_ABBR else 3) else key.title()


def _apart(a, b):
    """"Tokyo is 17 hours ahead of Vancouver. It is ...", for two places whose clocks are known."""
    now = datetime.now(_zone(a))
    there = now.astimezone(_zone(b))
    minutes = int((there.utcoffset() - now.utcoffset()).total_seconds() // 60)
    clocks = " and ".join(f"{_hm(d)}{'' if d.date() == now.date() else f' on {_DAY_NAMES[d.weekday()]}'} {'' if k == 'here' else 'in '}{_shown(k)}" for d, k in ((now, a), (there, b)))
    if not minutes:
        return f"No difference. It is {clocks}."
    h, m = divmod(abs(minutes), 60)
    gap = " ".join(f"{n} {word}{'' if n == 1 else 's'}" for n, word in ((h, "hour"), (m, "minute")) if n)
    side = f"{'ahead of' if minutes > 0 else 'behind'} {_shown(a)}"
    return f"{_shown(b)[:1].upper()}{_shown(b)[1:]} is {gap} {side}. It is {clocks}."


def time_in(place=""):
    """The current time in a city or a country on one clock (Tokyo, Rome, NYC, Japan), here when no place is given, and the time
    difference when two are ("london and tokyo"). Trailing filler ("right now", "at the moment") is ignored: dogfood 5.11.2
    found "london right now" asked for a zone called "london right"."""
    key = re.sub(r"\s*\b(?:right now|right|now|currently|at the moment|today|please)\b\s*$", "", place.lower().strip()).strip()
    key = re.sub(r"^(?:the|in)\s+", "", key).strip(" ?.,")
    if key in ("", "here"):
        return datetime.now().strftime("It is %-I:%M %p.")
    pair = [re.sub(r"^(?:the|in)\s+", "", p.strip()) for p in key.split(" and ")]
    unknown = next((p for p in pair if not _zone(p)), None)
    if unknown or len(pair) > 2:
        return f"I do not know the time zone for {unknown or key}."
    if len(pair) == 2:
        return _apart(*pair)
    return datetime.now(_zone(key)).strftime(f"It is %-I:%M %p on %A in {_shown(key)}.")


_CLOCK = re.compile(r"(noon|midnight|\d{1,2}(?::\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.)?)", re.I)


def _tz(name):
    """A zone from a city, an abbreviation or an IANA name, and how to say it; None when it is not one."""
    key = name.lower().strip().removesuffix(" time").strip()
    zone = _zone(key)
    return (zone, name.strip() if "/" in key else _shown(key)) if zone else None


def _clock_of(text):
    """(hour, minute) from "3pm", "3:30 pm", "15:30", "noon" or "midnight", or None."""
    t = text.lower().replace(".", "").replace(" ", "")
    if t in ("noon", "midnight"):
        return (12 if t == "noon" else 0), 0
    m = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?(am|pm)?", t)
    if not m:
        return None
    h, mi, half = int(m.group(1)), int(m.group(2) or 0), m.group(3)
    if mi > 59 or (half and not 1 <= h <= 12) or (not half and h > 23):
        return None
    return (h % 12 + (12 if half == "pm" else 0)) if half else h, mi


def _hm(d):
    """3:05 PM."""
    return f"{d.hour % 12 or 12}:{d.minute:02d} {'AM' if d.hour < 12 else 'PM'}"


def convert_time(request):
    """A time in one zone as the time in another, today: "3pm PST in Tokyo", "15:30 London to New York", "9am in Sydney"
    (from here). Cities, zone abbreviations (PST, EST, GMT, JST...) and IANA names; daylight time handled."""
    m = re.fullmatch(r"\s*(noon|midnight|\d{1,2}(?::\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.)?)\s*(.*?)\s*\b(?:in|to)\s+(.+?)\s*", request, re.I)
    if not m:
        return 'Say it like "3pm PST in Tokyo" or "15:30 London to New York".'
    hm = _clock_of(m.group(1))
    if not hm:
        return f"{m.group(1).strip()} is not a time I can read. Try 3pm, 3:30 pm or 15:30."
    src_text = re.sub(r"^(?:in|from)\s+", "", m.group(2).strip(), flags=re.I)
    src = _tz(src_text) if src_text else (datetime.now().astimezone().tzinfo, "here")
    dst = _tz(m.group(3))
    if not src or not dst:
        return f"I do not know the time zone for {(m.group(3) if not dst else src_text).strip()}."
    today = datetime.now(src[0]).date()
    start = datetime(today.year, today.month, today.day, *hm, tzinfo=src[0])
    end = start.astimezone(dst[0])
    return f"{_hm(start)} {src[1]} is {_hm(end)} on {_DAY_NAMES[end.weekday()]} in {dst[1]}."


def current_date():
    """Today's date and weekday."""
    return datetime.now().strftime("It is %A, %B %-d, %Y.")


_HOLIDAYS = {"christmas": (12, 25), "new year": (1, 1), "new years": (1, 1), "halloween": (10, 31),
             "canada day": (7, 1), "valentines day": (2, 14), "valentine's day": (2, 14)}


def days_until(target):
    """How many days from today until a date (2026-12-25, dec 25 2026, july 4) or a holiday (christmas, halloween, new year)."""
    key, today = re.sub(r"'|^the |\s+day$", "", target.lower().strip()).strip(" ?."), date.today()  # "new year's day" is "new years"
    if re.fullmatch(r"\d{4}", key):  # a bare year is its first day
        key = f"{key}-01-01"
    d = _day(key)
    if not d:
        return 'Give me a date like 2026-12-25, or a holiday like christmas.'
    n = (d - today).days
    return "That is today." if n == 0 else f"{abs(n)} day{'s' * (abs(n) != 1)} {'until' if n > 0 else 'since'} {d.strftime('%B %-d, %Y')}."


_MONTHS = {m: i for i, m in enumerate(("january", "february", "march", "april", "may", "june", "july", "august",
                                         "september", "october", "november", "december"), 1)}
_MONTHS.update({m[:3]: i for m, i in list(_MONTHS.items())})
_MONTHS["sept"] = 9
_COUNT = {"a": 1, "an": 1, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}


def _easter(y):
    """Easter Sunday of a year (the anonymous Gregorian rule)."""
    a, b, c = y % 19, y // 100, y % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    n = h + k - 7 * ((a + 11 * h + 22 * k) // 451) + 114
    return date(y, n // 31, n % 31 + 1)


def _day(text):
    """A date from what people type: today, tomorrow, yesterday, 2026-12-25, July 4 1976, 4 July 1976, or a holiday
    (its next date). None when it is not one, or not a real day."""
    t = re.sub(r"[,.]|\b(?:the|of)\b|(?<=\d)(?:st|nd|rd|th)\b", " ", text.lower()).split()
    key, today = " ".join(t), date.today()
    try:
        if key in ("today", "now"):
            return today
        if key in ("tomorrow", "yesterday"):
            return date.fromordinal(today.toordinal() + (1 if key == "tomorrow" else -1))
        if t and t[0] == "easter" and len(t) < 3:
            y = int(t[1]) if len(t) == 2 else today.year
            return _easter(y + (len(t) == 1 and _easter(y) < today))
        if len(t) > 1 and re.fullmatch(r"\d{4}", t[-1]) and " ".join(t[:-1]) in _HOLIDAYS:  # "christmas 2027"
            return date(int(t[-1]), *_HOLIDAYS[" ".join(t[:-1])])
        if key in _HOLIDAYS:
            d = date(today.year, *_HOLIDAYS[key])
            return d if d >= today else date(today.year + 1, *_HOLIDAYS[key])
        if len(t) == 1:
            return date.fromisoformat(t[0])
        if len(t) == 3 and t[0] in _MONTHS and t[1].isdigit() and t[2].isdigit():
            return date(int(t[2]), _MONTHS[t[0]], int(t[1]))
        if len(t) == 3 and t[1] in _MONTHS and t[0].isdigit() and t[2].isdigit():
            return date(int(t[2]), _MONTHS[t[1]], int(t[0]))
        if len(t) == 2 and (t[0] in _MONTHS and t[1].isdigit() or t[1] in _MONTHS and t[0].isdigit()):  # "dec 25": its next date
            month, day = (_MONTHS[t[0]], int(t[1])) if t[0] in _MONTHS else (_MONTHS[t[1]], int(t[0]))
            d = date(today.year, month, day)
            return d if d >= today else date(today.year + 1, month, day)
    except (ValueError, OverflowError):
        return None
    return None


def _shift(d, n, unit):
    """d moved by n days, weeks, months or years. A month or year landing past the month's end keeps to its last day."""
    if unit in ("day", "week"):
        return date.fromordinal(d.toordinal() + n * (7 if unit == "week" else 1))
    months = d.month - 1 + n * (12 if unit == "year" else 1)
    y, m = d.year + months // 12, months % 12 + 1
    last = (date(y + (m == 12), m % 12 + 1, 1).toordinal() - 1) - date(y, m, 1).toordinal() + 1
    return date(y, m, min(d.day, last))


_MONTH_NAMES = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
_DAY_NAMES = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")


def _long(d):
    """July 4, 1976. Spelled out by hand: strftime's %Y writes year 1 as "1" on Linux and "0001" on macOS."""
    return f"{_MONTH_NAMES[d.month - 1]} {d.day}, {d.year}"


def _say(d):
    """A date the way she says it: Sunday, July 4, 1976."""
    return f"{_DAY_NAMES[d.weekday()]}, {_long(d)}"


def date_math(question):
    """Dates worked out exactly. Takes "100 days from now", "3 weeks ago", "2 months after 2026-01-31",
    "weekday July 4 1976" or "between 2026-01-01 and christmas"."""
    q = question.strip().lower().rstrip("?").strip()
    # "what's the date in 30 days", "the date 10 days ago": the question words come off, "in N days" is "N days from now"
    q = re.sub(r"^(?:what(?:'s| is| was| will)(?: be)? )?(?:the )?date (?:is |be |was )?", "", q)
    q = re.sub(r"^in ((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s?)$", r"\1 from now", q)
    bad = 'Say it like "100 days from now", "weekday July 4 1976" or "between 2026-01-01 and 2026-12-25".'
    try:
        m = re.fullmatch(r"(\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (day|week|month|year)s? (from|after|before|ago)(?: (.+))?", q)
        if m:
            n = int(m.group(1)) if m.group(1).isdigit() else _COUNT[m.group(1)]
            base = date.today() if m.group(3) == "ago" or m.group(4) in (None, "now", "today") else _day(m.group(4))
            if m.group(3) == "ago" and m.group(4) or base is None:
                return bad
            d = _shift(base, -n if m.group(3) in ("before", "ago") else n, m.group(2))
            said = q + " now" if q.endswith(" from") else q  # the router drops a trailing "now" as filler
            return f"{said[0].upper() + said[1:]} is {_say(d)}."
        m = re.fullmatch(r"weekday (.+)", q)
        if m:
            d = _day(m.group(1))
            if not d:
                return bad
            tense = "is" if d == date.today() else "was" if d < date.today() else "will be"
            return f"{_long(d)} {tense} a {_DAY_NAMES[d.weekday()]}."
        m = re.fullmatch(r"between (.+?) and (.+)", q)
        if m:
            a, b = _day(m.group(1)), _day(m.group(2))
            if not a or not b:
                return bad
            n = abs((b - a).days)
            return f"{n:,} day{'s' * (n != 1)} between {_long(a)} and {_long(b)}."
    except (ValueError, OverflowError):
        return "That date is out of range: I can do years 1 to 9999."
    return bad
