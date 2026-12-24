#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["pillow", "numpy"]
# ///
"""Films her coding terminal: a real `samantha code` session, then the program she wrote, running. Nothing is drawn by hand.

A pseudo-terminal keeps every byte and when it came. The film is those bytes drawn again: half blocks as exact pixels,
letters in Menlo, on the site's navy. The session is shown fast, with her thinking time cut; the program plays at the
speed it ran. web/reel/code holds the clips, the hero loop opens with them (render.py --code) and docs/BUILT.md says
what was asked and how long each took.

Run: trailer/film/terminal.py ask OUT.json FOLDER REQUESTS.txt     one session; a blank line between requests
     trailer/film/terminal.py run OUT.json FOLDER SECONDS program [arguments]
     trailer/film/terminal.py shots RUN.json OUT.png [second ...]     four moments on one sheet, to look at
     trailer/film/terminal.py clip OUT.mp4 RUN.json START SECONDS SESSION.json [SESSION.json ...]
     trailer/film/terminal.py took SESSION.json [SESSION.json ...]     requests, and seconds from asking to done"""
import fcntl
import itertools
import json
import os
import pty
import re
import select
import struct
import subprocess
import sys
import termios
import time

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
COLS, ROWS = 160, 45          # the terminal she works in: 160 by 90 pixels in half blocks
W, H, FPS = 1280, 720, 30     # the film, the same as the hero loop
BG, FG = (0, 26, 53), (226, 236, 246)
BASE = [(0, 26, 53), (244, 122, 106), (104, 220, 130), (248, 208, 60), (86, 163, 232), (200, 120, 200), (104, 220, 210), (226, 236, 246)]
TOKEN = re.compile(r"\x1b\[([0-9;?]*)([A-Za-z])|\x1b\][^\x07]*\x07|\x1b.|([^\x1b\r\n\b\t]+)|(.)", re.S)
WAIT = re.compile(r"\r[^\r\n]{0,40}?(?:ultra)?thinking[^\r\n]{0,24}?\d+s[^\r\n]{0,6}|\r\x1b\[K")
PLAIN = re.compile(rb"\x1b\[[0-9;?]*[A-Za-z]|\r")


def record(out, folder, seconds, command, requests=()):
    """Run command in folder inside a terminal of COLS by ROWS and keep what it printed, with times, in out. With
    requests, it is her coding terminal: each is typed at her prompt, every question gets a y, and it leaves at the end."""
    pid, fd = pty.fork()
    if pid == 0:
        time.sleep(0.2)
        os.chdir(folder)
        os.execvpe(command[0], command, dict(os.environ, TERM="xterm-256color", COLORTERM="truecolor", COLUMNS=str(COLS), LINES=str(ROWS)))
    fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", ROWS, COLS, 0, 0))
    events, seen, began, sent, bye, last = [], b"", time.time(), 0, None, time.time()
    while time.time() - began < seconds:
        if select.select([fd], [], [], 0.1)[0]:
            try:
                got = os.read(fd, 1 << 20)
            except OSError:
                break
            if not got:
                break
            events.append([round(time.time() - began, 3), got.decode("latin-1")])
            seen, last = (seen + got)[-8000:], time.time()
        if not requests or time.time() - last < 0.4:
            continue
        text = PLAIN.sub(b"", seen[-6000:])
        if text.endswith(b"> ") and sent < len(requests):
            events.append([round(time.time() - began, 3), None])   # a request starts here
            os.write(fd, requests[sent].encode() + b"\r")
            sent, last, seen = sent + 1, time.time(), b""
        elif re.search(rb"y yes  n no[^\n]* $", text):
            os.write(fd, b"y")
            last = time.time()
        elif sent == len(requests) and text.endswith(b"> ") and b"tokens in" in text and not bye:
            os.write(fd, b"/exit\r")
            bye = time.time()
        if bye and time.time() - bye > 1:
            break
    try:
        os.kill(pid, 15)
    except OSError:
        pass
    with open(out, "w") as f:
        json.dump({"cols": COLS, "rows": ROWS, "events": events}, f)
    print(f"{time.time() - began:.0f} s, {sent} requests")


def colour(n):
    """One of the terminal's 256 numbered colours as red, green, blue."""
    if n < 16:
        return BASE[n % 8]
    if n > 231:
        return ((n - 232) * 10 + 8,) * 3
    n -= 16
    return tuple(0 if v == 0 else 55 + v * 40 for v in (n // 36, n // 6 % 6, n % 6))


class Screen:
    """Just enough of a terminal to draw what was recorded: text, colour, cursor moves, clearing and scrolling."""

    def __init__(self, cols, rows, clip=False):
        """An empty screen. clip cuts long lines off at the edge where a terminal would wrap them."""
        import numpy
        self.cols, self.rows, self.clip, self.x, self.y, self.held = cols, rows, clip, 0, 0, b""
        self.pen = [FG, None, False, False]   # letters, background, swapped, dim
        self.text = [[" "] * cols for _ in range(rows)]
        self.fg = numpy.full((rows, cols, 3), FG, numpy.uint8)
        self.bg = numpy.full((rows, cols, 3), BG, numpy.uint8)

    def down(self):
        """The next line, scrolling at the bottom."""
        if self.y < self.rows - 1:
            self.y += 1
            return
        self.text = self.text[1:] + [[" "] * self.cols]
        self.fg[:-1], self.bg[:-1] = self.fg[1:].copy(), self.bg[1:].copy()
        self.fg[-1], self.bg[-1] = FG, BG

    def feed(self, raw):
        """Take the next bytes. Half an escape or half a letter at the end waits for the rest."""
        raw, self.held = self.held + raw, b""
        at = raw.rfind(b"\x1b")
        if at >= 0 and len(raw) - at < 80 and not re.match(rb"\x1b(\[[0-9;?]*[A-Za-z]|\][^\x07]*\x07|[^\[\]])", raw[at:]):
            raw, self.held = raw[:at], raw[at:]
        for back in range(1, 4):
            if len(raw) >= back and raw[-back] >= 0xC0:
                if back < (2 if raw[-back] < 0xE0 else 3 if raw[-back] < 0xF0 else 4):
                    raw, self.held = raw[:-back], raw[-back:] + self.held
                break
        for m in TOKEN.finditer(raw.decode("utf-8", "replace")):
            if m[2]:
                self.control(m[1], m[2])
            elif m[3]:
                self.write(m[3])
            elif m[4] == "\n":
                self.down()
            elif m[4] == "\r":
                self.x = 0
            elif m[4] == "\b":
                self.x = max(0, self.x - 1)
            elif m[4] == "\t":
                self.x = min(self.cols - 1, (self.x // 8 + 1) * 8)

    def write(self, letters):
        """Letters at the cursor, in the pen's colours."""
        fg, bg, swapped, dim = self.pen
        fg, bg = tuple((2 * a + 3 * b) // 5 for a, b in zip(fg, BG)) if dim and fg == FG else fg, bg or BG
        if swapped:
            fg, bg = bg, fg
        for letter in letters:
            if self.x >= self.cols:
                if self.clip:
                    continue
                self.x = 0
                self.down()
            self.text[self.y][self.x], self.fg[self.y, self.x], self.bg[self.y, self.x] = letter, fg, bg
            self.x += 1

    def control(self, numbers, kind):
        """One escape sequence: where the cursor goes, what is cleared, which colours come next."""
        if numbers.startswith("?"):
            return
        n = [int(v or 0) for v in numbers.split(";")] if numbers else []
        one = n[0] if n and n[0] else 1
        if kind in "Hf":
            self.y, self.x = min(self.rows, max(1, n[0] if n else 1)) - 1, min(self.cols, max(1, n[1] if len(n) > 1 else 1)) - 1
        elif kind in "ABCD":
            self.y = max(0, self.y - one) if kind == "A" else min(self.rows - 1, self.y + one) if kind == "B" else self.y
            self.x = min(self.cols - 1, self.x + one) if kind == "C" else max(0, self.x - one) if kind == "D" else self.x
        elif kind == "G":
            self.x = min(self.cols, one) - 1
        elif kind in "JK":
            whole = bool(n) and n[0] >= 2
            first, start, end = (0, 0, self.rows) if kind == "J" and whole else (self.y, 0 if whole else self.x, self.rows if kind == "J" else self.y + 1)
            for row in range(first, end):
                x = start if row == first else 0
                self.text[row][x:], self.bg[row, x:] = [" "] * (self.cols - x), self.pen[1] or BG
        elif kind == "m":
            self.colours(n or [0])

    def colours(self, n):
        """The numbers of an m sequence, in order."""
        i = 0
        while i < len(n):
            v = n[i]
            if v == 0:
                self.pen = [FG, None, False, False]
            elif v in (2, 22):
                self.pen[3] = v == 2
            elif v in (7, 27):
                self.pen[2] = v == 7
            elif v in (38, 48) and i + 4 < len(n) and n[i + 1] == 2:
                self.pen[v == 48] = tuple(min(255, c) for c in n[i + 2:i + 5])
                i += 4
            elif v in (38, 48) and i + 2 < len(n) and n[i + 1] == 5:
                self.pen[v == 48] = colour(n[i + 2])
                i += 2
            elif 30 <= v < 38 or 90 <= v < 98:
                self.pen[0] = BASE[v % 10]
            elif 40 <= v < 48 or 100 <= v < 108:
                self.pen[1] = BASE[v % 10]
            elif v in (39, 49):
                self.pen[v == 49] = FG if v == 39 else None
            i += 1

    def picture(self, font, edge=0):
        """The screen as a frame of the film."""
        import numpy
        from PIL import Image, ImageDraw
        wide, tall = (W - 2 * edge) // self.cols, (H - 2 * edge) // self.rows // 2 * 2
        top, bottom, letters = self.bg.copy(), self.bg.copy(), []
        for y, row in enumerate(self.text):
            for x, letter in enumerate(row):
                if letter in "▀█":
                    top[y, x] = self.fg[y, x]
                if letter in "▄█":
                    bottom[y, x] = self.fg[y, x]
                if letter not in " ▀▄█":
                    letters.append((x, y, letter))
        pixels = numpy.empty((self.rows * 2, self.cols, 3), numpy.uint8)
        pixels[0::2], pixels[1::2] = top, bottom
        pixels = numpy.repeat(numpy.repeat(pixels, tall // 2, 0), wide, 1)
        frame = numpy.empty((H, W, 3), numpy.uint8)
        frame[:] = BG
        left, up = (W - pixels.shape[1]) // 2, (H - pixels.shape[0]) // 2
        frame[up:up + pixels.shape[0], left:left + pixels.shape[1]] = pixels
        image = Image.fromarray(frame)
        pen = ImageDraw.Draw(image)
        for x, y, letter in letters:
            pen.text((left + x * wide, up + y * tall), letter, fill=tuple(int(v) for v in self.fg[y, x]), font=font)
        return image


def menlo(size):
    """The terminal's typeface at a size."""
    from PIL import ImageFont
    return ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", size)


def asked(path):
    """A session's events, and where each request starts."""
    with open(path) as f:
        events = json.load(f)["events"]
    return events, [i for i, e in enumerate(events) if e[1] is None]


def session(paths, seconds):
    """Her sessions as frames: everything the terminal showed after each request, at an even pace, the waiting cut."""
    lines = []
    for path in paths:
        events, starts = asked(path)
        raw = b"".join(e[1].encode("latin-1") for e in events[starts[0] + 1:] if e[1]).decode("utf-8", "replace")
        lines += WAIT.sub("", raw).split("/exit")[0].split("\n")[1:]
    screen, font, frames, done = Screen(64, 18, clip=True), menlo(30), max(1, int(FPS * seconds)), 0
    for k in range(1, frames + 1):
        upto = round(len(lines) * k / frames)
        screen.feed("".join(line.rstrip("\r") + "\r\n" for line in lines[done:upto]).encode())
        done = upto
        yield screen.picture(font, 24)


def program(path, start, seconds, fps=FPS):
    """The program's own screen as frames, at the speed it ran. It reads from half a second early, so a whole frame of
    the program is on the screen by start."""
    with open(path) as f:
        take = json.load(f)
    events, screen, font = take["events"], Screen(take["cols"], take["rows"]), menlo(13)
    zero = events[0][0] if events else 0
    at = next((k for k, e in enumerate(events) if e[0] - zero >= start - 0.5), len(events))
    for k in range(int(fps * seconds)):
        while at < len(events) and events[at][0] - zero <= start + k / fps:
            screen.feed(events[at][1].encode("latin-1"))
            at += 1
        yield screen.picture(font)


def main():
    """One of the five jobs in the docstring."""
    job, a = sys.argv[1], sys.argv[2:]
    if job == "ask":
        with open(a[2]) as f:
            requests = [" ".join(p.split()) for p in f.read().split("\n\n") if p.strip()]
        record(a[0], a[1], float(os.environ.get("LIMIT", 600)), [sys.executable, os.path.join(REPO, "app", "code_tui.py"), a[1]], requests)
    elif job == "run":
        record(a[0], a[1], float(a[2]), a[3:])
    elif job == "shots":
        from PIL import Image
        with open(a[0]) as f:
            events = json.load(f)["events"]
        end, sheet = events[-1][0] - events[0][0], Image.new("RGB", (W, H))
        for j, second in enumerate([float(x) for x in a[2:6]] or [end * q for q in (0.12, 0.4, 0.68, 0.97)]):
            sheet.paste(next(program(a[0], second, 1, 1)).resize((W // 2, H // 2), Image.LANCZOS), (j % 2 * W // 2, j // 2 * H // 2))
        sheet.save(a[1])
        print(f"{end:.1f} s, {len(events)} writes, {sum(len(e[1]) for e in events) / 1e6:.1f} MB")
    elif job == "clip":
        ffmpeg = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "slow",
                                   "-crf", os.environ.get("CRF", "24"), "-pix_fmt", "yuv420p", "-threads", "2", "-movflags", "+faststart", a[0]], stdin=subprocess.PIPE)
        for image in itertools.chain(session(a[4:], float(os.environ.get("SESSION", 1.2))), program(a[1], float(a[2]), float(a[3]))):
            ffmpeg.stdin.write(image.tobytes())
        ffmpeg.stdin.close()
        sys.exit(ffmpeg.wait())
    elif job == "took":
        requests, seconds = 0, 0.0
        for path in a:
            events, starts = asked(path)
            requests, seconds = requests + len(starts), seconds + events[-1][0] - events[starts[0]][0]
        print(f"{requests} requests, {seconds:.0f} s")


if __name__ == "__main__":
    main()
