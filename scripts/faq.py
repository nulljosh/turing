"""docs/FAQ.md is the one FAQ. This writes the three copies the website and the phones read, so none of them can go stale
(web/faq.json said "MIT" for three months after the license changed):
    web/faq.json        every question and answer, for her chat on the page
    web/samantha.js     what she says about herself, between the ABOUT marks: the site, the iPhone and the Android app
    web/index.html      the questions in ON_PAGE, between the faq marks

Run: python3 scripts/faq.py, or --check to fail when a copy is behind (tests/test_about_her.py does)."""
import html
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import about_her  # noqa: E402
import ask_faq  # noqa: E402

ON_PAGE = ["Are you private?", "Are you free?", "Do you work offline?", "Are you listening to me?", "Can you break my stuff?", "Do you learn from what I say?",
           "Are you as smart as ChatGPT or Claude?", "What do you run on?"]


def marked(text, start, end, inside):
    """text with everything between the two marks replaced."""
    a, b = text.index(start) + len(start), text.index(end)
    return text[:a] + inside + text[b:]


def shown(answer):
    """An answer as the page prints it."""
    return re.sub(r"`([^`]+)`", r"<code>\1</code>", html.escape(answer, quote=False))


def copies():
    """{path: what it should hold}."""
    about = {q: (ways, answer) for q, ways, answer in about_her.entries()}
    out = {"web/faq.json": json.dumps([{"q": q, "a": a.replace("`", "")} for q, a in ask_faq.load_faq()], indent=1, ensure_ascii=False) + "\n"}
    rows = []
    for q, (ways, answer) in about.items():
        keys = sorted({about_her.key(w) for w in (q, *ways)})
        rows.append("    " + json.dumps([answer, keys], ensure_ascii=False))
    with open(os.path.join(ROOT, "web/samantha.js"), encoding="utf-8") as f:
        out["web/samantha.js"] = marked(f.read(), "// ABOUT: written by scripts/faq.py from docs/FAQ.md\n", "  // END ABOUT", "  var ABOUT = [\n" + ",\n".join(rows) + "\n  ];\n"
                                        f"  var SAME = {json.dumps(about_her.SAME)};\n  var FILLER = {json.dumps(sorted(about_her.FILLER))}, ASKS = {json.dumps(sorted(about_her.ASKS))};\n")
    page = "".join(f'\n            <details class="more"><summary>{html.escape(q, quote=False)}</summary><p>{shown(about[q][1])}</p>'
                   f'<button type="button" class="say" data-say="{html.escape(q)}">Ask her this</button></details>' for q in ON_PAGE)
    with open(os.path.join(ROOT, "web/index.html"), encoding="utf-8") as f:
        out["web/index.html"] = marked(f.read(), "<!-- faq: scripts/faq.py -->", "<!-- /faq -->", page + "\n            ")
    return out


def main():
    """Write the copies, or with --check name the ones that are behind."""
    behind = []
    for path, want in copies().items():
        with open(os.path.join(ROOT, path), encoding="utf-8") as f:
            if f.read() == want:
                continue
        behind.append(path)
        if "--check" not in sys.argv:
            with open(os.path.join(ROOT, path), "w", encoding="utf-8") as f:
                f.write(want)
    print(("behind docs/FAQ.md, run python3 scripts/faq.py: " if "--check" in sys.argv else "wrote ") + ", ".join(behind) if behind else "the FAQ copies are up to date")
    return 1 if behind and "--check" in sys.argv else 0


if __name__ == "__main__":
    sys.exit(main())
