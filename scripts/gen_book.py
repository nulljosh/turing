"""The Turing Book: a picture book about Samantha that flips like paper, web/book/index.html, linked from the landing.

The words live in docs/BOOK.md: each "## " heading is one page, its "art:" line names a drawing below, and every page
stays plain enough for anyone (the check holds each page to MAX_WORDS). deploy.yml builds it before every
deploy, so nothing generated is committed. Grown-ups get a link to the full docs on the back cover. Standard library.

    python3 scripts/gen_book.py            # writes web/book/index.html and book.js
    python3 scripts/gen_book.py --check    # self-check: the pages, the art, the word limit; writes nothing
"""
import html
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "docs", "BOOK.md")
OUT = os.path.join(ROOT, "web", "book", "index.html")
DOCS = "https://github.com/nulljosh/turing/tree/main/docs"
MAX_WORDS = 80
# the brand kit (brand/tokens.css) made soft for a picture book: pastel fills, a gentle navy line, nothing harsh
INK, NAVY, SKY, BLUE, ORANGE = "#1c3d66", "#2a5a92", "#cfe4f8", "#8cc0f0", "#ffb877"
TEAL, YELLOW, CORAL, WHITE = "#86d8d1", "#ffe48a", "#f8a99d", "#fff"
PANELS = ["#e6f1fc", "#fff2b3", "#dcf4f1", "#ffe3de", "#eef5fd"]  # a light tint behind each drawing, in turn


def star(cx, cy, r):
    """The points of a five-pointed star."""
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        d = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + d * math.cos(a):.1f},{cy - d * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}"'


def cells(y, size, fills, step, x=-8):
    """Squares of her tape side by side."""
    return "".join(f'<rect x="{x + k * step}" y="{y}" width="{size}" height="{size}" rx="5" fill="{f}"/>' for k, f in enumerate(fills))


ART = {  # 120 x 120 drawings with thick ink outlines, like an old computer manual printed in colour
    "robot": f'<line x1="60" y1="35" x2="60" y2="18"/><circle cx="60" cy="13" r="6" fill="{ORANGE}"/>'
             f'<rect x="12" y="55" width="12" height="22" rx="4" fill="{ORANGE}"/><rect x="96" y="55" width="12" height="22" rx="4" fill="{ORANGE}"/>'
             f'<rect x="24" y="35" width="72" height="62" rx="16" fill="{BLUE}"/><circle cx="45" cy="60" r="7" fill="{INK}"/>'
             f'<circle cx="75" cy="60" r="7" fill="{INK}"/><path d="M44 78 Q60 91 76 78"/>',
    "stars": f'{star(36, 44, 24)} fill="{ORANGE}"/>{star(84, 40, 18)} fill="{TEAL}"/>{star(66, 86, 22)} fill="{YELLOW}"/>',
    "cursor": f'<rect x="10" y="20" width="92" height="70" rx="8" fill="{WHITE}"/><path d="M10 38 V28 a8 8 0 0 1 8 -8 H94 a8 8 0 0 1 8 8 V38 Z" fill="{BLUE}"/>'
              f'<circle cx="21" cy="29" r="3" fill="{WHITE}" stroke="none"/><circle cx="31" cy="29" r="3" fill="{WHITE}" stroke="none"/>'
              f'<rect x="22" y="50" width="46" height="13" rx="6.5" fill="{SKY}"/><rect x="22" y="71" width="28" height="9" rx="4.5" fill="{TEAL}"/>'
              f'<path d="M66 56 L66 103 L78 92 L86 110 L95 106 L87 89 L103 88 Z" fill="{ORANGE}"/>',
    "paint": f'<path d="M58 18 C28 18 10 40 12 64 C14 90 36 106 58 104 C70 103 66 92 62 86 C57 78 64 70 74 72 C92 76 106 68 106 54 C106 32 84 18 58 18 Z" fill="{WHITE}"/>'
             f'<circle cx="36" cy="46" r="8" fill="{CORAL}"/><circle cx="60" cy="36" r="8" fill="{ORANGE}"/><circle cx="84" cy="48" r="8" fill="{TEAL}"/>'
             f'<circle cx="34" cy="72" r="8" fill="{BLUE}"/><path d="M112 70 L80 104" stroke-width="10"/><path d="M112 70 L82 102" stroke="{ORANGE}" stroke-width="4"/>'
             f'<path d="M84 96 C74 96 72 106 66 112 C78 116 90 110 90 102 Z" fill="{NAVY}"/>',
    "globe": f'<circle cx="50" cy="66" r="40" fill="{BLUE}"/><path d="M50 26 C30 44 30 88 50 106 M50 26 C70 44 70 88 50 106 M11 58 H89 M14 82 H86"/>'
             f'<path d="M70 10 H104 a8 8 0 0 1 8 8 V36 a8 8 0 0 1 -8 8 H92 L82 56 V44 H70 a8 8 0 0 1 -8 -8 V18 a8 8 0 0 1 8 -8 Z" fill="{ORANGE}"/>'
             f'<path d="M74 22 H100 M74 32 H92"/>',
    "toolbox": f'<path d="M30 50 L37 18 L44 50" fill="{YELLOW}"/><path d="M78 50 L84 26 L90 50" fill="{TEAL}"/>'
               f'<path d="M46 50 V38 H74 V50"/><rect x="16" y="50" width="88" height="50" rx="7" fill="{ORANGE}"/><path d="M16 68 H104"/>'
               f'<rect x="52" y="60" width="16" height="16" rx="3" fill="{WHITE}"/>',
    "lock": f'<path d="M42 56 V42 a18 18 0 0 1 36 0 V56"/><rect x="28" y="56" width="64" height="46" rx="9" fill="{ORANGE}"/>'
            f'<circle cx="60" cy="75" r="6" fill="{INK}"/><rect x="57" y="77" width="6" height="13" fill="{INK}"/>',
    "hand": f'<path d="M20 22 H100 a8 8 0 0 1 8 8 V74 a8 8 0 0 1 -8 8 H52 L32 102 V82 H20 a8 8 0 0 1 -8 -8 V30 a8 8 0 0 1 8 -8 Z" fill="{YELLOW}"/>'
            f'<text x="60" y="62" text-anchor="middle" font-size="28" font-weight="700" fill="{INK}" stroke="none">OK?</text>',
    "question": f'<circle cx="60" cy="60" r="46" fill="{TEAL}"/>'
                f'<text x="60" y="83" text-anchor="middle" font-size="66" font-weight="700" fill="{INK}" stroke="none">?</text>',
    "devices": f'<rect x="10" y="22" width="78" height="54" rx="6" fill="{NAVY}"/><rect x="18" y="30" width="62" height="38" rx="2" fill="{SKY}"/>'
               f'<path d="M4 76 H94 L100 88 H-2 Z" transform="translate(4 0)" fill="{WHITE}"/><rect x="76" y="46" width="34" height="62" rx="7" fill="{ORANGE}"/>'
               f'<rect x="82" y="54" width="22" height="40" rx="2" fill="{WHITE}"/><path d="M90 101 H96"/><path d="M30 42 H54 M30 54 H46"/>',
    "sizes": f'<rect x="8" y="72" width="22" height="22" rx="5" fill="{TEAL}"/><rect x="38" y="58" width="30" height="36" rx="6" fill="{YELLOW}"/>'
             f'<rect x="76" y="34" width="38" height="60" rx="8" fill="{ORANGE}"/>'
             + "".join(f'<circle cx="{x - d}" cy="{y}" r="2.6" fill="{INK}" stroke="none"/><circle cx="{x + d}" cy="{y}" r="2.6" fill="{INK}" stroke="none"/><path stroke-width="3" d="M{x - d} {y + d + 1} Q{x} {y + 2 * d} {x + d} {y + d + 1}"/>'
                       for x, y, d in ((19, 80, 4), (53, 72, 5), (95, 56, 7))) + '<path d="M2 102 H118"/>',
    "rocket": f'<path d="M44 78 L24 88 L30 62 Z" fill="{CORAL}"/><path d="M76 78 L96 88 L90 62 Z" fill="{CORAL}"/>'
              f'<path d="M60 8 C82 26 86 56 76 84 H44 C34 56 38 26 60 8 Z" fill="{WHITE}"/><path d="M46 28 C50 19 55 12 60 8 C65 12 70 19 74 28 Z" fill="{BLUE}"/>'
              f'<circle cx="60" cy="48" r="10" fill="{SKY}"/><path d="M50 86 C48 98 56 102 60 114 C64 102 72 98 70 86 Z" fill="{ORANGE}"/>',
    "chat": f'<path d="M16 14 H74 a8 8 0 0 1 8 8 V44 a8 8 0 0 1 -8 8 H38 L24 66 V52 H16 a8 8 0 0 1 -8 -8 V22 a8 8 0 0 1 8 -8 Z" fill="{WHITE}"/><path d="M22 28 H68 M22 39 H52"/>'
            f'<path d="M48 62 H104 a8 8 0 0 1 8 8 V90 a8 8 0 0 1 -8 8 H98 V112 L84 98 H48 a8 8 0 0 1 -8 -8 V70 a8 8 0 0 1 8 -8 Z" fill="{ORANGE}"/><path d="M54 76 H98 M54 86 H82"/>',
    "stairs": f'<path d="M12 104 H38 V84 H60 V64 H82 V44 H108 V104 Z" fill="{BLUE}"/><line x1="96" y1="44" x2="96" y2="14"/>'
              f'<path d="M96 14 L114 21 L96 28 Z" fill="{ORANGE}"/>',
    "ladder": f'<circle cx="60" cy="62" r="48" fill="{SKY}" stroke="none"/><line x1="40" y1="14" x2="40" y2="112"/>'
              f'<line x1="80" y1="14" x2="80" y2="112"/>' + "".join(f'<line x1="40" y1="{y}" x2="80" y2="{y}"/>' for y in (30, 50, 70, 90))
              + f'{star(60, 12, 10)} fill="{ORANGE}"/>',
    "tape": f'<rect x="-10" y="28" width="140" height="40" fill="{WHITE}"/>' + cells(36, 24, (TEAL, BLUE, ORANGE, CORAL, YELLOW), 32, -16)
            + f'<path fill-rule="evenodd" d="M36 18 H84 a7 7 0 0 1 7 7 V72 a7 7 0 0 1 -7 7 H76 V104 a7 7 0 0 1 -7 7 H51 a7 7 0 0 1 -7 -7 V79 H36 a7 7 0 0 1 -7 -7 V25 a7 7 0 0 1 7 -7 Z M44 32 V64 H76 V32 Z" fill="{NAVY}"/>',
    "wave": f'<path d="M42 104 C26 92 20 74 14 58 C10 48 22 42 27 52 L34 66 L24 32 C21 21 34 17 38 28 L47 56 L44 22 C43 11 57 10 59 21 L62 54 L68 26 C70 15 83 18 81 29 L76 64 '
            f'C82 56 88 52 96 52 C104 53 103 61 97 64 C88 70 86 82 80 94 C76 104 70 110 60 110 C53 110 47 108 42 104 Z" fill="{ORANGE}"/><path d="M92 14 C100 18 105 25 107 33 M99 4 C108 9 115 18 117 28"/>',
    "heart": f'<path d="M60 102 C18 74 12 50 25 35 C38 21 56 27 60 42 C64 27 82 21 95 35 C108 50 102 74 60 102 Z" fill="{CORAL}"/>',
}


PAINTED = os.path.join(ROOT, "web", "book-art")  # Higgsfield spot illustrations, one <art>.webp each, used over the line drawing


def svg(name, size=""):
    """One drawing: the painted web/book-art/<name>.webp when there is one, else inline SVG. Decorative either way."""
    if os.path.exists(os.path.join(PAINTED, name + ".webp")):
        return f'<img class="art{size} painted" src="../book-art/{name}.webp" alt="" loading="lazy" decoding="async">'
    return (f'<svg class="art{size}" viewBox="0 0 120 120" aria-hidden="true" focusable="false" fill="none" stroke="{INK}" '
            f'stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round">{ART[name]}</svg>')


def pages(text):
    """docs/BOOK.md as [(title, art, [paragraphs])], one per '## ' heading."""
    out = []
    for chunk in re.split(r"^## ", text, flags=re.M)[1:]:
        title, _, rest = chunk.partition("\n")
        art = re.search(r"^art:\s*(\w+)", rest, re.M)
        rest = re.sub(r"^art:.*$", "", rest, flags=re.M)
        paras = [" ".join(p.split()) for p in re.split(r"\n\s*\n", rest) if p.strip()]
        out.append((title.strip(), art.group(1) if art else "stars", paras))
    return out


def words(page):
    """How many words a page asks a child to read."""
    return len(" ".join([page[0], *page[2]]).split())


def leaf(inner, cls="", back=""):
    """One sheet of the book: its front, and a back that shows on the left once it is turned (on a wide screen that
    back holds the next page's picture, big, so every spread reads like a picture book: picture left, words right)."""
    return f'<article class="leaf {cls}"><div class="face">{inner}</div><div class="back" aria-hidden="true">{back}</div></article>'


CSS = f"""
@font-face {{ font-family: "Samantha Sans"; src: url(../fonts/SamanthaSans-Medium.woff2) format("woff2"); font-weight: 400 500; font-display: swap; }}
@font-face {{ font-family: "Samantha Sans"; src: url(../fonts/SamanthaSans-Semibold.woff2) format("woff2"); font-weight: 600 800; font-display: swap; }}
:root {{ --desk: {SKY}; --ink: {INK}; --paper: #fff; --muted: #5a7391; --soft: 0 10px 28px rgba(28, 61, 102, .13); --cover: {NAVY}; color-scheme: light dark; }}
@media (prefers-color-scheme: dark) {{ :root {{ --desk: #14294a; }} body {{ color: #f0f6fc; }} }}
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; height: 100%; }}
body {{ background: var(--desk); font-family: "Samantha Sans", system-ui, sans-serif; overflow: hidden; }}
main {{ min-height: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 34px; padding: 16px; }}
.stage {{ --w: min(92vw, calc(min(76vh, 680px) * 0.72)); perspective: 2200px; width: var(--w); transition: transform .7s ease; }}
.book {{ position: relative; width: 100%; aspect-ratio: 5 / 7; transform-style: preserve-3d; }}
.leaf {{ position: absolute; inset: 0; transform-origin: left center; transform-style: preserve-3d; cursor: pointer;
  transition: z-index 0s .42s; }}  /* the turn itself is a keyframe animation below; the stack order swaps as it passes 90 degrees */
.leaf.turned {{ transform: rotateY(-180deg); }}
/* never trust backface-visibility alone (WebKit can flatten 3D): each side is hidden outright, swapped at the half-way point of the turn */
.face, .back {{ transition: visibility 0s .42s; }}
.leaf:not(.turned) .back, .leaf.turned .face {{ visibility: hidden; }}
.face, .back {{ position: absolute; inset: 0; backface-visibility: hidden; -webkit-backface-visibility: hidden; border: 2.5px solid var(--ink);
  border-radius: 8px 26px 26px 8px; background: var(--paper); color: var(--ink); overflow: hidden; }}
.face {{ box-shadow: var(--soft); display: flex; flex-direction: column; padding: 7% 8% 5%; font-size: clamp(14px, calc(var(--w) * .043), 22px); line-height: 1.45; }}
.back {{ transform: rotateY(180deg); border-radius: 26px 8px 8px 26px;
  background: radial-gradient(circle, {SKY} 1.5px, transparent 1.6px) 0 0 / 22px 22px, var(--paper); }}
.back .spread {{ position: absolute; inset: 7%; border: 2.5px solid var(--ink); border-radius: 24px; display: grid; place-items: center; overflow: hidden; }}
.back .spread .art {{ width: 72%; }}
.back .spread::after {{ content: ""; position: absolute; inset: 0; pointer-events: none;
  background: repeating-linear-gradient(0deg, rgba(255, 255, 255, .3) 0 1px, transparent 1px 3px),
    conic-gradient(rgba(255, 255, 255, .42) 25%, transparent 0 50%, rgba(255, 255, 255, .42) 0 75%, transparent 0) 0 0 / 4px 4px; }}
.panel {{ border: 2.5px solid var(--ink); border-radius: 22px; display: grid; place-items: center; padding: 6%; margin-bottom: 6%; flex: 0 0 auto; }}
.art {{ width: 44%; height: auto; position: relative; z-index: 1; }}  /* above the dither, so the lines stay whole */
.art.painted {{ width: 64%; }} .back .spread .art.painted {{ width: 84%; }}
/* every picture looks like it is on Samantha's little screen, softly: a 2x2 dither and scanlines in white, and a slow rolling bar */
.panel, .cover .hero span {{ position: relative; overflow: hidden; }}
.panel::after, .cover .hero span::after {{ content: ""; position: absolute; inset: 0; pointer-events: none;
  background: repeating-linear-gradient(0deg, rgba(255, 255, 255, .3) 0 1px, transparent 1px 3px),
    conic-gradient(rgba(255, 255, 255, .42) 25%, transparent 0 50%, rgba(255, 255, 255, .42) 0 75%, transparent 0) 0 0 / 4px 4px; }}
.panel::before, .cover .hero span::before {{ content: ""; position: absolute; left: 0; right: 0; height: 30%; top: -30%; z-index: 2; pointer-events: none;
  background: linear-gradient(180deg, transparent, rgba(255, 255, 255, .28), transparent); animation: roll 5s linear infinite; }}
@keyframes roll {{ to {{ top: 100%; }} }}
h1, h2 {{ margin: 0 0 .45em; line-height: 1.1; font-weight: 800; letter-spacing: -.01em; }}
h2 {{ font-size: 1.45em; }}
p {{ margin: 0 0 .7em; }}
.num {{ margin-top: auto; align-self: flex-end; font-weight: 700; font-size: .8em; border: 2.5px solid var(--ink); border-radius: 999px; padding: .1em .7em; }}
.cover .face {{ background: var(--cover); color: #fff; padding: 0; }}
.cover .band {{ background: #fff; color: var(--ink); border-bottom: 2.5px solid var(--ink); padding: 8% 8% 6%; }}
.cover .tag {{ display: inline-block; font-size: .7em; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  border: 2.5px solid var(--ink); border-radius: 6px; padding: .15em .5em; margin-bottom: .8em; }}
.cover h1 {{ font-size: 2.1em; margin: 0 0 .3em; }}
.cover .sub {{ margin: 0; color: var(--muted); }}
.cover .hero {{ flex: 1; display: grid; place-items: center; }}
.cover .hero span {{ width: 62%; aspect-ratio: 1; border-radius: 50%; background: #fff; border: 2.5px solid var(--ink); display: grid; place-items: center; }}
.cover .hero .art {{ width: 78%; }}
.cover .foot {{ display: flex; justify-content: space-between; padding: 0 8% 7%; font-weight: 700; font-size: .85em; }}
.end .face {{ background: {SKY}; }}
.epigraph .face {{ justify-content: center; padding: 10% 11%; background: {SKY}; }}
.epigraph .mark {{ font-size: 5em; line-height: .6; font-weight: 800; }}
.epigraph blockquote {{ margin: 0; }}
.epigraph blockquote p {{ font-size: 1.35em; font-weight: 700; line-height: 1.3; margin: .2em 0 1em; }}
.epigraph footer {{ font-weight: 700; font-size: .85em; text-transform: uppercase; letter-spacing: .08em; border-top: 2.5px solid var(--ink); padding-top: .6em; display: inline-block; }}
a {{ color: inherit; text-underline-offset: 3px; text-decoration-thickness: 2px; }}
.controls {{ display: flex; align-items: center; gap: 14px; }}
.controls button {{ font: 700 17px/20px "Samantha Sans", system-ui, sans-serif; color: var(--ink); background: #fff; border: 2.5px solid var(--ink);
  border-radius: 999px; padding: 10px 20px; box-shadow: 0 5px 14px rgba(28, 61, 102, .18); cursor: pointer; white-space: nowrap; }}
#next {{ background: {ORANGE}; }}
.controls button:active {{ transform: translateY(2px); box-shadow: 0 2px 6px rgba(28, 61, 102, .18); }}
.controls button:disabled {{ opacity: .35; cursor: default; }}
.controls button:focus-visible, a:focus-visible {{ outline: 3px solid #fff; box-shadow: 0 0 0 6px {NAVY}; outline-offset: 3px; }}
:fullscreen .stage, :-webkit-full-screen .stage {{ --w: min(92vw, calc(86vh * 0.72)); }}
.count {{ font-weight: 700; min-width: 4.5em; text-align: center; }}
.sr {{ position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }}
@media (min-width: 900px) {{ .stage.open {{ transform: translateX(50%); }}
  /* a spread: the big picture is on the left page, so the right page is only words, set larger and centered */
  .leaf.words .panel {{ display: none; }} .leaf.words .face {{ justify-content: center; font-size: clamp(16px, calc(var(--w) * .05), 26px); }} .leaf.words h2 {{ font-size: 1.6em; }} .leaf.words .num {{ margin-top: 0; position: absolute; right: 8%; bottom: 5%; }} }}
/* a phone: the page is as tall as the screen allows, with a smaller picture, so no words are cut; a page that still runs over scrolls */
@media (max-width: 480px) {{ main {{ gap: 20px; }} .stage {{ --w: 92vw; }} .book {{ aspect-ratio: auto; height: min(calc(100svh - 112px), 138vw); }}
  .face {{ overflow-y: auto; }} .art {{ width: 34%; }} .art.painted {{ width: 46%; }} .panel {{ padding: 4%; }}
  .controls {{ gap: 8px; }} .controls button {{ font-size: 15px; padding: 14px 11px; }} .count {{ min-width: 3.4em; }} }}
@media (max-width: 360px) {{ .controls {{ gap: 4px; }} .controls button {{ font-size: 14px; padding: 14px 8px; }} }}
@media (max-width: 899px) {{ .leaf.turned {{ opacity: 0; transition: z-index 0s .42s, opacity .2s .75s; }} }}
/* Disney's principles on a sheet of paper: anticipation (it lifts against the turn), an arc (it rises off the book), slow in and
   slow out, a little squash and stretch (a bend at the top of the arc), follow-through (it overshoots and settles) and a
   secondary action (its face darkens as it tilts away from the light). Each side is swapped at 90 degrees, about 0.42 s in. */
.leaf.fwd {{ animation: turn .9s both; }}
.leaf.rev {{ animation: unturn .9s both; }}
@keyframes turn {{
  0% {{ transform: rotateY(0); animation-timing-function: cubic-bezier(.3, 0, .5, 1); }}
  14% {{ transform: rotateY(-9deg) translateZ(6px); animation-timing-function: cubic-bezier(.55, 0, .9, .6); }}
  50% {{ transform: rotateY(-95deg) translateZ(42px) skewY(-1.5deg); animation-timing-function: cubic-bezier(.1, .4, .45, 1); }}
  86% {{ transform: rotateY(-186deg) translateZ(4px); animation-timing-function: ease-in-out; }}
  100% {{ transform: rotateY(-180deg); }} }}
@keyframes unturn {{
  0% {{ transform: rotateY(-180deg); animation-timing-function: cubic-bezier(.3, 0, .5, 1); }}
  14% {{ transform: rotateY(-171deg) translateZ(6px); animation-timing-function: cubic-bezier(.55, 0, .9, .6); }}
  50% {{ transform: rotateY(-85deg) translateZ(42px) skewY(1.5deg); animation-timing-function: cubic-bezier(.1, .4, .45, 1); }}
  86% {{ transform: rotateY(6deg) translateZ(4px); animation-timing-function: ease-in-out; }}
  100% {{ transform: rotateY(0); }} }}
.leaf.fwd .face::before, .leaf.rev .back::before {{ content: ""; position: absolute; inset: 0; z-index: 2; pointer-events: none;
  background: linear-gradient(90deg, rgba(0, 32, 63, .32), rgba(0, 32, 63, .08)); animation: shade .9s both; }}
@keyframes shade {{ 0%, 100% {{ opacity: 0; }} 46% {{ opacity: 1; }} }}
@media (prefers-reduced-motion: reduce) {{ .leaf, .stage, .face, .back {{ transition: none !important; }} .leaf.fwd, .leaf.rev, .leaf .face::before, .leaf .back::before {{ animation: none !important; }} .panel::before, .cover .hero span::before {{ animation: none; display: none; }} }}
"""

JS = """
const leaves = [...document.querySelectorAll('.leaf')], stage = document.querySelector('.stage');
const prev = document.getElementById('prev'), next = document.getElementById('next');
const count = document.getElementById('count'), live = document.getElementById('live');
let at = 0;
function show(i, quiet) {
  at = Math.max(0, Math.min(leaves.length - 1, i));
  leaves.forEach((leaf, k) => {
    const was = leaf.classList.contains('turned'), now = k < at;
    if (was !== now && !quiet) {  // play the turn: forward or back, then drop the class so the next turn replays it
      leaf.classList.remove('fwd', 'rev'); void leaf.offsetWidth; leaf.classList.add(now ? 'fwd' : 'rev');
      leaf.addEventListener('animationend', function done(e) { if (e.target === leaf) { leaf.classList.remove('fwd', 'rev'); leaf.removeEventListener('animationend', done); } });
    }
    leaf.classList.toggle('turned', now);
    leaf.style.zIndex = k < at ? k + 1 : leaves.length - k + leaves.length;
    leaf.inert = k !== at;
    leaf.setAttribute('aria-hidden', k !== at);
  });
  stage.classList.toggle('open', at > 0);
  count.textContent = `${at + 1} / ${leaves.length}`;
  prev.disabled = at === 0; next.disabled = at === leaves.length - 1;
  if (!quiet) live.textContent = `Page ${at + 1} of ${leaves.length}`;
  history.replaceState(null, '', at ? `#p${at + 1}` : location.pathname);
}
prev.onclick = () => show(at - 1);
next.onclick = () => show(at + 1);
document.addEventListener('keydown', e => {
  if (e.key === 'ArrowRight' || e.key === 'PageDown') show(at + 1);
  if (e.key === 'ArrowLeft' || e.key === 'PageUp') show(at - 1);
  if (e.key === 'Home') show(0);
  if (e.key === 'End') show(leaves.length - 1);
});
let x0 = null;
document.querySelector('.book').addEventListener('pointerdown', e => { x0 = e.clientX; });
document.querySelector('.book').addEventListener('pointerup', e => {
  if (x0 === null || e.target.closest('a')) return;
  const dx = e.clientX - x0; x0 = null;
  if (Math.abs(dx) > 40) return show(at + (dx < 0 ? 1 : -1));
  const box = leaves[at].getBoundingClientRect();
  show(at + (e.clientX > box.left + box.width / 2 ? 1 : -1));
});
const full = document.getElementById('full'), root = document.documentElement;
const enter = root.requestFullscreen || root.webkitRequestFullscreen, leave = document.exitFullscreen || document.webkitExitFullscreen;
const isFull = () => !!(document.fullscreenElement || document.webkitFullscreenElement);
if (enter) {  // phones without the API (iPhone Safari) never see the button
  full.hidden = false;
  full.onclick = () => isFull() ? leave.call(document) : enter.call(root);
  const sync = () => { full.textContent = isFull() ? 'Exit' : 'Full screen'; full.setAttribute('aria-pressed', isFull()); };
  document.addEventListener('fullscreenchange', sync); document.addEventListener('webkitfullscreenchange', sync);
  document.addEventListener('keydown', e => { if (e.key === 'f' && !e.metaKey && !e.ctrlKey) full.click(); });
}
const start = /^#p(\\d+)$/.exec(location.hash);
show(start ? Number(start[1]) - 1 : 0, true);
"""


def build():
    """The whole book as one page."""
    version = open(os.path.join(ROOT, "VERSION")).read().strip()
    book = pages(open(SOURCE, encoding="utf-8").read())
    cover = leaf(f'<div class="band"><span class="tag">The Turing Book</span><h1>Samantha, the Tiny Helper</h1>'
                 f'<p class="sub">A picture book about the helper who lives in your computer.</p></div>'
                 f'<div class="hero"><span>{svg("robot")}</span></div>'
                 f'<div class="foot"><span>turing.jaybulb.com</span><span>v{html.escape(version)}</span></div>', "cover")
    inner, n = [], 1  # n: this leaf's place in the book, the same number the counter shows (the cover is 1)
    for title, art, paras in book:
        n += 1
        if art == "quote":  # the opening quote: big words, who said it underneath, no picture and no page number
            inner.append(leaf(f'<span class="mark" aria-hidden="true">&#8220;</span><blockquote><p>{html.escape(" ".join(paras))}</p>'
                              f'<footer>{html.escape(title)}</footer></blockquote>', "epigraph"))
            continue
        body = "".join(f"<p>{html.escape(p)}</p>" for p in paras)
        inner.append(leaf(cls="words", inner=f'<div class="panel" style="background:{PANELS[n % len(PANELS)]}">{svg(art)}</div>'
                          f'<h2>{html.escape(title)}</h2>{body}<span class="num">{n}</span>'))
    end = leaf(f'<div class="panel" style="background:#fff">{svg("heart")}</div><h2>Thanks for reading!</h2>'
               f'<p><a href="../">Meet Samantha</a> and try her for free.</p>'
               f'<p>Grown-ups: how she really works is in <a href="{DOCS}">the full docs</a>.</p>'
               f'<span class="num">v{html.escape(version)}</span>', "end words")
    arts = [None] + [None if art == "quote" else (art, PANELS[(k + 2) % len(PANELS)]) for k, (_, art, _) in enumerate(book)] + [("heart", "#ffffff")]
    sheets = [cover, *inner, end]
    for k in range(len(sheets) - 1):
        if arts[k + 1]:
            art, tint = arts[k + 1]
            sheets[k] = sheets[k].replace('<div class="back" aria-hidden="true"></div>',
                                          f'<div class="back" aria-hidden="true"><div class="spread" style="background:{tint}">{svg(art)}</div></div>', 1)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Samantha, the Tiny Helper: The Turing Book</title>
<meta name="description" content="A picture book about Samantha, the helper who lives in your computer.">
<link rel="icon" href="../logo.svg" type="image/svg+xml"><style>{CSS}</style></head>
<body><main>
<div class="stage"><div class="book">{''.join(sheets)}</div></div>
<nav class="controls" aria-label="Turn the pages"><button id="prev" type="button" aria-label="Previous page">&#8249; Back</button>
<span class="count" id="count" aria-hidden="true"></span><button id="next" type="button" aria-label="Next page">Next &#8250;</button>
<button id="full" type="button" aria-pressed="false" hidden>Full screen</button></nav>
<p class="sr" id="live" aria-live="polite"></p>
</main><script src="book.js"></script></body></html>
"""


def demo():
    """Self-check: every page has words, a known drawing and few enough words; the page builds small."""
    book = pages(open(SOURCE, encoding="utf-8").read())
    assert 6 <= len(book) <= 18, len(book)
    for page in book:
        assert page[2], f"{page[0]}: no words"
        assert page[1] in ART or page[1] == "quote", f"{page[0]}: unknown art {page[1]}"
        assert words(page) <= MAX_WORDS, f"{page[0]}: {words(page)} words, keep a page to {MAX_WORDS} or fewer"
    assert pages("intro\n## A\nart: lock\n\none\n\ntwo") == [("A", "lock", ["one", "two"])]
    page = build()
    assert "<script>" not in page, "web/_headers refuses inline scripts"
    assert "\u2014" not in page and page.count('class="leaf') == len(book) + 2
    assert len(page) < 60_000, f"the book is {len(page) // 1024} KB; it should stay small"
    print(f"gen_book ok ({len(book)} pages, {len(page) // 1024} KB)")


if __name__ == "__main__":
    if "--check" in sys.argv:
        demo()
    else:
        page = build()
        os.makedirs(os.path.dirname(OUT), exist_ok=True)
        with open(OUT, "w", encoding="utf-8") as f:
            f.write(page)
        with open(os.path.join(os.path.dirname(OUT), "book.js"), "w", encoding="utf-8") as f:
            f.write(JS.lstrip())  # a file of its own: web/_headers refuses inline scripts
        print(f"wrote {os.path.relpath(OUT, ROOT)} ({len(page) // 1024} KB)")
