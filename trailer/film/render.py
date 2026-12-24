#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["playwright"]
# ///
"""Renders the trailer: film.js drawn frame by frame in headless Chrome, two at a time, then ffmpeg with score.py's music.

Run: trailer/film/render.py out.mp4 music.m4a            the whole film (about two minutes)
     trailer/film/render.py --stills folder 1.5 12 30     single frames, to look at
     trailer/film/render.py --loop web/reel/hero-loop.mp4 music.m4a     the hero's loop: her screen with no words on it
     trailer/film/render.py --code web/reel/hero-loop.mp4               put the programs she built back in front of a loop

The loop opens with the recordings in web/reel/code (trailer/film/terminal.py makes them), in name order, then the cut from
the trailer. web/hero.js CUES has a line for each."""
import base64
import glob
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
LOOP = ((10, 30), (34, 44), (53, 59))  # the seconds of the film where her screen fills the frame; web/hero.js CUES follow this cut
OPEN = 5  # seconds of each program at the start of the loop: her session, then the program running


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


def programs():
    """A second of each program she built, as fifteen small frames for film.js (frames/, kept out of git). Four film
    pixels to one of the program's, so they stay sharp. It starts two seconds in, after her session."""
    box = os.path.join(REPO, "trailer", "film", "frames")
    os.makedirs(box, exist_ok=True)
    for clip in sorted(glob.glob(os.path.join(REPO, "web", "reel", "code", "*.mp4"))):
        name = os.path.splitext(os.path.basename(clip))[0]
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", "2.5", "-i", clip, "-vf", "fps=15,scale=640:360:flags=area", "-frames:v", "15", "-start_number", "0", "-q:v", "2", os.path.join(box, name + "-%d.jpg")], check=True)


def with_code(loop):
    """Put the recordings of programs she built in front of the trailer's cut, in place. The cut is the loop's last
    sum(LOOP) seconds, so doing this twice changes nothing."""
    clips, cut = sorted(glob.glob(os.path.join(REPO, "web", "reel", "code", "*.mp4"))), sum(b - a for a, b in LOOP)
    if not clips:
        return
    with tempfile.TemporaryDirectory() as tmp:
        tail = os.path.join(tmp, "tail.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", f"-{cut}", "-i", loop, "-c", "copy", tail], check=True)
        ins = [x for c in clips for x in ("-t", str(OPEN), "-i", c)] + ["-i", tail]
        n = len(clips) + 1
        video = "".join(f"[{i}:v]scale=1280:720,fps={FPS},setsar=1[v{i}];" for i in range(n)) + "".join(f"[v{i}]" for i in range(n)) + f"concat=n={n}:v=1:a=0[v]"
        quiet = OPEN * len(clips)
        sound = f"anullsrc=r=48000:cl=stereo,atrim=0:{quiet}[q];[{n - 1}:a]aresample=48000[t];[q][t]concat=n=2:v=0:a=1[a]"
        out = os.path.join(tmp, "out.mp4")
        subprocess.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", f"{video};{sound}", "-map", "[v]", "-map", "[a]", "-c:a", "aac", "-b:a", "96k", "-c:v", "libx264", "-preset", "medium",
                        "-crf", "27", "-maxrate", "1200k", "-bufsize", "2400k", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out], check=True)
        os.replace(out, loop)
    print("the loop opens with", ", ".join(os.path.basename(c) for c in clips))


def main():
    """Serve the repo and render."""
    if sys.argv[1] == "--code":
        return with_code(sys.argv[2])
    programs()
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
    if loop:
        with_code(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
