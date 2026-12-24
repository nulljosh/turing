#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["playwright"]
# ///
"""Renders the trailer: film.js drawn frame by frame in headless Chrome, two at a time, then ffmpeg with score.py's music.

Run: trailer/film/render.py out.mp4 music.m4a            the whole film (about two minutes)
     trailer/film/render.py --stills folder 1.5 12 30     single frames, to look at
     trailer/film/render.py --loop web/reel/hero-loop.mp4 music.m4a     the hero's loop: her screen with no words on it"""
import base64
import concurrent.futures
import functools
import http.server
import os
import subprocess
import sys
import tempfile
import threading

from playwright.sync_api import sync_playwright

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
FPS, WORKERS = 30, 2
LOOP = ((10, 30), (34, 38))  # the seconds of the film where her screen fills the frame; web/hero.js CUES follow this cut


class Quiet(http.server.SimpleHTTPRequestHandler):
    """The repo over http, without a log line per file."""

    def log_message(self, *_):
        """Say nothing."""


def frames(port, times, use, query=""):
    """Draw each moment and hand its JPEG bytes to use(moment, bytes)."""
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel="chrome")
        page = browser.new_page()
        page.goto(f"http://127.0.0.1:{port}/trailer/film/index.html{query}")
        seconds = page.evaluate("ready")
        for t in times(seconds):
            use(t, base64.b64decode(page.evaluate("t => frame(t)", t)))
        browser.close()
    return seconds


def part(port, n, path, loop=False):
    """One worker's stretch of the film, or of the loop, as a silent video."""
    ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "mjpeg", "-framerate", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)

    def mine(seconds):
        """This worker's moments."""
        every = [i / FPS for a, b in (LOOP if loop else ((0, seconds),)) for i in range(round(a * FPS), round(b * FPS))]
        return every[len(every) * n // WORKERS:len(every) * (n + 1) // WORKERS]
    frames(port, mine, lambda t, jpg: ff.stdin.write(jpg), "?bare" if loop else "")
    ff.stdin.close()
    ff.wait()


def main():
    """Serve the repo and render."""
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=REPO))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    if sys.argv[1] == "--stills":
        def save(t, jpg):
            """One still."""
            with open(os.path.join(sys.argv[2], f"{t:06.2f}.jpg"), "wb") as f:
                f.write(jpg)
        frames(server.server_port, lambda s: [float(a) for a in sys.argv[3:]], save)
        return
    loop = sys.argv[1] == "--loop"
    out, music = sys.argv[2:4] if loop else sys.argv[1:3]
    with tempfile.TemporaryDirectory() as tmp:
        parts = [os.path.join(tmp, f"{n}.mp4") for n in range(WORKERS)]
        with concurrent.futures.ThreadPoolExecutor(WORKERS) as pool:
            list(pool.map(lambda n: part(server.server_port, n, parts[n], loop), range(WORKERS)))
        with open(os.path.join(tmp, "list.txt"), "w", encoding="utf-8") as f:
            f.writelines(f"file '{p}'\n" for p in parts)
        cut = ";".join(f"[1:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=in:d=0.05,afade=out:st={b - a - 0.05}:d=0.05[a{i}]" for i, (a, b) in enumerate(LOOP))
        size = ["-filter_complex", f"[0:v]scale=1280:720:flags=lanczos[v];{cut};{''.join(f'[a{i}]' for i in range(len(LOOP)))}concat=n={len(LOOP)}:v=0:a=1[a]", "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "96k",
                "-maxrate", "900k", "-bufsize", "2M"] if loop else ["-c:a", "copy", "-maxrate", "6M", "-bufsize", "12M"]
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f.name, "-i", music, *size, "-c:v", "libx264", "-preset", "medium", "-crf", "27" if loop else "23",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-shortest", out], check=True)
    print("wrote", out)


if __name__ == "__main__":
    main()
