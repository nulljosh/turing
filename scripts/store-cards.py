# /// script
# dependencies = ["pillow"]
# ///
"""The Mac App Store pictures: each real window from scripts/store-shots.sh, untouched, in the middle of a plain 1280 by 800 page.

    uv run --script scripts/store-cards.py <shots folder> <out folder>
"""
import sys
from pathlib import Path

from PIL import Image

SHOTS = [("chat-light", 0xF1F1F4), ("home-light", 0xF1F1F4), ("chat-dark", 0x2A2A2E), ("home-dark", 0x2A2A2E)]  # the greys of ios/App/Theme.swift


def card(window: Image.Image, back: int) -> Image.Image:
    """The window in the middle of a plain page of that grey, shrunk only if it would not fit."""
    page = Image.new("RGB", (1280, 800), ((back >> 16) & 255, (back >> 8) & 255, back & 255))
    w = window.convert("RGBA")
    if w.width > 1200 or w.height > 760:  # a sharp screen gives twice the pixels
        k = min(1200 / w.width, 760 / w.height)
        w = w.resize((round(w.width * k), round(w.height * k)), Image.LANCZOS)
    page.paste(w, ((1280 - w.width) // 2, (800 - w.height) // 2), w)
    return page


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    for n, (name, back) in enumerate(SHOTS, 1):
        card(Image.open(src / f"{name}.png"), back).save(out / f"mac-{n}-{name}.png")
        print(f"mac-{n}-{name}.png")
