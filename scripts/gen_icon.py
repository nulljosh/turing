#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["pillow", "playwright"]
# ///
"""Cuts every size of the icon, a Turing machine reading its tape, from two masters: the full-bleed picture in
gui/Samantha.icon/Assets/tile.png (brand/icon/, drawn in 3D) and the flat mark in web/logo.svg for the smallest sizes.

Run: scripts/gen_icon.py             cut every file from the masters
     scripts/gen_icon.py --render    draw the 3D master again first (about a minute, needs Chrome and a network)
"""
import functools
import http.server
import os
import sys
import threading

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MASTER = "gui/Samantha.icon/Assets/tile.png"


class Quiet(http.server.SimpleHTTPRequestHandler):
    """The repo over http, without a log line per file."""

    def log_message(self, *_):
        """Say nothing."""


def path(name):
    """A file in the repo."""
    return os.path.join(REPO, name)


def tile(size, inset=0.0, drop=0.0):
    """The master on a rounded tile, transparent outside it. inset is the margin a Mac icon keeps around itself."""
    big, edge = size * 4, round(size * 4 * inset)
    side = big - 2 * edge
    mask = Image.new("L", (side, side), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, side - 1, side - 1), radius=round(side * .225), fill=255)
    out = Image.new("RGBA", (big, big), (0, 0, 0, 0))
    out.paste(Image.open(path(MASTER)).convert("RGB").resize((side, side), Image.LANCZOS), (edge, edge + round(big * drop)), mask)
    return out.resize((size, size), Image.LANCZOS)


def flat(browser, size, name):
    """web/logo.svg as a picture, for sizes where the 3D one turns to mush."""
    page = browser.new_page(viewport={"width": size, "height": size})
    with open(path("web/logo.svg"), encoding="utf-8") as f:
        page.set_content(f"<style>*{{margin:0}}svg{{display:block;width:{size}px;height:{size}px}}</style>" + f.read())
    page.screenshot(path=path(name), omit_background=True)
    page.close()


def render(browser):
    """Draw the 3D master."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=path("brand/icon")))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    page = browser.new_page(viewport={"width": 1024, "height": 1024})
    page.goto(f"http://127.0.0.1:{server.server_port}/index.html?s=1024&n=40")
    page.wait_for_function("window.done", timeout=75000)
    page.screenshot(path=path(MASTER))
    server.shutdown()


def main():
    """Cut the lot."""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome", args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
        if "--render" in sys.argv:
            render(browser)
        flat(browser, 32, "web/favicon-32.png")
        browser.close()
    full = Image.open(path(MASTER)).convert("RGB")
    full.save(path(MASTER), optimize=True)
    for name, size in (("web/apple-touch-icon.png", 180), ("web/icon-512-maskable.png", 512)):
        full.resize((size, size), Image.LANCZOS).save(path(name), optimize=True)
    for name, size in (("web/samantha-logo.png", 1024), ("ios/App/mark.png", 384)):
        tile(size).save(path(name), optimize=True)
    for name, size in (("brand/icon-1024.png", 1024), ("web/icon-512.png", 512), ("web/icon-192.png", 192)):
        tile(size, .08, .01).save(path(name), optimize=True)
    print("cut every size of the icon")


if __name__ == "__main__":
    main()
