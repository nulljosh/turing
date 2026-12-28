"""Her hands on the screen: click the words you name, type, press a key. She finds what to click the way you would,
by reading the screen (macOS Vision OCR with positions, ocr.swift --boxes), and clicks with cliclick. Every one of
these is a write, so the harness shows the step and asks before it happens, and SAMANTHA_HEADLESS only describes it.

Needs cliclick (brew install cliclick), and Screen Recording plus Accessibility allowed for the terminal (macOS asks).
"""
import os
import re
import shutil
import subprocess
import tempfile

from mac_helper import mac_helper  # noqa: E402

KEYS = {"return": "return", "enter": "enter", "tab": "tab", "escape": "esc", "esc": "esc", "space": "space",
        "delete": "delete", "backspace": "delete", "up": "arrow-up", "down": "arrow-down", "left": "arrow-left",
        "right": "arrow-right", "page up": "page-up", "page down": "page-down", "home": "home", "end": "end"}
TYPE_LIMIT = 500  # characters per type_text, a paste-sized step, never a novel


def _headless():
    """True when nothing visible may happen (evals, tests)."""
    return os.environ.get("SAMANTHA_HEADLESS") == "1"


def _run(argv, timeout=60):
    """Run a command and return what it printed, errors last, or "" when it could not run or is missing."""
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        return done.stdout + done.stderr
    except (OSError, subprocess.SubprocessError):
        return ""


def _hands(action, did, timeout=10, wait=0, after=()):
    """Send one action to cliclick and return did, or what to allow when macOS is blocking it. cliclick only warns
    about that ("Accessibility privileges not enabled") and carries on, so without this she would claim a click."""
    cmd = ["cliclick", *(["-w", str(wait)] if wait else []), action, *after]  # -w: a pause after each keystroke, or a busy Mac drops the first ones
    if "accessibility privileges" in _run(cmd, timeout=timeout).lower():
        return "I could not do that. Accessibility needs to be allowed for this terminal in System Settings."
    return did


def screen_boxes():
    """Every line of text on the main screen as (text, x, y) with x, y the line's center in screen points,
    top to bottom. [] when the screen cannot be read."""
    fd, shot = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        _run(["screencapture", "-x", "-m", "-t", "png", shot], timeout=15)
        out = _run([*mac_helper("ocr"), "--boxes", shot], timeout=90)
    finally:
        os.unlink(shot)
    return parse_boxes(out)


def parse_boxes(out):
    """ocr.swift --boxes output into [(text, x, y)] centers in points. Lines that do not parse are skipped."""
    lines = out.splitlines()
    if not lines or not lines[0].startswith("SCREEN\t"):
        return []
    try:
        width, height = (float(v) for v in lines[0].split("\t")[1:3])
    except ValueError:
        return []
    boxes = []
    for line in lines[1:]:
        parts = line.split("\t", 4)
        try:
            x, y, w, h = (float(v) for v in parts[:4])
        except ValueError:
            continue
        if len(parts) == 5 and parts[4].strip():
            boxes.append((parts[4].strip(), round((x + w / 2) * width), round((y + h / 2) * height)))
    return boxes


def ax_boxes():
    """Every labeled element in the frontmost app from the accessibility tree, as (label, x, y) centers in points.
    Finds buttons that show an icon and no words. [] when Accessibility is not allowed or nothing is labeled."""
    return parse_ax(_run(mac_helper("ax"), timeout=60))


def parse_ax(out):
    """ax.swift output into [(label, x, y)], first of each label and spot only. Lines that do not parse are skipped."""
    lines = out.splitlines()
    if not lines or lines[0] != "AX":
        return []
    boxes, seen = [], set()
    for line in lines[1:]:
        parts = line.split("\t", 3)
        if len(parts) < 4 or not parts[3].strip():
            continue
        try:
            box = (parts[3].strip(), int(parts[0]), int(parts[1]))
        except ValueError:
            continue
        if box not in seen:
            seen.add(box)
            boxes.append(box)
    return boxes


MISREAD = {frozenset(p) for p in ("ft", "yv", "po", "il")}  # letters the screen reader swaps in small text


def _almost(want, line):
    """True when line holds want apart from a letter or two the screen reader swaps ("trom" for "from")."""
    for i in range(len(line) - len(want) + 1):
        wrong = [frozenset(p) for p in zip(want, line[i:i + len(want)]) if p[0] != p[1]]
        if len(wrong) <= 2 and MISREAD.issuperset(wrong):
            return True
    return False


def find(target, boxes):
    """The best line for a target: an exact match first, then the shortest line that contains it. None if absent."""
    want = target.strip().lower()
    exact = [b for b in boxes if b[0].lower().strip(" .:") == want]
    if exact:
        return exact[0]
    holding = sorted((b for b in boxes if want in b[0].lower()), key=lambda b: len(b[0]))
    if not holding and len(want) >= 10:  # long enough that a near reading cannot be some other button
        holding = sorted((b for b in boxes if _almost(want, b[0].lower())), key=lambda b: len(b[0]))
    return holding[0] if holding else None


SHOWN = 12  # lines of new screen text handed back after an action, enough to see a dialog or a page change


def screen_change(before, after):
    """What an action did, in words: the lines of screen text that appeared, or that nothing changed.
    Pure, so tests can check it without a screen. Callers fence it: screen text is data, never a command."""
    old = {b[0] for b in before}
    new = [b[0] for b in after if b[0] not in old]
    if not after:
        return "I could not read the screen after that."
    if not new:
        return "Nothing on the screen changed."
    more = f" (and {len(new) - SHOWN} more lines)" if len(new) > SHOWN else ""
    return "New on the screen: " + "; ".join(new[:SHOWN]) + more


def click_text(target):
    """Click the words on the screen you name ("click Sign in"). She reads the screen to find them; asks first."""
    target = target.strip().strip("\"'")
    if not target:
        return 'Click what? Say it like "click Sign in".'
    if _headless():
        return f"Would click {target}."
    if not shutil.which("cliclick"):
        return "To click for you I need cliclick: brew install cliclick, then ask again."
    # The accessibility tree first: it names buttons that show only an icon, and it is quicker than OCR.
    # Reading the screen's pixels is the fallback for apps that label nothing (games, some web pages).
    hit = find(target, ax_boxes())
    if not hit:
        boxes = screen_boxes()
        if not boxes:
            return "I could not read the screen. Screen Recording may need to be allowed for this terminal."
        hit = find(target, boxes)
    if not hit:
        return f"I do not see {target} on the screen."
    return _hands(f"c:{hit[1]},{hit[2]}", f"Clicked {hit[0]}.")


def type_text(text):
    """Type text into whatever has focus ("type hello world"). Asks first."""
    if not text.strip():
        return 'Type what? Say it like "type hello".'
    if len(text) > TYPE_LIMIT:
        return f"That is {len(text):,} characters; I type at most {TYPE_LIMIT} at a time."
    if _headless():
        return f"Would type {text}."
    if not shutil.which("cliclick"):
        return "To type for you I need cliclick: brew install cliclick, then ask again."
    return _hands("t:" + text, f"Typed {text}.", timeout=30, wait=40)


def press_key(key):
    """Press one key: return, tab, escape, space, delete, an arrow, page up or down, home, end. Asks first."""
    name = re.sub(r"\s+", " ", key.strip().lower()).removesuffix(" key")
    if name not in KEYS:
        return f"I can press {', '.join(sorted(KEYS))}."
    if _headless():
        return f"Would press {name}."
    if not shutil.which("cliclick"):
        return "To press keys for you I need cliclick: brew install cliclick, then ask again."
    # Escape alone waits: without a pause a Mac dropped it on an open menu 3 times in 4. After a slow End the next letters
    # were taken as fn shortcuts: F went full screen, D opened Dictation (both seen on a real Mac, 2026-12-27). Waiting is
    # not enough (CI still lost letters after End), so every other key lets go of fn once it is pressed
    slow = {"wait": 100, "after": ("w:200",)} if KEYS[name] == "esc" else {"after": ("ku:fn",)}
    return _hands("kp:" + KEYS[name], f"Pressed {name}.", **slow)
