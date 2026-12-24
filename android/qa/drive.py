#!/usr/bin/env python3
"""Uses Samantha on an Android emulator the way a person would: taps, types, reads the screen. PASS or FAIL for each thing.

    python3 qa/drive.py <debug.apk> <pictures folder>
"""
import os
import re
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

APK, OUT = sys.argv[1:3]
ID = "com.nulljosh.samantha"
PAIR = "samantha://pair?host=10.0.2.2\\&port=8128\\&token=" + "a" * 64
os.makedirs(OUT, exist_ok=True)
failed = []
boxes = []  # what other apps' "isn't responding" boxes said, each one closed


def adb(*cmd):
    """One adb command's output."""
    return subprocess.run(("adb",) + cmd, capture_output=True, timeout=90).stdout


def sh(*cmd):
    """One command on the phone."""
    return adb("shell", *cmd).decode(errors="replace")


def words():
    """Everything written on the screen, with where it is."""
    sh("uiautomator", "dump", "/sdcard/ui.xml")
    try:
        tree = ET.fromstring(adb("shell", "cat", "/sdcard/ui.xml"))
    except ET.ParseError:
        return []
    out = []
    for n in tree.iter("node"):
        box = [int(v) for v in re.findall(r"-?\d+", n.get("bounds", ""))]
        for text in (n.get("text"), n.get("content-desc")):
            if text:
                out.append((text, (box[0] + box[2]) // 2, (box[1] + box[3]) // 2))
    return out


def someone_else_froze(seen):
    """Android's own home screen can hang while a test phone starts, and its box covers everything. Presses Wait on it, as a
    person would. A box about Samantha is left alone, so her own freeze still fails."""
    box = next((w[0] for w in seen if "isn't responding" in w[0]), "")
    button = next((w for w in seen if w[0] == "Wait"), None)
    if not box or not button or box.startswith("Samantha"):
        return False
    print("     closed a box: " + box, flush=True)
    boxes.append(box)
    sh("input", "tap", str(button[1]), str(button[2]))
    time.sleep(2)
    return True


def find(text, wait=15):
    """Where something is on screen, an exact match first, the lowest one on the page."""
    end = time.time() + wait
    while time.time() < end:
        seen = words()
        if someone_else_froze(seen):
            end += 5
            continue
        hit = [w for w in seen if w[0].strip() == text] or [w for w in seen if text.lower() in w[0].lower()]
        if hit:
            return hit[-1]
        time.sleep(0.4)
    return None


def picture(name):
    """What the phone shows now."""
    with open(f"{OUT}/{name}.png", "wb") as f:
        f.write(adb("exec-out", "screencap", "-p"))


def check(name, ok):
    """Says how it went, and keeps the evidence when it went wrong."""
    print(("PASS " if ok else "FAIL ") + name, flush=True)
    if not ok:
        failed.append(name)
        print("     on screen:", " / ".join(w[0] for w in words())[:700], flush=True)
        picture("fail-" + re.sub(r"\W+", "-", name.lower())[:50])
        if len(failed) > 8:
            sys.exit("Too much is wrong to go on.")


def shows(name, text, wait=15):
    """The words are on screen before long."""
    check(name, find(text, wait) is not None)


def tap(text, wait=15):
    """Presses the thing with these words on it."""
    hit = find(text, wait)
    if hit is None:
        return check(f"there is a '{text}' to press", False)
    sh("input", "tap", str(hit[1]), str(hit[2]))
    time.sleep(0.6)


def say(text):
    """Types one line to her and sends it. Another app's box can cover the page halfway and swallow the typing: then, and only
    then, the line is cleared and typed again."""
    quoted = text.replace(" ", "%s")
    for _ in range(3):
        before = len(boxes)
        tap("Ask Samantha")
        sh("input", "text", "'" + quoted.replace("'", "'\\''") + "'")
        tap("Send")
        time.sleep(1)
        someone_else_froze(words())
        if len(boxes) == before or find(text, 2):
            return
        sh("input", "keyevent", "KEYCODE_MOVE_END", *["KEYCODE_DEL"] * 80)


def start(*extra):
    """Opens the app."""
    sh("am", "start", "-W", "-n", f"{ID}/.MainActivity", *extra)
    time.sleep(1.5)


def back_to_her():
    """Another app came up: it is really in front, then she is again."""
    top = sh("dumpsys", "activity", "activities")
    front = re.search(r"topResumedActivity=.*? (\S+)/", top)
    start()
    return front.group(1) if front else ""


adb("install", "-r", APK)
sh("cmd", "uimode", "night", "no")
start()
shows("a fresh start greets you", "Good ", 60)
shows("it says where she runs", "On this phone")
picture("1-home-light")

tap("15% of 240")
shows("a starter answers", "36")
say("what is 17*23")
shows("a sum", "391")
say("convert 5 miles to km")
shows("a conversion", "8.0")
say("what time is it in tokyo")
shows("the time somewhere else", "Tokyo")
say("remember that my dog is Biscuit")
shows("she remembers", "Remembered")
sh("input", "keyevent", "111")
time.sleep(1)
picture("2-chat-light")
sh("cmd", "uimode", "night", "yes")
time.sleep(2)
picture("3-chat-dark")
shows("turning dark mode on keeps the chat", "Biscuit")

say("battery")
shows("the battery", "percent")
say("set the volume to 40")
shows("the volume", "Volume at 40")
say("open settings")
check("she opens an app", "settings" in back_to_her())
shows("and says so", "Opened Settings")
say("set a timer for 5 minutes")
shows("a timer", "5 minutes")
start()
say("open zzqxv app")
shows("an app that is not there", "no app called")
say("search the web for red pandas")
time.sleep(3)
check("a web search opens the browser", back_to_her() not in ("", ID))
shows("and says what it looked for", "red pandas")
say("write a haiku about rain")
shows("what a phone can't do yet is said plainly", "Pair your Mac")
say("<b>hi</b> \"); alert(1); (\"")
shows("code in a question stays text", "alert(1)")
shows("and gets an ordinary answer", "Pair your Mac")

sh("am", "force-stop", ID)
start()
shows("a restart opens a clean page", "Good ")
say("what do you remember about my dog")
shows("she still remembers after a restart", "Biscuit")
tap("Past chats")
shows("the old chat is kept", "15% of 240")
picture("4-drawer-dark")
sh("input", "keyevent", "4")
time.sleep(1)

# your Mac: the real bridge with a scripted answer behind it
for bad in ("samantha://pair?host=evil.example.com\\&token=x", "samantha://pair?host=8.8.8.8\\&token=x", "samantha://pair?host=\\&token=", "samantha:pair"):
    sh("am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", f"'{bad}'", ID)
    time.sleep(1)
check("codes for faraway computers are refused", find("Pair with this Mac?", 2) is None)
sh("am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", PAIR, ID)
shows("a code from a Mac asks first", "Pair with this Mac?")
picture("5-pair-dark")
tap("Cancel")
shows("no means no", "On this phone")
sh("am", "start", "-W", "-a", "android.intent.action.VIEW", "-d", PAIR, ID)
tap("Pair")
shows("yes pairs it", "With your Mac")
say("write a haiku about rain")
shows("a question goes to the Mac", "Your Mac heard")
shows("and the answer says who gave it", "Qwen3.5-9B on your Mac")
say("trash my old zip")
shows("she asks before she deletes", "Go ahead?")
picture("6-asks-dark")
tap("No")
shows("no leaves the file alone", "Left it where it is")
say("trash my old zip")
tap("Yes, do it")
shows("yes does it", "to the Trash")
say("a python function that reverses text")
shows("code gets a copy button", "Copy")
sh("input", "keyevent", "111")
sh("cmd", "uimode", "night", "no")
time.sleep(2)
picture("7-code-light")
tap("Past chats")
tap("Settings")
shows("settings name the Mac", "Paired with 10.0.2.2")
picture("8-settings-light")
tap("Forget this Mac")
shows("and forget it", "Address")


def film(theme):
    """The recording on the landing page: a fresh app, used at a person's pace. Android records its own screen."""
    sh("pm", "clear", ID)
    sh("cmd", "uimode", "night", theme)
    start()
    starter, field = find("Time in Tokyo", 60), find("Ask Samantha")
    sh("input", "tap", str(field[1]), str(field[2]))
    time.sleep(2)
    sh("input", "text", "a")
    typing, send = find("Ask Samantha"), find("Send")  # where they sit with the keyboard up; looking takes too long while it records
    sh("input", "keyevent", "67")
    sh("input", "keyevent", "111")
    time.sleep(1)
    if not all((starter, field, typing, send)):
        return print("no film: something was not on screen", flush=True)
    camera = subprocess.Popen(("adb", "shell", "screenrecord", "--time-limit", "60", "--bit-rate", "8000000", "/sdcard/film.mp4"))
    time.sleep(2.5)
    sh("input", "tap", str(starter[1]), str(starter[2]))
    time.sleep(3)
    sh("input", "tap", str(field[1]), str(field[2]))
    time.sleep(1)
    for text in ("what's 15% of 240", "convert 5 miles to km", "flip 3 coins"):
        for word in re.findall(r"\S+ ?", text):
            sh("input", "text", "'" + word.replace(" ", "%s").replace("'", "'\\''") + "'")
        time.sleep(0.4)
        sh("input", "tap", str(send[1]), str(send[2]))
        time.sleep(2.5)
    sh("pkill", "-INT", "screenrecord")
    camera.wait(timeout=30)
    time.sleep(1)
    adb("pull", "/sdcard/film.mp4", f"{OUT}/film-{'dark' if theme == 'yes' else 'light'}.mp4")


for theme in ("no", "yes"):
    film(theme)
crashes = [line for line in adb("logcat", "-d", "-b", "crash").decode(errors="replace").splitlines() if ID in line]
check("nothing crashed", not crashes)
froze = [line for line in adb("logcat", "-d", "-b", "events").decode(errors="replace").splitlines() if "am_anr" in line and ID in line]
check("and nothing froze", not froze)
print("\n".join(crashes[:20]))
print(f"{len(failed)} failed")
sys.exit(1 if failed else 0)
