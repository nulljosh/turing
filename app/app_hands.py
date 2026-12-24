"""Hands inside one app, for tools_navigate.py: what it shows, press it, type, read it. On a Mac through
gui/helpers/hands.swift (the accessibility tree), on Windows through install/hands.ps1 (UI Automation); both answer in the
same words, so everything above this file is the same on either. Linux has no one way in yet, so she says so."""
import os
import subprocess
import sys
import time

from mac_helper import mac_helper

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WHY = {"access": "I need Accessibility allowed to use an app for you: System Settings, Privacy & Security, Accessibility.",
       "closed": "{app} is not open.", "front": "{app} would not come to the front, so I typed nothing.",
       "gone": "That went away before I could press it.", "press": "I found it, but it does not take a press.",
       "focus": "I found that field, but it does not take the cursor.",
       "password": "That field wants a password. Those are yours to type, not mine."}


class AppError(Exception):
    """The app could not be used. The message is the plain sentence she says."""


def _helper():
    """The start of the command that reaches into apps on this computer."""
    if sys.platform == "darwin":
        return mac_helper("hands")
    if sys.platform == "win32":
        return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", os.path.join(HERE, "install", "hands.ps1")]
    raise AppError("On Linux I can use websites for you, but not other apps yet.")


def parse(out):
    """The helper's list as things on the screen, in the shape tools_navigate.match reads."""
    items = []
    for line in out.splitlines()[1:]:
        parts = (line + "\t").split("\t", 3)  # a control with no name ends its line early
        if len(parts) == 4 and parts[0].isdigit():
            items.append({"i": int(parts[0]), "kind": parts[1], "hint": parts[2], "name": parts[3].strip(), "main": parts[1] != "menu"})
    return items


class App:
    """Hands in one app by name."""

    kind = "app"

    def __init__(self, name, run=None):
        """Open the app and wait until it shows something."""
        self.name, self.b, self._run = name, self, run or self._ask
        if run is None and not self._showing():
            import tools
            tools.open_app(name)
        for _ in range(30):
            try:
                if any(e["main"] for e in self.elements()):
                    return
            except AppError as e:
                if "not open" not in str(e):
                    raise
            time.sleep(0.5)
        raise AppError(f"{name} did not open.")

    def _showing(self):
        """Is it already open on Windows? Opening it again there makes a second window; a Mac just brings it forward."""
        try:
            return sys.platform == "win32" and any(e["main"] for e in self.elements())
        except AppError:
            return False

    def _ask(self, *args):
        """Run the helper once and return what it printed."""
        done = subprocess.run([*_helper(), self.name, *map(str, args)], capture_output=True, text=True, encoding="utf-8", timeout=90)
        if not done.stdout.strip():
            raise AppError(f"I could not reach into {self.name}. " + (done.stderr.strip().splitlines() or [""])[-1][:160])
        return done.stdout

    def _do(self, *args):
        """Run the helper and turn its NO into a sentence."""
        out = self._run(*args).strip()
        if out.startswith("NO "):
            raise AppError(WHY.get(out[3:].strip(), "I could not do that in {app}.").format(app=self.name))
        return out

    def elements(self):
        """Everything usable in the app, menus included."""
        return parse(self._do("list"))

    def seek(self, finder, tries=6):
        """Look for something, giving a window a moment to appear."""
        for n in range(tries):
            items = self.elements()
            hit = finder([e for e in items if e["main"]]) or finder(items)  # the window before the menus
            if hit or n == tries - 1:
                return hit, items
            time.sleep(0.5)

    def click(self, item):
        """Press a button, a menu item or a row."""
        self._do("press", item["i"], item["name"])
        time.sleep(0.4)

    def type(self, item, text):
        """Type into a field, or into whatever has the cursor."""
        if item:
            self._do("focus", item["i"], item["name"])
        self._do("type", text)

    def press(self, key):
        """Press one key."""
        self._do("key", key.replace(" ", ""))

    def scroll(self, way):
        """Scroll with the keyboard, the one way every app shares."""
        self.press({"down": "pagedown", "up": "pageup", "top": "home", "bottom": "end"}[way])

    def text(self):
        """The words the window shows."""
        return "\n".join(self._do("text").splitlines()[1:])

    def where(self):
        """(name, no address): an app has no page."""
        return self.name, ""

    def find(self, question):
        """The part of the window about a question."""
        from tools_navigate import Surprise, passage
        got = passage(question, self.text())
        if not got:
            raise Surprise(f"I do not see {question} in {self.name}.")
        return got, self.name, ""
