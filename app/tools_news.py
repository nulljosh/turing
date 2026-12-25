"""What is in the news: the headlines from BBC News' own public feeds, read when you ask and never on a timer.

    what's happening in the news
    technology headlines

Only the feed is fetched, and nothing about you is sent. The words are someone else's, so untrusted.py fences them.
"""
import html
import re
import urllib.request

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


def headlines(section):
    """Today's top news headlines, from BBC News. Takes a section (world, business, technology, science, health, politics...) or nothing."""
    name = section.strip().lower()
    if name and name not in SECTIONS:
        return f"I read the headlines for {', '.join(sorted(set(SECTIONS) - {'tech', 'canadian', 'american', 'european'}))}, or all of them."
    try:
        req = urllib.request.Request(FEED.format(SECTIONS[name] + "/" if name else ""), headers={"user-agent": "turing-ask/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            titles = _titles(r.read(2_000_000).decode("utf-8", "replace"))
    except (OSError, ValueError):
        return "I couldn't reach the news just now. Try again in a minute."
    if not titles:
        return "The news came back empty just now. Try again in a minute."
    return "From BBC News:\n" + "\n".join(f"- {t}" for t in titles[:SHOWN])


_S = "|".join(sorted(SECTIONS, key=len, reverse=True))
TOOLS = (headlines,)
WRITES = set()
HIDDEN = {"headlines"}
ROUTES = (
    (re.compile(rf"^(?:what(?:'s|s| is)|anything) (?:happening |going on |new |up )?(?:in |on )?(?:the |today's )?(?:({_S}) )?(?:news|headlines)(?: today| right now| this morning| tonight)?$", re.I), "headlines", lambda m: (m.group(1) or "").lower()),
    (re.compile(r"^what(?:'s|s| is) (?:happening|going on) in the world(?: today| right now)?$", re.I), "headlines", lambda m: "world"),
    (re.compile(rf"^(?:(?:show|give|read|tell|get)(?: me)? )?(?:the |today's |todays |latest |the latest |top )*(?:({_S}) )?(?:news|headlines)(?: today)?$", re.I), "headlines", lambda m: (m.group(1) or "").lower()),
)
