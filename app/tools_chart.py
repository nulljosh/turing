"""Charts with no model: from a table, or from numbers you say.

    chart amount by month in ~/bank.csv      line chart of amount by day in ~/bank.csv      bar chart of tea 3, coffee 5, water 9

make_chart asks first and saves one web page on the Desktop: the chart drawn as SVG, its numbers in a table under it, no script and
nothing fetched. Words with an order (dates) get a line, everything else gets bars, longest first. Point at a mark, or tab to it,
and it says its name, number and share. A pie is drawn as bars, because lengths are easier to compare than angles.
"""
import os
import re
from html import escape

import tools_make
import tools_table
from tools_table import Ask, _FILE, show

_I = re.I
MOST_BARS, MOST_POINTS = 20, 400
_KIND = r"(?:(bar|line|pie|column) )?"
_FROM_TABLE = re.compile(rf"^(?:make |draw |create |show )?(?:me )?(?:an? )?{_KIND}(?:chart|graph|plot)(?: of)? (?:the )?(?:(sum|total|average|avg|mean|median|count|number) (?:of )?(?:the )?)?(.+?) (?:by|per|over|against) (?:the )?(.+?)(?: where (.+?))? (?:in|from|of) {_FILE}(?: where (.+))?$", _I)
_FROM_WORDS = re.compile(rf"^(?:make |draw |create |show )?(?:me )?(?:an? )?{_KIND}(?:chart|graph|plot)(?: of|:)? ((?:[^,:=]+?[ :=]+[$\u20ac\u00a3]?-?[\d.]+%?(?:, ?(?:and )?| and |$))+)$", _I)
_PAIR = re.compile(r"([^,:=]+?)[ :=]+([$\u20ac\u00a3]?-?[\d.]+%?)(?:, ?(?:and )?| and |$)", _I)

_CSS = """:root{color-scheme:light dark;--bg:#fff;--ink:#191919;--dim:#666;--line:#e4e4e4;--mark:#257de0}
@media(prefers-color-scheme:dark){:root{--bg:#191919;--ink:#efefef;--dim:#9c9c9c;--line:#383838;--mark:#338ced}}
body{background:var(--bg);color:var(--ink);font:15px/1.5 -apple-system,system-ui,sans-serif;max-width:760px;margin:2.5rem auto;padding:0 1.2rem}
h1{font-size:1.35rem;margin:0 0 .2rem}p{color:var(--dim);margin:0 0 1.2rem}svg{width:100%;height:auto;overflow:visible}
text{fill:var(--ink);font-size:13px}.dim{fill:var(--dim)}.grid{stroke:var(--line)}.mark{fill:var(--mark)}.path{fill:none;stroke:var(--mark);stroke-width:2;stroke-linejoin:round;stroke-linecap:round}
.dot{fill:var(--mark);stroke:var(--bg);stroke-width:2;opacity:0}.last .dot{opacity:1}.hit{fill:transparent}.tip{visibility:hidden}.tip rect{fill:var(--ink)}.tip text{fill:var(--bg)}
g.m{outline:none}g.m:hover .tip,g.m:focus .tip{visibility:visible}g.m:hover .mark,g.m:focus .mark{opacity:.8}g.m:hover .dot,g.m:focus .dot{opacity:1}
table{border-collapse:collapse;margin-top:1rem}td,th{padding:.25rem 1.2rem .25rem 0;border-bottom:1px solid var(--line);text-align:left}td+td,th+th{text-align:right;font-variant-numeric:tabular-nums}"""


def ticks(low, high):
    """Round numbers that cover low to high, zero always among them: 0, 500, 1,000."""
    low, high = min(0, low), max(0, high)
    if low == high:
        high = 1
    raw, step = (high - low) / 4, 1
    while step * 10 <= raw:
        step *= 10
    while step > raw:
        step /= 10
    step *= next(m for m in (1, 2, 2.5, 5, 10) if step * m >= raw * 0.999)
    first = int(low // step)
    out = [round(first * step, 10)]
    while out[-1] < high:
        out.append(round((first + len(out)) * step, 10))
    return out


def _tip(x, y, words, wide):
    """The label that shows on hover or focus, kept inside the picture."""
    w = 7.2 * len(words) + 16
    left = min(max(0, x - w / 2), wide - w)
    return f'<g class="tip"><rect x="{left:.1f}" y="{y - 26:.1f}" width="{w:.1f}" height="22" rx="4"/><text x="{left + 8:.1f}" y="{y - 11:.1f}">{escape(words)}</text></g>'


def _cut(words, most):
    """Words short enough for a label."""
    return words if len(words) <= most else words[:most - 1] + "\u2026"


def bars(pairs):
    """Bars lying down, a name to the left and the number at the tip."""
    wide, row, names = 720, 32, 8 + 7.4 * min(24, max(len(k) for k, _ in pairs))
    low, high = min(0, min(v for _, v in pairs)), max(0, max(v for _, v in pairs))
    side = 90 if low < 0 else 0  # room for a number to the left of a bar that goes below zero
    scale = (wide - names - 90 - side) / ((high - low) or 1)
    zero, whole = names + side - low * scale, sum(v for _, v in pairs)
    out = []
    for i, (k, v) in enumerate(pairs):
        y, w = i * row, abs(v) * scale
        x, r = zero if v >= 0 else zero - w, min(4, w)
        shape = (f"M{x:.1f} {y + 6}h{w - r:.1f}q{r} 0 {r} {r}v{20 - 2 * r}q0 {r} -{r} {r}h-{w - r:.1f}z" if v >= 0 else
                 f"M{zero:.1f} {y + 6}h-{w - r:.1f}q-{r} 0 -{r} {r}v{20 - 2 * r}q0 {r} {r} {r}h{w - r:.1f}z")
        share = f", {100 * v / whole:.0f}% of the total" if low == 0 and whole > 0 and len(pairs) > 1 else ""
        tag = f'<text x="{x + w + 8:.1f}" y="{y + 20.5}">{show(v)}</text>' if v >= 0 else f'<text x="{x - 8:.1f}" y="{y + 20.5}" text-anchor="end">{show(v)}</text>'
        out.append(f'<g class="m" tabindex="0" role="img" aria-label="{escape(f"{k}: {show(v)}{share}")}"><rect class="hit" x="0" y="{y}" width="{wide}" height="{row}"/>'
                   f'<text x="{names - 10:.1f}" y="{y + 20.5}" text-anchor="end">{escape(_cut(k, 24))}</text><path class="mark" d="{shape}"/>{tag}{_tip(zero + 60, y + 2 if i else 26, f"{k}: {show(v)}{share}", wide)}</g>')
    high_ = len(pairs) * row
    # the labels come last in the file so a tip is never under the next bar
    return f'<svg viewBox="0 0 {wide} {high_ + 4}"><line class="grid" x1="{zero:.1f}" x2="{zero:.1f}" y1="0" y2="{high_}"/>{"".join(reversed(out))}</svg>'


def line(pairs):
    """One line over time: round numbers up the side, a few dates along the foot, the last point marked and named."""
    wide, tall = 720, 300
    steps = ticks(min(v for _, v in pairs), max(v for _, v in pairs))
    left = 14 + 7.4 * max(len(show(s)) for s in steps)
    right = wide - 16 - 7.4 * len(show(pairs[-1][1]))
    gap = (right - left) / max(1, len(pairs) - 1)

    def high(v):
        """Where a value sits, from the top."""
        return 20 + (tall - 20) * (1 - (v - steps[0]) / (steps[-1] - steps[0]))
    grid = "".join(f'<line class="grid" x1="{left:.1f}" x2="{right:.1f}" y1="{high(s):.1f}" y2="{high(s):.1f}"/><text class="dim" x="{left - 8:.1f}" y="{high(s) + 4:.1f}" text-anchor="end">{show(s)}</text>' for s in steps)
    every = max(1, -(-len(pairs) // 6))
    foot = "".join(f'<text class="dim" x="{left + i * gap:.1f}" y="{tall + 22}" text-anchor="middle">{escape(_cut(pairs[i][0], 12))}</text>' for i in range(0, len(pairs), every))
    path = "M" + "L".join(f"{left + i * gap:.1f} {high(v):.1f}" for i, (_, v) in enumerate(pairs))
    marks = "".join(f'<g class="m{" last" if i == len(pairs) - 1 else ""}" tabindex="0" role="img" aria-label="{escape(f"{k}: {show(v)}")}"><rect class="hit" x="{left + (i - .5) * gap:.1f}" y="0" width="{max(gap, 4):.1f}" height="{tall}"/>'
                    f'<circle class="dot" cx="{left + i * gap:.1f}" cy="{high(v):.1f}" r="5"/>{_tip(left + i * gap, max(28, high(v) - 8), f"{k}: {show(v)}", wide)}</g>' for i, (k, v) in enumerate(pairs))
    end = f'<text x="{right + 10:.1f}" y="{high(pairs[-1][1]) + 4:.1f}">{show(pairs[-1][1])}</text>'
    return f'<svg viewBox="0 0 {wide} {tall + 30}">{grid}{foot}<path class="path" d="{path}"/>{end}{marks}</svg>'


def picture(pairs, title, note, timed):
    """The whole page: title, one line about it, the chart, and every number in a table."""
    rows = "".join(f"<tr><td>{escape(k)}</td><td>{show(v)}</td></tr>" for k, v in pairs)
    drawn = line(pairs) if timed and len(pairs) > 1 else bars(pairs)
    return (f'<!DOCTYPE html>\n<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>{escape(title)}</title><style>{_CSS}</style></head>'
            f"<body><h1>{escape(title)}</h1><p>{escape(note)}</p>{drawn}<details><summary>The numbers</summary><table>{rows}</table></details></body></html>\n")


def _read(request):
    """(pairs, title, note, drawn as a line) for a request."""
    q = request.strip().rstrip("?.!")
    if (m := _FROM_TABLE.match(q)):
        kind, op, what, by, test = (m.group(1) or "").lower(), (m.group(2) or "sum").lower(), m.group(3), m.group(4), m.group(5) or m.group(7)
        full, head, rows = tools_table.load(m.group(6))
        if test:
            rows = tools_table.keep(head, rows, test)
            if not rows:
                raise Ask(f"No rows in {os.path.basename(full)} where {test}.")
        counting = op in ("count", "number") or what.lower() in ("rows", "count")
        name = "Total" if counting else tools_table._OPS[op]
        pairs, skipped, label, timed = tools_table.group(head, rows, None if counting else what, by, name)
        said = "Rows" if counting else (f"{name} " if name != "Total" else "") + head[tools_table.col(head, what)]
        note, timed = os.path.basename(full) + (f", where {test}." if test else ".") + tools_table._left_out(skipped), timed and kind not in ("bar", "column", "pie")
        if kind == "line" and not timed:
            note += " Drawn as bars, because these have no order in time."
        if not timed and len(pairs) > MOST_BARS and name == "Total":
            rest = pairs[MOST_BARS - 1:]
            pairs = pairs[:MOST_BARS - 1] + [(f"{len(rest)} others", sum(v for _, v in rest))]
        elif len(pairs) > (MOST_POINTS if timed else MOST_BARS):
            note += f" The first {MOST_POINTS if timed else MOST_BARS} of {len(pairs)}."
            pairs = pairs[:MOST_POINTS if timed else MOST_BARS]
        return pairs, f"{said} by {label}", note, timed
    if (m := _FROM_WORDS.match(q)):
        pairs = [(k.strip(), tools_table.office.number(v)) for k, v in _PAIR.findall(m.group(2))]
        if pairs and all(v is not None for _, v in pairs):
            return pairs[:MOST_BARS], ", ".join(k for k, _ in pairs[:3]).capitalize() + (" and more" if len(pairs) > 3 else ""), "The numbers you gave me.", (m.group(1) or "").lower() == "line"
    raise Ask('Chart what? Say it like "chart amount by month in ~/bank.csv" or "bar chart of tea 3, coffee 5".')


def make_chart(request):
    """Draw a chart from a .csv or .xlsx file, or from numbers in the sentence, with no model: bars, or a line over time. Saves one web page on the Desktop with the numbers in a table under it. Asks first."""
    import tools_image
    try:
        pairs, title, note, timed = _read(request)
    except Ask as e:
        return str(e)
    base = tools_image.output("-".join(re.findall(r"\w+", title.lower())[:6]) + "-chart")
    out = next(p for p in (f"{base}{'' if n == 1 else f'-{n}'}.html" for n in range(1, 10_000)) if not os.path.exists(p))
    said = tools_make._write(out, picture(pairs, title, note, timed).encode("utf-8"))
    return said + (" " + note if "left out" in note or "Drawn as" in note or "The first" in note else "")


TOOLS = (make_chart,)
WRITES = {"make_chart"}
HIDDEN = {"make_chart"}
ROUTES = ((_FROM_TABLE, "make_chart", lambda m: m.group(0)), (_FROM_WORDS, "make_chart", lambda m: m.group(0)))
