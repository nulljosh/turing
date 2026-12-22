"""Two picture books that flip like paper: The Turing Book (web/book/index.html, about Samantha, linked from the landing)
and a Joshua Tree book (web/book/joshua-tree.html).

The words live in docs/BOOK.md and docs/JOSHUA-TREE-BOOK.md: each "## " heading is one page, its "art:" line names a drawing
below, and every page stays plain enough for anyone (the check holds each page to MAX_WORDS). deploy.yml builds them before
every deploy, so nothing generated is committed. Grown-ups get a link to the full docs on the back cover. Standard library.

    python3 scripts/gen_book.py            # writes web/book/index.html, web/book/joshua-tree.html and book.js
    python3 scripts/gen_book.py --check    # self-check: the pages, the art, the word limit; writes nothing
"""
import html
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOURCE = os.path.join(ROOT, "docs", "BOOK.md")
BOOK_DIR = os.path.join(ROOT, "web", "book")
OUT = os.path.join(BOOK_DIR, "index.html")
JT_SOURCE = os.path.join(ROOT, "docs", "JOSHUA-TREE-BOOK.md")
JT_OUT = os.path.join(BOOK_DIR, "joshua-tree.html")  # same folder as index.html, so its ../fonts and book.js paths hold
JT_SITE = "https://joshuatree.heyitsmejosh.com"
JT_CODE = "https://github.com/nulljosh/joshuatree"
DOCS = "https://github.com/nulljosh/turing/tree/main/docs"
MAX_WORDS = 80
# the brand kit (brand/tokens.css): graphite and silver, one accent, no hues. Names say the role each plays in the drawings.
INK, COBALT, TEAL, MINT, LILAC, SKY = "#111", "#2a2c31", "#6b7079", "#d3d6db", "#a9aeb6", "#c4c8cf"
PANELS = ["#f4f5f6", "#eceef0", "#e3e5e8"]  # light tints behind each drawing, in turn, so its colored fills stand out


def star(cx, cy, r):
    """The points of a five-pointed star."""
    pts = []
    for i in range(10):
        a = math.pi / 2 + i * math.pi / 5
        d = r if i % 2 == 0 else r * 0.45
        pts.append(f"{cx + d * math.cos(a):.1f},{cy - d * math.sin(a):.1f}")
    return f'<polygon points="{" ".join(pts)}"'


ART = {  # 120 x 120 drawings with thick ink outlines; fills from the brand kit's greys
    "robot": f'<line x1="60" y1="35" x2="60" y2="18"/><circle cx="60" cy="13" r="6" fill="{MINT}"/>'
             f'<rect x="12" y="55" width="12" height="22" rx="4" fill="{SKY}"/><rect x="96" y="55" width="12" height="22" rx="4" fill="{SKY}"/>'
             f'<rect x="24" y="35" width="72" height="62" rx="16" fill="{LILAC}"/><circle cx="45" cy="60" r="7" fill="{INK}"/>'
             f'<circle cx="75" cy="60" r="7" fill="{INK}"/><path d="M44 78 Q60 91 76 78" fill="none"/>',
    "stars": f'{star(36, 44, 24)} fill="{LILAC}"/>{star(84, 40, 18)} fill="{MINT}"/>{star(66, 86, 22)} fill="{SKY}"/>',
    "toolbox": f'<path d="M30 50 L37 18 L44 50" fill="{LILAC}"/><path d="M78 50 L84 26 L90 50" fill="{MINT}"/>'
               f'<path d="M46 50 V38 H74 V50" fill="none"/><rect x="16" y="50" width="88" height="50" rx="7" fill="{TEAL}"/>'
               f'<rect x="53" y="64" width="14" height="11" rx="2" fill="#fff"/>',
    "stairs": f'<path d="M12 104 H38 V84 H60 V64 H82 V44 H108 V104 Z" fill="{SKY}"/><line x1="96" y1="44" x2="96" y2="14"/>'
              f'<path d="M96 14 L114 21 L96 28 Z" fill="{MINT}"/>',
    "cloud": f'<path d="M30 70 C12 70 12 46 31 46 C33 26 64 22 72 39 C89 32 106 47 97 61 C106 70 98 70 92 70 Z" fill="{SKY}"/>'
             f'<line x1="60" y1="72" x2="60" y2="84" stroke-dasharray="3 5"/><rect x="42" y="84" width="36" height="24" rx="4" fill="#fff"/>',
    "lock": f'<path d="M42 56 V42 a18 18 0 0 1 36 0 V56" fill="none"/><rect x="28" y="56" width="64" height="46" rx="9" fill="{TEAL}"/>'
            f'<circle cx="60" cy="75" r="6" fill="{INK}"/><rect x="57" y="77" width="6" height="13" fill="{INK}"/>',
    "hand": f'<path d="M20 22 H100 a8 8 0 0 1 8 8 V74 a8 8 0 0 1 -8 8 H52 L32 102 V82 H20 a8 8 0 0 1 -8 -8 V30 a8 8 0 0 1 8 -8 Z" fill="{MINT}"/>'
            f'<text x="60" y="62" text-anchor="middle" font-size="28" font-weight="700" fill="{INK}" stroke="none">OK?</text>',
    "question": f'<circle cx="60" cy="60" r="46" fill="{LILAC}"/>'
                f'<text x="60" y="83" text-anchor="middle" font-size="66" font-weight="700" fill="{INK}" stroke="none">?</text>',
    "ladder": f'<circle cx="60" cy="62" r="48" fill="{SKY}" stroke="none"/><line x1="40" y1="14" x2="40" y2="112"/>'
              f'<line x1="80" y1="14" x2="80" y2="112"/>' + "".join(f'<line x1="40" y1="{y}" x2="80" y2="{y}"/>' for y in (30, 50, 70, 90))
              + f'{star(60, 12, 10)} fill="{MINT}"/>',
    "bulb": f'<path d="M60 14 C36 14 24 34 30 52 C34 64 44 68 44 82 H76 C76 68 86 64 90 52 C96 34 84 14 60 14 Z" fill="{MINT}"/>'
            f'<rect x="44" y="82" width="32" height="10" rx="2" fill="{SKY}"/><rect x="47" y="92" width="26" height="10" rx="2" fill="{SKY}"/>'
            f'<path d="M52 104 H68" /><path d="M50 60 Q55 50 60 60 Q65 70 70 60" fill="none"/>',
    "heart": f'<path d="M60 102 C18 74 12 50 25 35 C38 21 56 27 60 42 C64 27 82 21 95 35 C108 50 102 74 60 102 Z" fill="{LILAC}"/>',
}


PAINTED = os.path.join(ROOT, "web", "book-art")  # Higgsfield spot illustrations, one <art>.webp each, used over the line drawing


def svg(name, size=""):
    """One drawing: the painted web/book-art/<name>.webp when there is one, else inline SVG. Decorative either way."""
    if os.path.exists(os.path.join(PAINTED, name + ".webp")):
        return f'<img class="art{size} painted" src="../book-art/{name}.webp" alt="" loading="lazy" decoding="async">'
    return (f'<svg class="art{size}" viewBox="0 0 120 120" aria-hidden="true" focusable="false" fill="none" stroke="{INK}" '
            f'stroke-width="4" stroke-linejoin="round" stroke-linecap="round">{ART[name]}</svg>')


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
:root {{ --desk: #e3e5e8; --ink: {INK}; --paper: #fff; --muted: #5f6368; --cobalt: {COBALT}; color-scheme: light dark; }}
@media (prefers-color-scheme: dark) {{ :root {{ --desk: #000; }} body {{ color: #e8eaee; }} .controls button {{ background: #23272e; color: #e8eaee; }} }}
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
.face, .back {{ position: absolute; inset: 0; backface-visibility: hidden; -webkit-backface-visibility: hidden; border: 3px solid var(--ink);
  border-radius: 4px 14px 14px 4px; background: var(--paper); color: var(--ink); overflow: hidden; }}
.face {{ box-shadow: 6px 8px 0 var(--ink); display: flex; flex-direction: column; padding: 7% 8% 5%; font-size: clamp(14px, calc(var(--w) * .043), 22px); line-height: 1.45; }}
.back {{ transform: rotateY(180deg); border-radius: 14px 4px 4px 14px;
  background: radial-gradient(circle, #d3d6db 1.5px, transparent 1.6px) 0 0 / 22px 22px, var(--paper); }}
.back .spread {{ position: absolute; inset: 7%; border: 3px solid var(--ink); border-radius: 12px; display: grid; place-items: center; overflow: hidden; }}
.back .spread .art {{ width: 72%; }}
.back .spread::after {{ content: ""; position: absolute; inset: 0; pointer-events: none; mix-blend-mode: multiply;
  background: repeating-linear-gradient(0deg, rgba(17, 17, 17, .16) 0 1px, transparent 1px 3px),
    conic-gradient(rgba(17, 17, 17, .11) 25%, transparent 0 50%, rgba(17, 17, 17, .11) 0 75%, transparent 0) 0 0 / 4px 4px; }}
.panel {{ border: 3px solid var(--ink); border-radius: 12px; display: grid; place-items: center; padding: 6%; margin-bottom: 6%; flex: 0 0 auto; }}
.art {{ width: 44%; height: auto; position: relative; }}
.art.painted {{ width: 64%; }} .back .spread .art.painted {{ width: 84%; }}
/* every picture looks like it is on Samantha's little screen: a 2x2 ordered dither, scanlines, and a slow rolling bar */
.panel, .cover .hero span {{ position: relative; overflow: hidden; }}
.panel::after, .cover .hero span::after {{ content: ""; position: absolute; inset: 0; pointer-events: none; mix-blend-mode: multiply;
  background: repeating-linear-gradient(0deg, rgba(17, 17, 17, .16) 0 1px, transparent 1px 3px),
    conic-gradient(rgba(17, 17, 17, .11) 25%, transparent 0 50%, rgba(17, 17, 17, .11) 0 75%, transparent 0) 0 0 / 4px 4px; }}
.panel::before, .cover .hero span::before {{ content: ""; position: absolute; left: 0; right: 0; height: 30%; top: -30%; z-index: 1; pointer-events: none;
  background: linear-gradient(180deg, transparent, rgba(255, 255, 255, .28), transparent); animation: roll 5s linear infinite; }}
@keyframes roll {{ to {{ top: 100%; }} }}
h1, h2 {{ margin: 0 0 .45em; line-height: 1.1; font-weight: 800; letter-spacing: -.01em; }}
h2 {{ font-size: 1.45em; }}
p {{ margin: 0 0 .7em; }}
.num {{ margin-top: auto; align-self: flex-end; font-weight: 700; font-size: .8em; border: 2.5px solid var(--ink); border-radius: 999px; padding: .1em .7em; }}
.cover .face {{ background: var(--cobalt); color: #fff; padding: 0; }}
.cover .band {{ background: #fff; color: var(--ink); border-bottom: 3px solid var(--ink); padding: 8% 8% 6%; }}
.cover .tag {{ display: inline-block; font-size: .7em; font-weight: 700; letter-spacing: .08em; text-transform: uppercase;
  border: 2.5px solid var(--ink); border-radius: 6px; padding: .15em .5em; margin-bottom: .8em; }}
.cover h1 {{ font-size: 2.1em; margin: 0 0 .3em; }}
.cover .sub {{ margin: 0; color: var(--muted); }}
.cover .hero {{ flex: 1; display: grid; place-items: center; }}
.cover .hero span {{ width: 62%; aspect-ratio: 1; border-radius: 50%; background: #fff; border: 3px solid var(--ink); display: grid; place-items: center; }}
.cover .hero .art {{ width: 78%; }}
.cover .foot {{ display: flex; justify-content: space-between; padding: 0 8% 7%; font-weight: 700; font-size: .85em; }}
.end .face {{ background: {MINT}; }}
.epigraph .face {{ justify-content: center; padding: 10% 11%; background: {SKY}; }}
.epigraph .mark {{ font-size: 5em; line-height: .6; font-weight: 800; }}
.epigraph blockquote {{ margin: 0; }}
.epigraph blockquote p {{ font-size: 1.35em; font-weight: 700; line-height: 1.3; margin: .2em 0 1em; }}
.epigraph footer {{ font-weight: 700; font-size: .85em; text-transform: uppercase; letter-spacing: .08em; border-top: 3px solid var(--ink); padding-top: .6em; display: inline-block; }}
a {{ color: inherit; text-underline-offset: 3px; text-decoration-thickness: 2px; }}
.controls {{ display: flex; align-items: center; gap: 14px; }}
.controls button {{ font: 700 17px/1 "Samantha Sans", system-ui, sans-serif; color: var(--ink); background: #fff; border: 3px solid var(--ink);
  border-radius: 12px; padding: 10px 18px; box-shadow: 3px 4px 0 var(--ink); cursor: pointer; white-space: nowrap; }}
.controls button:active {{ transform: translate(2px, 3px); box-shadow: 1px 1px 0 var(--ink); }}
.controls button:disabled {{ opacity: .35; cursor: default; }}
.controls button:focus-visible, a:focus-visible {{ outline: 3px solid #d3d6db; box-shadow: 0 0 0 6px #3a3d44; outline-offset: 3px; }}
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
  background: linear-gradient(90deg, rgba(17, 17, 17, .32), rgba(17, 17, 17, .08)); animation: shade .9s both; }}
@keyframes shade {{ 0%, 100% {{ opacity: 0; }} 46% {{ opacity: 1; }} }}
@media (prefers-reduced-motion: reduce) {{ .leaf, .stage {{ transition: none !important; }} .leaf.fwd, .leaf.rev, .leaf .face::before, .leaf .back::before {{ animation: none !important; }} .panel::before, .cover .hero span::before {{ animation: none; display: none; }} }}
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


BOOKS = {  # one entry per picture book: its words, its page, and its cover and back cover text
    "samantha": {
        "source": SOURCE, "out": OUT, "art": "robot", "tag": "The Turing Book", "heading": "Samantha, the Tiny Helper",
        "sub": "A picture book about the helper who lives in your computer.", "foot": "turing.jaybulb.com", "version": True,
        "title": "Samantha, the Tiny Helper: The Turing Book",
        "description": "A picture book about Samantha, the helper who lives in your computer.",
        "end": '<p><a href="../">Meet Samantha</a> and try her for free.</p>'
               '<p>Also a picture book: <a href="joshua-tree.html">Joshua Tree</a>.</p>'
               f'<p>Grown-ups: how she really works is in <a href="{DOCS}">the full docs</a>.</p>',
    },
    "joshua-tree": {
        "source": JT_SOURCE, "out": JT_OUT, "art": "toolbox", "tag": "A Picture Book", "heading": "Joshua Tree",
        "sub": "An operating system built from nothing, explained in plain words.", "foot": "joshuatree.heyitsmejosh.com",
        "version": False, "title": "Joshua Tree: A Picture Book",
        "description": "A picture book about Joshua Tree, an operating system built from nothing.",
        "end": f'<p><a href="{JT_SITE}">Try Joshua Tree</a> in a browser tab.</p>'
               f'<p>Grown-ups: the code and the full docs are on <a href="{JT_CODE}">GitHub</a>.</p>',
    },
}


def build(cfg):
    """One whole book as one page, from its BOOKS entry."""
    version = open(os.path.join(ROOT, "VERSION")).read().strip()
    book = pages(open(cfg["source"], encoding="utf-8").read())
    head_title, head_desc = html.escape(cfg["title"]), html.escape(cfg["description"])
    num = f'<span class="num">v{html.escape(version)}</span>' if cfg["version"] else ""
    foot_v = f'<span>v{html.escape(version)}</span>' if cfg["version"] else ""
    cover = leaf(f'<div class="band"><span class="tag">{html.escape(cfg["tag"])}</span><h1>{html.escape(cfg["heading"])}</h1>'
                 f'<p class="sub">{html.escape(cfg["sub"])}</p></div>'
                 f'<div class="hero"><span>{svg(cfg["art"])}</span></div>'
                 f'<div class="foot"><span>{html.escape(cfg["foot"])}</span>{foot_v}</div>', "cover")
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
               f'{cfg["end"]}{num}', "end words")
    arts = [None] + [None if art == "quote" else (art, PANELS[(k + 2) % len(PANELS)]) for k, (_, art, _) in enumerate(book)] + [("heart", "#ffffff")]
    sheets = [cover, *inner, end]
    for k in range(len(sheets) - 1):
        if arts[k + 1]:
            art, tint = arts[k + 1]
            sheets[k] = sheets[k].replace('<div class="back" aria-hidden="true"></div>',
                                          f'<div class="back" aria-hidden="true"><div class="spread" style="background:{tint}">{svg(art)}</div></div>', 1)
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{head_title}</title>
<meta name="description" content="{head_desc}">
<link rel="icon" href="../icon.svg" type="image/svg+xml"><style>{CSS}</style></head>
<body><main>
<div class="stage"><div class="book">{''.join(sheets)}</div></div>
<nav class="controls" aria-label="Turn the pages"><button id="prev" type="button" aria-label="Previous page">&#8249; Back</button>
<span class="count" id="count" aria-hidden="true"></span><button id="next" type="button" aria-label="Next page">Next &#8250;</button>
<button id="full" type="button" aria-pressed="false" hidden>Full screen</button></nav>
<p class="sr" id="live" aria-live="polite"></p>
</main><script src="book.js"></script></body></html>
"""


def demo():
    """Self-check: every page of every book has words, a known drawing and few enough words; each page builds small."""
    sizes = []
    for cfg in BOOKS.values():
        book = pages(open(cfg["source"], encoding="utf-8").read())
        assert 6 <= len(book) <= 16, len(book)
        for page in book:
            assert page[2], f"{page[0]}: no words"
            assert page[1] in ART or page[1] == "quote", f"{page[0]}: unknown art {page[1]}"
            assert words(page) <= MAX_WORDS, f"{page[0]}: {words(page)} words, keep a page to {MAX_WORDS} or fewer"
        built = build(cfg)
        assert "<script>" not in built, "web/_headers refuses inline scripts"
        assert "\u2014" not in built and built.count('class="leaf') == len(book) + 2
        assert len(built) < 60_000, f"the book is {len(built) // 1024} KB; it should stay small"
        sizes.append(f"{len(book)} pages, {len(built) // 1024} KB")
    assert pages("intro\n## A\nart: lock\n\none\n\ntwo") == [("A", "lock", ["one", "two"])]
    print(f"gen_book ok ({'; '.join(sizes)})")


if __name__ == "__main__":
    if "--check" in sys.argv:
        demo()
    else:
        os.makedirs(BOOK_DIR, exist_ok=True)
        for cfg in BOOKS.values():
            built = build(cfg)
            with open(cfg["out"], "w", encoding="utf-8") as f:
                f.write(built)
            print(f"wrote {os.path.relpath(cfg['out'], ROOT)} ({len(built) // 1024} KB)")
        with open(os.path.join(BOOK_DIR, "book.js"), "w", encoding="utf-8") as f:
            f.write(JS.lstrip())  # a file of its own, shared by both books: web/_headers refuses inline scripts
