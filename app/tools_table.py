"""Exact answers from a table (.csv, .tsv, .xlsx) with no model at all: the arithmetic is Python's and the numbers are the file's.

    sum the price column in ~/sales.csv           total amount by category in ~/bank.csv
    average price by month in ~/bank.csv          how many rows in ~/sales.csv where status is paid
    top 5 by price in ~/sales.csv                 what columns are in ~/sales.csv
    chart amount by month in ~/bank.csv           bar chart of tea 3, coffee 5

table_answer only reads. make_chart asks first and saves one web page on the Desktop: the chart as SVG with a table under it, no
script and nothing fetched. Both say how many cells they had to leave out, so a wrong total never looks like a right one.
"""
import datetime
import os
import re
import statistics

import office
import tools_make
from tools_files import _home, _short

_FILE = r"([^\s\"']+\.(?:csv|tsv|xlsx)|\"[^\"]+\.(?:csv|tsv|xlsx)\")"
_I = re.I
_OPS = {"sum": "Total", "total": "Total", "add up": "Total", "average": "Average", "avg": "Average", "mean": "Average", "median": "Median", "min": "Lowest", "minimum": "Lowest",
        "lowest": "Lowest", "smallest": "Lowest", "max": "Highest", "maximum": "Highest", "highest": "Highest", "largest": "Highest", "biggest": "Highest"}
_DO = {"Total": sum, "Average": statistics.fmean, "Median": statistics.median, "Lowest": min, "Highest": max}
_OP = "|".join(sorted(_OPS, key=len, reverse=True))
_BY = r"(?: (?:by|per|for each|grouped by) (?:the )?(.+?)(?: column)?)?"
_IF = r"(?: (?:where|when|with) (.+?))?"
_LEAD = r"(?:(?:what(?:'s| is| are|'re)|show(?: me)?|tell me|find|get|give me|how much is) )?(?:the )?"
_AGG = re.compile(rf"^{_LEAD}({_OP}) (?:of )?(?:the )?(.+?)(?: column)?{_BY}{_IF} (?:in|of|from) (?:the )?(?:file )?{_FILE}{_BY}{_IF}$", _I)
_COUNT = re.compile(rf"^(?:how many|count(?: the)?) rows(?: (?:are|is))?(?: there)?{_BY}{_IF} (?:in|of|from) {_FILE}(?: have)?{_BY}{_IF}$", _I)
_TOP = re.compile(rf"^{_LEAD}(top|bottom|highest|lowest|biggest|smallest|largest)(?: (\d{{1,3}}))?(?: .+?)? by (.+?){_IF} (?:in|of|from) {_FILE}{_IF}$", _I)
_COLS = re.compile(rf"^(?:what|which|list|show(?: me)?)(?: are)?(?: the)? columns(?: (?:are|does))?(?: (?:there|in|of))* {_FILE}(?: have)?$", _I)
_ROWS = re.compile(rf"^(?:show(?: me)? |list |find )?(?:the |all )?rows (?:where|with) (.+?) (?:in|of|from) {_FILE}$|^(?:show(?: me)? |list |find )?(?:the |all )?rows (?:in|of|from) {_FILE} (?:where|with) (.+)$", _I)
_TEST = re.compile(r"^(?:the )?(.+?)(?: column)? (is not|isn't|!=|is over|is above|is more than|is greater than|is at least|is under|is below|is less than|is at most|contains|includes|"
                   r"over|above|more than|greater than|at least|under|below|less than|at most|equals|>=|<=|>|<|=|is) (.+)$", _I)
_DATES = ("%Y-%m-%d", "%Y/%m/%d", "%m/%d/%Y", "%d/%m/%Y", "%m/%d/%y", "%d/%m/%y", "%b %d, %Y", "%d %b %Y", "%B %d, %Y", "%d %B %Y", "%d.%m.%Y")
_SPANS = {"day": "%Y-%m-%d", "month": "%Y-%m", "year": "%Y", "weekday": "%A"}


class Ask(Exception):
    """The question cannot be answered as asked; its text is the reply."""


def find(name):
    """A table named in chat: a path in the home folder, or a bare name on the Desktop, in Downloads, in Documents or at home."""
    name = name.strip().strip("\"'")
    tries = [name] if "/" in name else [f"~/{d}/{name}" for d in ("Desktop", "Downloads", "Documents")] + [f"~/{name}"]
    for t in tries:
        full = _home(t)
        if full and os.path.isfile(full):
            return full
    raise Ask(f"No table called {name} that I am allowed to read. Give me its path, like ~/Desktop/sales.csv.")


def load(name):
    """(path, header, rows) of a table, every row as wide as the header."""
    full = find(name)
    try:
        rows = tools_make.read_rows(full)
    except (OSError, ValueError, KeyError, IndexError, SyntaxError, office.zipfile.BadZipFile):
        raise Ask(f"I could not read {_short(full)}: it is not a real table, or it is damaged.")
    if len(rows) < 2:
        raise Ask(f"{_short(full)} has no rows under its first line.")
    head = [h.strip() or f"column {i}" for i, h in enumerate(rows[0], 1)]
    return full, head, [[c.strip() for c in r[:len(head)]] + [""] * (len(head) - len(r)) for r in rows[1:]]


def col(head, asked):
    """The index of the column someone means: its exact name, else the only one that starts with or holds those words."""
    want = re.sub(r"[^\w]+", " ", asked.lower()).strip()
    names = [re.sub(r"[^\w]+", " ", h.lower()).strip() for h in head]
    for test in (lambda n: n == want, lambda n: n.rstrip("s") == want.rstrip("s"), lambda n: n.startswith(want), lambda n: want in n):
        hits = [i for i, n in enumerate(names) if want and test(n)]
        if len(hits) == 1:
            return hits[0]
        if hits:
            raise Ask(f"Which column: {', '.join(head[i] for i in hits)}?")
    raise Ask(f"There is no {asked.strip()} column. It has: {', '.join(head[:30])}.")


def dates(values):
    """The cells of a column as dates (None where one is not), or None when it is not a column of dates. The one format that
    reads the most cells wins for the whole column, so 03/04 never means two things in one file; a tie is read month first."""
    seen = [re.split(r"[T ](?=\d\d:)", v)[0] for v in values]
    best, most = None, 0
    for shape in _DATES:
        got = []
        for v in seen:
            try:
                got.append(datetime.datetime.strptime(v, shape).date() if v else None)
            except ValueError:
                got.append(None)
        n = sum(d is not None for d in got)
        if n > most:
            best, most = got, n
    return best if most and most >= 0.8 * sum(bool(v) for v in values) else None


def keys(head, rows, asked):
    """(what the groups are called, the group of each row, whether they are in time order)."""
    span = re.sub(r"^(?:each|every) ", "", asked.strip().lower())
    if span in _SPANS and span not in [h.lower() for h in head]:
        for i in range(len(head)):
            found = dates([r[i] for r in rows])
            if found:
                return span, [d.strftime(_SPANS[span]) if d else "(no date)" for d in found], span != "weekday"
        raise Ask(f"I found no column of dates to group by {span}. It has: {', '.join(head[:30])}.")
    i = col(head, asked)
    return head[i], [r[i] or "(blank)" for r in rows], dates([r[i] for r in rows]) is not None


def keep(head, rows, test):
    """The rows a condition holds for: "status is paid", "price over 20", "name contains tea"."""
    m = _TEST.match(test.strip())
    if not m:
        raise Ask(f'I did not follow "{test}". Say it like "where status is paid" or "where price is over 20".')
    i, how, value = col(head, m.group(1)), re.sub(r"^is (?=\w+ |\w+$)", "", m.group(2).lower()) if m.group(2).lower() != "is not" else "is not", m.group(3).strip().strip("\"'")
    n = office.number(value)
    size = {"over": 1, "above": 1, "more than": 1, "greater than": 1, ">": 1, "at least": 2, ">=": 2, "under": -1, "below": -1, "less than": -1, "<": -1, "at most": -2, "<=": -2}.get(how)
    if size:
        if n is None:
            raise Ask(f"{value} is not a number I can compare with.")
        cells = [(r, office.number(r[i])) for r in rows]
        return [r for r, c in cells if c is not None and (c > n if size == 1 else c >= n if size == 2 else c < n if size == -1 else c <= n)]

    def same(cell):
        """Equal as numbers when both are, else the same words in any case."""
        return cell.lower() == value.lower() or (n is not None and office.number(cell) == n)
    if how in ("contains", "includes"):
        return [r for r in rows if value.lower() in r[i].lower()]
    return [r for r in rows if same(r[i]) != (how in ("is not", "isn't", "!="))]


def show(n):
    """A number for reading: commas, and cents only when there are any."""
    n = round(n, 2)
    return f"{int(n):,}" if n == int(n) else f"{n:,.2f}"


def _named(full):
    """The file's own name, for a sentence."""
    return os.path.basename(full)


def group(head, rows, what, by, op):
    """([(group, value)], how many cells were not numbers, the group's name, in time order or not)."""
    label, names, timed = keys(head, rows, by)
    i = None if what is None else col(head, what)
    gathered, skipped = {}, 0
    for name, r in zip(names, rows):
        n = 1 if i is None else office.number(r[i])
        if n is None:
            skipped += 1
            continue
        gathered.setdefault(name, []).append(n)
    if not gathered:
        raise Ask(f"The {head[i] if i is not None else 'chosen'} column has no numbers in it.")
    pairs = [(k, _DO[op](v)) for k, v in gathered.items()]
    if timed and label not in _SPANS:
        order = dict(zip(names, dates(names) or names))
        pairs.sort(key=lambda p: (order[p[0]] is None, order[p[0]] or datetime.date.min))
    else:
        pairs.sort(key=(lambda p: p[0]) if timed else (lambda p: (-p[1], p[0])))
    return pairs, skipped, label, timed


def _left_out(n):
    """How many cells were not numbers, said only when there were some."""
    return f" {n} cell{'s' * (n != 1)} had no number and {'were' if n != 1 else 'was'} left out." if n else ""


def _listed(pairs, limit=20):
    """Groups a line each, and how many more there are."""
    lines = [f"{k}: {show(v)}" for k, v in pairs[:limit]]
    return "\n".join(lines) + (f"\n...and {len(pairs) - limit} more." if len(pairs) > limit else "")


def _line(head, row):
    """One row as "name: value" pairs, the blank cells dropped."""
    return ", ".join(f"{h}: {c}" for h, c in list(zip(head, row))[:8] if c)[:300]


def _answer(q):
    """The answer to one question about a table, or None when it is not one she can work out exactly."""
    if (m := _COLS.match(q)):
        full, head, rows = load(m.group(1))
        return f"{_named(full)} has {len(rows):,} rows and {len(head)} columns: {', '.join(head[:40])}."
    if (m := _COUNT.match(q)):
        by, test, name = m.group(1) or m.group(4), m.group(2) or m.group(5), m.group(3)
        full, head, rows = load(name)
        kept = keep(head, rows, test) if test else rows
        if by and kept:
            pairs, _, label, _ = group(head, kept, None, by, "Total")
            return f"Rows by {label} in {_named(full)}:\n{_listed(pairs)}"
        return f"{len(kept):,} of {len(rows):,} rows in {_named(full)}, where {test}." if test else f"{len(rows):,} rows in {_named(full)}, not counting the first line."
    if (m := _ROWS.match(q)):
        full, head, rows = load(m.group(2) or m.group(3))
        kept = keep(head, rows, m.group(1) or m.group(4))
        return f"{len(kept):,} of {len(rows):,} rows." + "".join("\n" + _line(head, r) for r in kept[:10]) + (f"\n...and {len(kept) - 10} more." if len(kept) > 10 else "")
    if (m := _TOP.match(q)):
        full, head, rows = load(m.group(5))
        test = m.group(4) or m.group(6)
        rows, i = keep(head, rows, test) if test else rows, col(head, m.group(3))
        ranked = [(office.number(r[i]), r) for r in rows]
        ranked = sorted((p for p in ranked if p[0] is not None), key=lambda p: p[0], reverse=m.group(1).lower() not in ("bottom", "lowest", "smallest"))
        if not ranked:
            raise Ask(f"The {head[i]} column has no numbers in it.")
        n = max(1, min(int(m.group(2) or 5), 20))
        return "\n".join(f"{at}. {_line(head, r)}" for at, (_, r) in enumerate(ranked[:n], 1))
    if (m := _AGG.match(q)):
        op, what = _OPS[m.group(1).lower()], m.group(2)
        by, test = m.group(3) or m.group(6), m.group(4) or m.group(7)
        full, head, rows = load(m.group(5))
        rows = keep(head, rows, test) if test else rows
        if not rows:
            return f"No rows in {_named(full)} where {test}."
        if by:
            pairs, skipped, label, _ = group(head, rows, what, by, op)
            return f"{op} {head[col(head, what)]} by {label} in {_named(full)}:\n{_listed(pairs)}" + (f"\n{_left_out(skipped).strip()}" if skipped else "")
        i = col(head, what)
        found = [office.number(r[i]) for r in rows]
        nums = [n for n in found if n is not None]
        if not nums:
            raise Ask(f"The {head[i]} column has no numbers in it.")
        where = f", where {test}" if test else ""
        return f"{op} {head[i]} in {_named(full)}{where}: {show(_DO[op](nums))}, from {len(nums):,} row{'s' * (len(nums) != 1)}.{_left_out(len(found) - len(nums))}"
    return None


def table_answer(question):
    """An exact answer from a .csv, .tsv or .xlsx file: a total, average, median, lowest or highest of a column, by group or by month, the top rows, how many rows, which columns. No model: the numbers are the file's own."""
    try:
        return _answer(question.strip().rstrip("?.!")) or 'Ask it like "total amount by category in ~/bank.csv".'
    except Ask as e:
        return str(e)


TOOLS = (table_answer,)
WRITES = set()
HIDDEN = {"table_answer"}
# "average of the price column in sales.csv" was run_code's before this file, and it still is.
_NOT_CODE = r"(?!(?:what(?:'s| is)(?: the)? )?average(?: of)? (?:the )?\w+ column (?:in|of) \S*\.csv$)"
ROUTES = tuple((p, "table_answer", lambda m: m.group(0)) for p in (_COLS, _COUNT, _ROWS, _TOP, re.compile("^" + _NOT_CODE + _AGG.pattern[1:], _I)))
