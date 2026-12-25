"""What is going on out there: the headlines from BBC News' own public feeds, the forecast, and money rates. Read when you ask, never on a timer.

    what's happening in the news
    technology headlines
    will it rain tomorrow

Only the feed is fetched, and nothing about you is sent. The forecast finds you the way her weather does, by your connection. The words are someone else's, so untrusted.py fences them.
"""
import html
import json
import re
import urllib.parse
import urllib.request
from datetime import date

SHOWN = 8
FEED = "https://feeds.bbci.co.uk/news/{}rss.xml"
SECTIONS = {"world": "world", "business": "business", "tech": "technology", "technology": "technology", "science": "science_and_environment",
            "health": "health", "politics": "politics", "entertainment": "entertainment_and_arts", "canada": "world/us_and_canada",
            "canadian": "world/us_and_canada", "us": "world/us_and_canada", "american": "world/us_and_canada", "europe": "world/europe", "european": "world/europe",
            "asia": "world/asia", "africa": "world/africa"}


def _titles(xml):
    """The headline of every item in a feed, in its order, each once."""
    out = []
    for item in re.findall(r"(?s)<item>(.*?)</item>", xml):
        m = re.search(r"(?s)<title>\s*(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?\s*</title>", item)
        title = re.sub(r"\s+", " ", html.unescape(m.group(1))).strip() if m else ""
        if title and title not in out:
            out.append(title)
    return out


def _feed(name):
    """The headlines of one section, or the front page for ""."""
    req = urllib.request.Request(FEED.format(SECTIONS[name] + "/" if name else ""), headers={"user-agent": "turing-ask/1.0"})
    with urllib.request.urlopen(req, timeout=8) as r:
        return _titles(r.read(2_000_000).decode("utf-8", "replace"))


def headlines(section):
    """Today's top news headlines, from BBC News. Takes a section (world, business, technology, science, health, politics...), a word
    to look for in them (ukraine), or nothing."""
    name = section.strip().lower()
    about = name if name and name not in SECTIONS else ""
    try:
        titles = _feed("" if about else name)
        if about:
            words = re.findall(r"\w{3,}", about) or [about]
            found = [t for t in dict.fromkeys(titles + _feed("world")) if all(w in t.lower() for w in words)]
            if not found:
                return f"Nothing about {section.strip()} in the BBC's top headlines right now."
            titles = found
    except (OSError, ValueError):
        return "I couldn't reach the news just now. Try again in a minute."
    if not titles:
        return "The news came back empty just now. Try again in a minute."
    return "From BBC News:\n" + "\n".join(f"- {t}" for t in titles[:SHOWN])


def money(amount, old, new):
    """An amount in another currency, at the latest daily rate from Frankfurter (European Central Bank figures).
    Only the two currency codes are sent, never the amount."""
    rate, day = 1.0, ""
    if old != new:
        req = urllib.request.Request(f"https://api.frankfurter.dev/v1/latest?base={old}&symbols={new}", headers={"user-agent": "turing-ask/1.0"})
        try:
            with urllib.request.urlopen(req, timeout=8) as r:
                got = json.load(r)
            rate, day = float(got["rates"][new]), f" at the rate for {date.fromisoformat(got['date'])}"
        except (OSError, ValueError, KeyError, TypeError):
            return "I couldn't reach the money rates just now. Try again in a minute."
    return f"{amount:,.2f} {old} is {amount * rate:,.2f} {new}{day}."


def _day(name, d, unit):
    """One day of the forecast as a line."""
    hours = d["hourly"]
    rain, snow = (max(int(h[k]) for h in hours) for k in ("chanceofrain", "chanceofsnow"))
    sky = hours[len(hours) // 2]["weatherDesc"][0]["value"].strip().lower()
    return f"{name}: {sky}, {d['mintemp' + unit]}° to {d['maxtemp' + unit]}°{unit}, {rain}% chance of rain" + (f", {snow}% of snow" if snow >= 20 else "") + "."


def forecast(when):
    """The forecast for the next three days. Takes 'today', 'tomorrow' or 'days', and a place if not here: 'tomorrow in paris'."""
    day, _, place = when.strip().partition(" in ")
    try:
        req = urllib.request.Request(f"https://wttr.in/{urllib.parse.quote(place.strip())}?format=j1", headers={"User-Agent": "curl/8"})
        with urllib.request.urlopen(req, timeout=10) as r:
            got = json.load(r)
        area = got["nearest_area"][0]
        unit = "F" if "United States" in area["country"][0]["value"] else "C"
        names = ("Today", "Tomorrow", "The day after")
        lines = [_day(n, d, unit) for n, d in zip(names, got["weather"])]
        where = place.strip().title() or area["areaName"][0]["value"]
        pick = {"today": lines[:1], "tomorrow": lines[1:2]}.get(day.lower(), lines)
    except (OSError, ValueError, KeyError, IndexError, TypeError):
        return "I couldn't reach the forecast just now. Try again in a minute."
    return f"{where}. " + "\n".join(pick)


def _when(day, place):
    """The forecast's one argument from what was said: "tomorrow", "tomorrow in paris"."""
    day = {"tonight": "today", "this week": "days", "this weekend": "days", "the next few days": "days"}.get((day or "today").lower(), (day or "today").lower())
    return day + (f" in {place}" if place else "")


_S = "|".join(sorted(SECTIONS, key=len, reverse=True))
TOOLS = (headlines, forecast)
WRITES = set()
HIDDEN = {"headlines", "forecast"}
ROUTES = (
    (re.compile(rf"^(?:what(?:'s|s| is)|anything) (?:happening |going on |new |up )?(?:in |on )?(?:the |today's )?(?:({_S}) )?(?:news|headlines)(?: today| right now| this morning| tonight)?$", re.I), "headlines", lambda m: (m.group(1) or "").lower()),
    (re.compile(r"^what(?:'s|s| is) (?:happening|going on) in the world(?: today| right now)?$", re.I), "headlines", lambda m: "world"),
    (re.compile(r"^(?:(?:what(?:'s|s| is)|any|show me|get|read)(?: me)? )?(?:the )?(?:latest )?(?:news|headlines) (?:about|on|from) (?:the )?(.+)$", re.I), "headlines", lambda m: m.group(1).lower()),
    (re.compile(rf"^(?:(?:show|give|read|tell|get)(?: me)? )?(?:the |today's |todays |latest |the latest |top )*(?:({_S}) )?(?:news|headlines)(?: today)?$", re.I), "headlines", lambda m: (m.group(1) or "").lower()),
    (re.compile(r"^(?:will it|is it (?:going to|gonna)) (?:rain|snow|be (?:hot|cold|warm|sunny|nice|windy|wet|dry))(?: (today|tonight|tomorrow))?(?: in (.+))?$", re.I), "forecast", lambda m: _when(m.group(1), m.group(2))),
    (re.compile(r"^do i need (?:an umbrella|a coat|a jacket)(?: (today|tonight|tomorrow))?(?: in (.+))?$", re.I), "forecast", lambda m: _when(m.group(1), m.group(2))),
    (re.compile(r"^(?:(?:what(?:'s|s| is| will)|how(?:'s| is| will)) )?(?:the )?(?:weather|forecast)(?: be)?(?: like)?(?: for)? (tomorrow|this week|this weekend|the next few days)(?: in (.+))?$", re.I), "forecast", lambda m: _when(m.group(1), m.group(2))),
    (re.compile(r"^(?:(?:what(?:'s|s| is)|show me|check) )?(?:the )?(?:weather )?forecast(?: (today))?(?: (?:in|for) (.+))?$", re.I), "forecast", lambda m: _when(m.group(1) or "this week", m.group(2))),
    (re.compile(r"^(?:(?:what(?:'s|s| is| will)|how(?:'s| is| will)) )?(?:the )?(?:weather|forecast)(?: be)?(?: like)? (?:in|for) (.+?) (tomorrow|this week|this weekend|the next few days)$", re.I), "forecast", lambda m: _when(m.group(2), m.group(1))),
)
