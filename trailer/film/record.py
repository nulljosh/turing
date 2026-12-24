"""Record her using a real website for the trailer: a picture before and after every step, and where she pointed.

Her own Chrome, headless, 1280x720 at 3x, light. Banners that a person would fold away are folded with the site's own button.
Pictures and a NAME.json (request, answer, steps) land in the folder you name. Reading only: every step is still hers.

Run: python3 trailer/film/record.py OUT_FOLDER NAME "open wikipedia, search for alan turing and tell me when he was born"
"""
import json
import os
import sys
import tempfile
import time

os.environ.update(SAMANTHA_BROWSER_HEADLESS="1", SAMANTHA_BROWSER_DIR=tempfile.mkdtemp())
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(REPO, "app"))
import browser  # noqa: E402
import tools  # noqa: E402,F401
import tools_navigate as nav  # noqa: E402

# press the site's own "minimise", "maybe later", "collapse" or "close" button, if it shows one
FOLD = """(()=>{const b=[...document.querySelectorAll('button,a,[role=button],.frb-toggle,[class*=close],[class*=minimi]')].filter(e=>e.checkVisibility()&&/^(minimi[sz]e|maybe later|close|collapse)/i.test((e.innerText||e.getAttribute('aria-label')||e.title||'').trim()))[0];
 if(b){b.click();return b.innerText||b.title||b.ariaLabel} const e=document.elementFromPoint(1235,101); if(/wikipedia/.test(location.host)&&e&&innerWidth-300<e.getBoundingClientRect().left+60){e.click();return 'arrow'} return ''})()"""


def main(out, name, ask):
    """Run one request and write its pictures."""
    os.makedirs(out, exist_ok=True)
    shots, begun, kind = [], time.time(), browser.Browser
    old = {n: getattr(kind, n) for n in ("__init__", "click", "fill", "goto")}

    def snap(b, what, at=None, note=""):
        """One picture and what it shows."""
        file = f"{name}-{len(shots):02d}.png"
        b.picture(os.path.join(out, file))
        shots.append({"file": file, "kind": what, "at": at, "note": note, "t": round(time.time() - begun, 1)})

    def spot(b, item):
        """Where on the 1280x720 page she is about to press."""
        got = b.js(browser._SPOT % item["i"])
        return [got["x"], got["y"]] if got else None

    def start(b):
        """A sharp light page."""
        old["__init__"](b)
        b.call("Emulation.setDeviceMetricsOverride", width=1280, height=720, deviceScaleFactor=3, mobile=False)
        b.call("Emulation.setEmulatedMedia", features=[{"name": "prefers-color-scheme", "value": "light"}])

    def click(b, item):
        """Picture, then press."""
        snap(b, "click", spot(b, item), item.get("name", ""))
        return old["click"](b, item)

    def fill(b, item, text):
        """Picture, type, picture."""
        at = spot(b, item)
        snap(b, "field", at)
        said = old["fill"](b, item, text)
        snap(b, "fill", at, text)
        return said

    def goto(b, url):
        """Open, fold a banner, picture."""
        said = old["goto"](b, url)
        time.sleep(1.2)
        b.js(FOLD)
        time.sleep(.9)
        snap(b, "page", None, url)
        return said

    kind.__init__, kind.click, kind.fill, kind.goto = start, click, fill, goto
    said = nav.route(ask, log=print, confirm=lambda *_: True)
    b = nav._live["hands"].b
    b.js(FOLD)
    time.sleep(.5)
    snap(b, "end", None, said)
    b.quit()
    with open(os.path.join(out, name + ".json"), "w") as f:
        json.dump({"ask": ask, "said": said, "shots": shots}, f, indent=1)
    print(said)


if __name__ == "__main__":
    main(*sys.argv[1:4])
