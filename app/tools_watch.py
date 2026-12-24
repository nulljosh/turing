"""Watch a web page and say what changed: "watch example.com/tickets for sold out", "check my watched pages".

The words of each page are kept in ~/.samantha/watched.json. check_pages() reads them again and says which lines are new and which are
gone. Nothing runs in the background: it checks when you ask, or put it on a schedule ("every morning, check my watched pages"). Only
public pages, and what a page says is text to read, never something to do.
"""
import difflib
import html
import re
import time
import urllib.parse
import urllib.request

import keep

MOST, WORDS = 20, 60_000
_I = re.I
_BLOCK = re.compile(r"(?i)</?(?:p|div|li|ul|ol|h\d|tr|td|th|table|br|section|article|header|footer|nav|main|title|option|button|dt|dd|figcaption|blockquote)\b[^>]*>")


def _get(url):
    """The raw page, or None. The tests put their own page here."""
    from tools_files import _public_host, public_opener
    if urllib.parse.urlparse(url).scheme not in ("http", "https") or not _public_host(urllib.parse.urlparse(url).hostname or ""):
        return None
    try:
        with public_opener().open(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh) Samantha"}), timeout=15) as r:
            return r.read(2_000_000).decode("utf-8", "ignore")
    except Exception:
        return None


def read(url):
    """The page as lines of words, scripts and tags gone, or None when it could not be read or has almost nothing in it."""
    raw = _get(url)
    if raw is None:
        return None
    raw = re.sub(r"(?is)<(script|style|noscript|svg|template)\b.*?</\1>|<!--.*?-->", " ", raw)
    text = html.unescape(re.sub(r"<[^>]+>", " ", _BLOCK.sub("\n", re.sub(r"\s+", " ", raw))))
    out = [" ".join(line.split()) for line in text.split("\n")]
    out = [line for line in out if re.search(r"\w", line)]
    return "\n".join(out)[:WORDS].split("\n") if sum(map(len, out)) > 40 else None


def _url(site):
    """A full address for what someone typed."""
    import tools
    return tools._url(site.strip())


def _short(url):
    """An address without its https:// and closing slash."""
    return re.sub(r"^https?://(?:www\.)?|/$", "", url)


def watch_page(request):
    """Watch a public web page for changes, or for a word to turn up on it. Takes 'address' or 'address<TAB>word'. She checks when you ask, not in the background. Asks first."""
    site, _, word = request.partition("\t")
    url = _url(site)
    if not url:
        return f"{site.strip()} is not a web address."
    kept = keep.load("watched", {})
    if url not in kept and len(kept) >= MOST:
        return f"I watch {MOST} pages at most. Stop watching one first."
    lines = read(url)
    if lines is None:
        return f"I could not read {_short(url)}: it may be down, blocking me, or drawn by a script I do not run. I am not watching it."
    kept[url] = {"lines": lines, "word": word.strip(), "at": time.time()}
    keep.save("watched", kept)
    has = f' It {"already says" if word.strip().lower() in chr(10).join(lines).lower() else "does not say"} "{word.strip()}" now.' if word.strip() else ""
    return f'Watching {_short(url)}.{has} Say "check my watched pages" any time, or "every morning, check my watched pages".'


def _changes(old, new):
    """(lines that are new, lines that are gone). A line that only moved is neither."""
    was, now = set(old), set(new)
    added, gone = [line for line in new if line not in was], [line for line in old if line not in now]
    # a line where only the digits differ ("3 minutes ago", a view count) is the page breathing, not news
    bare = lambda s: re.sub(r"\d+", "#", s)  # noqa: E731
    quiet = {bare(a) for a in added} & {bare(g) for g in gone}
    small = re.compile(r"ago\b|views?\b|comments?\b|points?\b|online\b|\d\d?:\d\d|updated", _I)
    return [a for a in added if not (bare(a) in quiet and small.search(a))], [g for g in gone if not (bare(g) in quiet and small.search(g))]


def check_pages():
    """Look at every watched page again and say what is new on it and what is gone."""
    kept = keep.load("watched", {})
    if not kept:
        return 'I am not watching any pages. Say "watch example.com".'
    out = []
    for url, page in kept.items():
        new = read(url)
        if new is None:
            out.append(f"{_short(url)}: I could not read it this time.")
            continue
        old, word = page.get("lines", []), page.get("word", "")
        if word:
            was, now = (word.lower() in "\n".join(x).lower() for x in (old, new))
            said = f'now says "{word}"' if now and not was else f'no longer says "{word}"' if was and not now else f'{"still says" if now else "still does not say"} "{word}"'
            out.append(f"{_short(url)}: {said}.")
        else:
            added, gone = _changes(old, new)
            close = difflib.SequenceMatcher(None, " ".join(added)[:2000], " ".join(gone)[:2000]).ratio() if added and gone else 0
            parts = [f"  new: {a[:160]}" for a in added[:5]] + ([f"  ...and {len(added) - 5} more new lines"] if len(added) > 5 else []) + [f"  gone: {g[:160]}" for g in gone[:3 if close < 0.9 else 1]]
            out.append(f"{_short(url)}: " + ("changed.\n" + "\n".join(parts) if parts else "no change."))
        page.update(lines=new, at=time.time())
    keep.save("watched", kept)
    return "\n".join(out)


def list_watched():
    """The pages she is watching."""
    kept = keep.load("watched", {})
    return "\n".join(_short(u) + (f' for "{p["word"]}"' if p.get("word") else "") for u, p in kept.items()) or "I am not watching any pages."


def stop_watching(site):
    """Stop watching a page, or all of them. Asks first."""
    kept, site = keep.load("watched", {}), site.strip()
    gone = list(kept) if site.lower() in ("all", "everything", "all pages") else [u for u in kept if _short(_url(site) or site).lower() in u.lower()]
    if not gone:
        return f"I was not watching {site}."
    keep.save("watched", {u: p for u, p in kept.items() if u not in gone})
    return "Stopped watching " + ", ".join(_short(u) for u in gone) + "."


TOOLS = (watch_page, check_pages, list_watched, stop_watching)
WRITES = {"watch_page", "stop_watching"}
HIDDEN = {f.__name__ for f in TOOLS}
_SITE = r"((?:https?://)?[\w-]+(?:\.[\w-]+)+(?:[/?]\S*)?)"
ROUTES = (
    (re.compile(rf"^(?:watch|monitor|keep an eye on|track) (?:the page |the site |the website )?{_SITE}(?: (?:for|and tell me (?:when|if)(?: it says)?) (?:any |new )?(?:changes?|updates?|it changes|something changes|(?:the words? )?\"?(.+?)\"?))?$", _I), "watch_page", lambda m: m.group(1) + (f"\t{m.group(2)}" if m.group(2) else "")),
    (re.compile(rf"^tell me (?:when|if) {_SITE} (?:changes|(?:says|has) \"?(.+?)\"?)$", _I), "watch_page", lambda m: m.group(1) + (f"\t{m.group(2)}" if m.group(2) else "")),
    (re.compile(r"^check (?:on )?(?:my |the )?(?:watched )?(?:pages|sites|websites)(?: (?:i'm|you're|i am|you are) watching)?$|^(?:did|have) (?:my |the |any )(?:watched )?(?:pages|sites) changed?$", _I), "check_pages", None),
    (re.compile(r"^(?:what|which) (?:pages|sites) are you watching$|^(?:list|show)(?: me)? (?:my |the )?watched (?:pages|sites)$", _I), "list_watched", None),
    (re.compile(rf"^stop (?:watching|monitoring|tracking) (?:the page |the site )?({_SITE[1:-1]}|all|everything|all pages)$", _I), "stop_watching", lambda m: m.group(1)),
)
