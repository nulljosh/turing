"""The Turing Book: the project's own docs as one designed page, web/book/index.html, linked from the landing's footer.

The chapters are read from docs/ at build time (deploy.yml runs this before every deploy), so the book and the docs
cannot drift and nothing generated is committed. Standard library only. Markdown it knows: headings, paragraphs,
- and 1. lists, fenced code, | tables, > quotes, `code`, **bold**, *italics* and [links](url).

    python3 scripts/gen_book.py            # writes web/book/index.html
    python3 scripts/gen_book.py --check    # self-check: the converter, the chapters, the page builds; writes nothing
"""
import html
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "web", "book", "index.html")
REPO = "https://github.com/nulljosh/turing/blob/main/"
# (file, chapter title, stop at the first heading that starts with one of these, or None for the whole file)
CHAPTERS = [
    ("docs/FAQ.md", "Meet Samantha", None),
    ("docs/ARCHITECTURE.md", "How she works", None),
    ("docs/TRAINING.md", "How she learns", None),
    ("docs/SAFETY.md", "What she will never do", None),
    ("docs/roadmap.md", "Where she is going", ("## Ingested", "## Inbox")),
]
APPENDIX = ("docs/PROGRESS.md", "The log", None)


def slug(text, used):
    """A unique, readable id for a heading."""
    base = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "s"
    s, n = base, 2
    while s in used:
        s, n = f"{base}-{n}", n + 1
    used.add(s)
    return s


def inline(text):
    """Escape, then `code`, **bold**, *italics* and [links](url). Relative links point into the repo on GitHub."""
    parts = re.split(r"(`[^`]+`)", text)
    out = []
    for p in parts:
        if p.startswith("`") and p.endswith("`") and len(p) > 1:
            out.append(f"<code>{html.escape(p[1:-1])}</code>")
            continue
        p = html.escape(p, quote=False)
        p = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", p)
        p = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<em>\1</em>", p)

        def link(m):
            """One [text](url): http(s) and anchors as given, anything else into the repo; never a javascript: url."""
            label, url = m.group(1), html.unescape(m.group(2)).strip()
            if re.match(r"^[a-z][a-z0-9+.-]*:", url, re.I) and not url.lower().startswith(("http://", "https://", "mailto:")):
                return label
            if not url.startswith(("http://", "https://", "mailto:", "#")):
                url = REPO + url.lstrip("./")
            return f'<a href="{html.escape(url)}">{label}</a>'
        out.append(re.sub(r"\[([^\]]+)\]\(([^)\s]+)\)", link, p))
    return "".join(out)


def convert(md, shift, used, toc, lead_id):
    """Markdown to HTML. A heading of level n becomes level n + shift (capped at h6); the file's own # title is dropped,
    since the chapter has its own. Level-2 headings go into toc under the chapter."""
    out, lines, i = [], md.splitlines(), 0
    para = []

    def flush():
        """Close the open paragraph."""
        if para:
            out.append(f"<p>{inline(' '.join(para))}</p>")
            para.clear()
    while i < len(lines):
        line = lines[i]
        fence = re.match(r"^```(\w*)", line)
        if fence:
            flush()
            body = []
            i += 1
            while i < len(lines) and not lines[i].startswith("```"):
                body.append(lines[i])
                i += 1
            out.append(f"<pre><code>{html.escape(chr(10).join(body))}</code></pre>")
            i += 1
            continue
        head = re.match(r"^(#{1,6})\s+(.*)$", line)
        if head:
            flush()
            level = len(head.group(1))
            if level == 1:
                i += 1
                continue
            text = head.group(2).strip()
            hid = slug(f"{lead_id} {text}", used)
            n = min(6, level + shift)
            out.append(f'<h{n} id="{hid}">{inline(text)}</h{n}>')
            if level == 2:
                toc.append((hid, re.sub(r"[`*]", "", text)))
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\|[\s:|-]+\|?\s*$", lines[i + 1]):
            flush()
            cells = lambda row: [c.strip() for c in row.strip().strip("|").split("|")]  # noqa: E731
            rows = [cells(line)]
            i += 2
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            head_row = "".join(f"<th>{inline(c)}</th>" for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[1:])
            out.append(f'<div class="table"><table><thead><tr>{head_row}</tr></thead><tbody>{body}</tbody></table></div>')
            continue
        item = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", line)
        if item:
            flush()
            tag = "ol" if item.group(2)[0].isdigit() else "ul"
            items = []
            while i < len(lines):
                m = re.match(r"^(\s*)([-*]|\d+\.)\s+(.*)$", lines[i])
                if m:
                    items.append(m.group(3))
                elif lines[i].strip() and lines[i].startswith("  ") and items:
                    items[-1] += " " + lines[i].strip()
                else:
                    break
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{inline(t)}</li>" for t in items) + f"</{tag}>")
            continue
        if line.startswith(">"):
            flush()
            quote = []
            while i < len(lines) and lines[i].startswith(">"):
                quote.append(lines[i].lstrip(">").strip())
                i += 1
            out.append(f"<blockquote><p>{inline(' '.join(quote))}</p></blockquote>")
            continue
        if not line.strip():
            flush()
        else:
            para.append(line.strip())
        i += 1
    flush()
    return "\n".join(out)


def chapter_text(path, stop):
    """A doc's markdown, cut at the first heading that starts with one of `stop`."""
    text = open(os.path.join(ROOT, path), encoding="utf-8").read()
    if stop:
        cut = min((m.start() for s in stop for m in [re.search("^" + re.escape(s), text, re.M)] if m), default=len(text))
        text = text[:cut]
    return text


CSS = """
:root { color-scheme: light dark; --bg: #fff; --bg2: #f4f5f6; --fg: #151515; --muted: #5f6368; --line: #e3e5e8; --accent: #3a3d44;
  --font: "Samantha Sans", -apple-system, BlinkMacSystemFont, "SF Pro Text", Helvetica, Arial, sans-serif; --mono: ui-monospace, "SF Mono", Menlo, monospace; }
@media (prefers-color-scheme: dark) { :root { --bg: #000; --bg2: #0e0e0e; --fg: #f2f2f2; --muted: #9a9a9a; --line: #262626; --accent: #d3d6db; } }
@font-face { font-family: "Samantha Sans"; src: url(../fonts/SamanthaSans-Regular.woff2) format("woff2"); font-weight: 400; font-display: swap; }
@font-face { font-family: "Samantha Sans"; src: url(../fonts/SamanthaSans-Semibold.woff2) format("woff2"); font-weight: 600 700; font-display: swap; }
* { box-sizing: border-box; }
html { background: var(--bg); scroll-padding-top: 24px; }
body { margin: 0; background: var(--bg); color: var(--fg); font: 17px/1.65 var(--font); -webkit-font-smoothing: antialiased; }
main { max-width: 720px; margin: 0 auto; padding: 48px 16px 96px; }
a { color: inherit; text-decoration-color: var(--accent); text-underline-offset: 3px; }
a:focus-visible { outline: 3px solid var(--accent); outline-offset: 2px; }
.label { font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); margin: 0 0 8px; }
h1 { font-size: clamp(44px, 9vw, 80px); line-height: 1; letter-spacing: -.035em; margin: 0 0 16px; }
.sub { color: var(--muted); margin: 0 0 40px; }
.toc { border-top: 1px solid var(--line); padding-top: 24px; }
.toc ol { padding-left: 1.2em; } .toc ol ol { list-style: none; padding-left: 0; font-size: 15px; color: var(--muted); columns: 2 220px; }
.chapter { border-top: 1px solid var(--line); margin-top: 72px; padding-top: 40px; }
.chapter > h2 { font-size: clamp(32px, 6vw, 52px); line-height: 1.05; letter-spacing: -.03em; margin: 0 0 24px; }
h3 { font-size: 24px; line-height: 1.2; letter-spacing: -.015em; margin: 40px 0 12px; } h4, h5, h6 { font-size: 18px; margin: 28px 0 8px; }
p, ul, ol, blockquote { margin: 0 0 16px; } li { margin: 4px 0; }
code { font: 0.88em var(--mono); background: var(--bg2); border: 1px solid var(--line); border-radius: 4px; padding: 0 4px; overflow-wrap: anywhere; }
pre { background: var(--bg2); border: 1px solid var(--line); border-radius: 6px; padding: 14px 16px; overflow-x: auto; margin: 0 0 16px; }
pre code { border: 0; padding: 0; background: none; overflow-wrap: normal; }
blockquote { border-left: 3px solid var(--line); padding-left: 16px; color: var(--muted); }
.table { overflow-x: auto; margin: 0 0 16px; } table { border-collapse: collapse; font-size: 14px; min-width: 100%; }
th, td { border-bottom: 1px solid var(--line); padding: 8px 10px; text-align: left; vertical-align: top; } th { font-weight: 600; }
.foot { margin-top: 96px; color: var(--muted); font-size: 14px; border-top: 1px solid var(--line); padding-top: 24px; }
"""


def build():
    """The whole page as a string."""
    version = open(os.path.join(ROOT, "VERSION")).read().strip()
    used, parts, toc_html = set(), [], []
    for n, (path, title, stop) in enumerate(CHAPTERS + [APPENDIX], 1):
        appendix = (path, title, stop) == APPENDIX
        cid = slug(("appendix " if appendix else f"chapter {n} ") + title, used)
        toc = []
        body = convert(chapter_text(path, stop), 1, used, toc, cid)
        label = "Appendix A" if appendix else f"Chapter {n}"
        parts.append(f'<section class="chapter" aria-labelledby="{cid}"><p class="label">{label}</p><h2 id="{cid}">{html.escape(title)}</h2>\n{body}\n'
                     f'<p class="label"><a href="{REPO}{path}">Source: {path}</a></p></section>')
        sub = "".join(f'<li><a href="#{h}">{html.escape(t)}</a></li>' for h, t in toc)
        toc_html.append(f'<li><a href="#{cid}">{label}: {html.escape(title)}</a>' + (f"<ol>{sub}</ol>" if sub else "") + "</li>")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>The Turing Book</title><meta name="description" content="How Samantha works, learns and stays safe, from Turing's own docs.">
<link rel="icon" href="../icon.svg" type="image/svg+xml"><style>{CSS}</style></head>
<body><main>
<p class="label"><a href="../">Turing</a> · v{html.escape(version)}</p>
<h1>The Turing Book</h1>
<p class="sub">How Samantha works, how she learns, and what she will never do. Built from the project's own docs on every release.</p>
<nav class="toc" aria-label="Contents"><p class="label">Contents</p><ol>{''.join(toc_html)}</ol></nav>
{''.join(parts)}
<p class="foot"><a href="../">turing.jaybulb.com</a> · <a href="https://github.com/nulljosh/turing">Source</a> · Apache 2.0</p>
</main></body></html>
"""


def check():
    """Self-check: the converter on the shapes the docs use, and the real book builds with every chapter."""
    used, toc = set(), []
    out = convert("# T\n\n## Hi *there*\n\nA `x<y` **b** [r](docs/a.md) [j](javascript:alert(1)).\n\n- one\n- two\n\n| a | b |\n|---|---|\n| 1 | 2 |\n\n```\n<tag>\n```", 1, used, toc, "c")
    assert "<h3" in out and toc and toc[0][1] == "Hi there", toc
    assert "<code>x&lt;y</code>" in out and "<strong>b</strong>" in out and REPO + "docs/a.md" in out, out
    assert "javascript:" not in out, "a javascript: link must not survive"
    assert "<ul><li>one</li><li>two</li></ul>" in out and "<td>1</td>" in out and "&lt;tag&gt;" in out, out
    page = build()
    for _, title, _ in CHAPTERS + [APPENDIX]:
        assert html.escape(title) in page, title
    assert "## Inbox" not in page and "Ingested" not in page.split("Where she is going")[1].split("The log")[0]
    print(f"gen_book ok ({len(page) // 1024} KB)")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        page = build()
        with open(OUT, "w", encoding="utf-8") as f:
            f.write(page)
        print(f"wrote {os.path.relpath(OUT, ROOT)} ({len(page) // 1024} KB)")
