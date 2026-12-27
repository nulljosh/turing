"""Samantha's system family: dark mode, what's running, quitting an app, brightness one step up or down (the brightness
keys), and Do Not Disturb and Bluetooth on or off, both run as Shortcuts the user makes (no CLI for either on this Mac,
and nothing gets installed to get one).
Every AppleScript rides through tools_apps._app, argv only, never spliced into the script; every shell command
through _shell here, a fixed argv, never a string a model wrote.
"""
import re
import subprocess

from tools_apps import _app, HEADLESS

_I = re.I


# ---------- dark mode ----------

_DARK_SET = ('tell application "System Events"\ntell appearance preferences\nset dark mode to %s\n'
             'return dark mode\nend tell\nend tell')
_DARK_ON = _DARK_SET % "true"
_DARK_OFF = _DARK_SET % "false"
_DARK_TOGGLE = _DARK_SET % "not dark mode"


def dark_mode(arg=""):
    """Turn dark mode on, off, or toggle it, and say which it landed on. Takes "on", "off", "toggle", or free
    text like "switch to light mode"."""
    a = (arg or "").strip().lower()
    if "toggle" in a:
        script = _DARK_TOGGLE
    elif "light" in a or re.search(r"\boff\b", a):
        script = _DARK_OFF
    else:
        script = _DARK_ON
    out = _app(script).strip().lower()
    return f"Dark mode is {'off' if 'false' in out else 'on'}."


# ---------- running apps, quit ----------

_RUNNING_APPS = ('tell application "System Events" to get name of every process '
                  'whose visible is true and background only is false')


def running_apps():
    """Which apps are open and visible right now, names sorted. Read only."""
    names = sorted({n.strip() for n in _app(_RUNNING_APPS).split(",") if n.strip()})
    return ", ".join(names) if names else "No apps running."


_QUIT = '''on run argv
tell application (item 1 of argv) to quit
end run'''

_PROTECTED = {"finder", "terminal", "iterm2", "iterm", "ghostty", "warp", "cmux", "kitty", "alacritty", "wezterm", "claude"}


def quit_app(name):
    """Quit a running app by its exact name. Refuses Finder and the terminal running her (Terminal, iTerm2,
    Ghostty, Warp, cmux and friends), checked on the app it actually matched, so "quit find" never reaches Finder, and refuses an app that is not actually running, checked first. Asks first."""
    want = (name or "").strip().strip("'\"")
    if not want:
        return "Quit which app? Give me a name."
    if want.lower() in _PROTECTED:
        return f"I will not quit {want}. That is Finder or the terminal running me."
    names = [n.strip() for n in _app(_RUNNING_APPS).split(",") if n.strip()]
    match = next((n for n in names if n.lower() == want.lower()), None) or \
        next((n for n in names if want.lower() in n.lower()), None)
    if match and match.lower() in _PROTECTED:
        return f"I will not quit {match or want}. That is Finder or the terminal running me."
    if not match:
        return f"{want} is not running."
    _app(_QUIT, match)
    return f"Quit {match}."


# ---------- do not disturb: honest, no scripting for Focus ----------

def _shell(argv, timeout=15):
    """Run one fixed argv and return its output, "" if it fails or this run is headless. Never a string a model
    wrote."""
    if HEADLESS:
        return ""
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (r.stdout or "").strip()


def do_not_disturb(arg=""):
    """Turn Do Not Disturb on or off, by running a Shortcut named "Turn On Do Not Disturb" / "Turn Off Do Not
    Disturb" if one exists. macOS has no scripting for Focus, so when that Shortcut is missing this says so
    plainly, names the "Set Focus" action, and does nothing else. Asks first."""
    a = (arg or "").strip().lower()
    wanted = "Turn Off Do Not Disturb" if re.search(r"\boff\b", a) else "Turn On Do Not Disturb"
    names = [n.strip() for n in _shell(["shortcuts", "list"]).splitlines() if n.strip()]
    match = next((n for n in names if n.lower() == wanted.lower()), None)
    if not match:
        return (f'I do not see a Shortcut called "{wanted}". Make one in the Shortcuts app with the '
                '"Set Focus" action, and I can run it.')
    _shell(["shortcuts", "run", match], timeout=60)
    return f"Ran {match}."


# ---------- bluetooth on or off: a Shortcut, the same way Do Not Disturb runs ----------

def set_bluetooth(arg=""):
    """Turn Bluetooth on or off, by running a Shortcut named "Turn On Bluetooth" / "Turn Off Bluetooth" if one
    exists. This Mac has no CLI for the Bluetooth radio, so when that Shortcut is missing this says so plainly
    and does nothing else. Asks first."""
    a = (arg or "").strip().lower()
    wanted = "Turn Off Bluetooth" if re.search(r"\boff\b", a) else "Turn On Bluetooth"
    names = [n.strip() for n in _shell(["shortcuts", "list"]).splitlines() if n.strip()]
    match = next((n for n in names if n.lower() == wanted.lower()), None)
    if not match:
        return (f'I do not see a Shortcut called "{wanted}". Make one in the Shortcuts app that turns Bluetooth '
                'on or off, and I can run it.')
    _shell(["shortcuts", "run", match], timeout=60)
    return f"Ran {match}."


# ---------- brightness: one step up or down, through the brightness keys ----------

# No CLI for the panel and nothing gets installed, so this presses the brightness keys through System Events: one step
# per ask, never an exact level, and only the built-in display answers. Needs Accessibility for the app running her.
_BRIGHT_UP = 'tell application "System Events" to key code 144'
_BRIGHT_DOWN = 'tell application "System Events" to key code 145'


def set_brightness(arg=""):
    """Brighten or dim the built-in screen one step: "up" or "down". Presses the brightness key through System Events,
    so it needs Accessibility permission for the app running her, and it cannot set an exact level. Asks first."""
    a = (arg or "").strip().lower()
    if re.search(r"\bdown\b|dim|darker|lower|decrease", a):
        script, word = _BRIGHT_DOWN, "dimmer"
    elif re.search(r"\bup\b|bright|higher|increase", a):
        script, word = _BRIGHT_UP, "brighter"
    else:
        return "Brighter or dimmer? Say up or down."
    out = _app(script)
    if "error" in out.lower():
        return "I could not change the brightness. Give the app running me Accessibility permission in System Settings."
    return f"Screen one step {word}."


# ---------- bluetooth: read only status ----------

def bluetooth_status():
    """Bluetooth on or off, and any connected device names, from system_profiler. Read only: turning it on or off
    is set_bluetooth's job, through a Shortcut."""
    out = _shell(["system_profiler", "SPBluetoothDataType"], timeout=15)
    if not out:
        return "Could not read Bluetooth status."
    m = re.search(r"State:\s*(On|Off)", out, _I)
    if not m:
        return "Could not tell if Bluetooth is on."
    if m.group(1).capitalize() == "Off":
        return "Bluetooth is off."
    section = re.search(r"(?<!Not )Connected:\s*\n(.*?)(?:\n\s*Not Connected:|\Z)", out, re.S)
    devices = []
    if section:
        skip = ("address", "services", "vendor", "product", "firmware", "rssi", "connected", "minor type", "manufacturer")
        for line in section.group(1).splitlines():
            t = line.strip().rstrip(":")
            if line.strip().endswith(":") and t and not t.lower().startswith(skip):
                devices.append(t)
    return "Bluetooth is on. " + (f"Connected: {', '.join(devices)}." if devices else "No devices connected.")


TOOLS = (dark_mode, running_apps, quit_app, do_not_disturb, set_brightness, set_bluetooth, bluetooth_status)

# (pattern, tool name, what to hand it), same shape as tools_organizer.ROUTES. tools.py splices these in AHEAD of
# the base router: "close the app slack" needs the "app" word so it never steals "close the github tab" (close_tab),
# and "what apps are running" needs to land here, not fall through to agent().
_QUIT_RE = re.compile(r"^(?:quit|kill(?! (?:(?:my|your|his|her|our|their|him|them|it)(?: ?sel(?:f|ves))?|me|us|you|some\w*|every\w*|people|time)\b)) (.+)$|^close the app (.+)$", _I)  # "kill my boss" is no app

ROUTES = (
    (re.compile(r"^turn on dark mode$|^dark mode on$|^switch to dark mode$", _I), "dark_mode", lambda m: "on"),
    (re.compile(r"^turn off dark mode$|^dark mode off$|^switch to light mode$", _I), "dark_mode", lambda m: "off"),
    (re.compile(r"^toggle dark mode$", _I), "dark_mode", lambda m: "toggle"),
    (re.compile(r"^(?:what apps are running|list open apps|what(?:'s| is) running|show(?: me)? (?:my )?open apps|what apps do i have open)\??$", _I),
     "running_apps", lambda m: ""),
    (_QUIT_RE, "quit_app", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^turn on (?:do not disturb|dnd|focus)$|^(?:do not disturb|dnd|focus) on$|^enable (?:do not disturb|dnd|focus)$", _I),
     "do_not_disturb", lambda m: "on"),
    (re.compile(r"^turn off (?:do not disturb|dnd|focus)$|^(?:do not disturb|dnd|focus) off$|^disable (?:do not disturb|dnd|focus)$", _I),
     "do_not_disturb", lambda m: "off"),
    (re.compile(r"^(?:make (?:the )?(?:screen|display) )?brighter$|^(?:increase|turn up) (?:the )?brightness$|^brightness up$", _I),
     "set_brightness", lambda m: "up"),
    (re.compile(r"^(?:make (?:the )?(?:screen|display) )?dimmer$|^(?:decrease|turn down|lower) (?:the )?brightness$|^brightness down$|^dim (?:the )?(?:screen|display)$", _I),
     "set_brightness", lambda m: "down"),
    (re.compile(r"^turn on bluetooth$|^enable bluetooth$", _I), "set_bluetooth", lambda m: "on"),
    (re.compile(r"^turn off bluetooth$|^disable bluetooth$|^bluetooth off$", _I), "set_bluetooth", lambda m: "off"),
    (re.compile(r"^(?:is )?bluetooth(?: status| on| enabled)?\??$|^what(?:'s| is) (?:my )?bluetooth (?:status|doing)\??$|^what(?:'s| is) connected (?:via |over )?bluetooth\??$", _I),
     "bluetooth_status", lambda m: ""),
)


def demo():
    """Self-check: pure parsing and routing, no AppleScript or shell needed."""
    for pat, name, arg in ROUTES:
        assert name in {f.__name__ for f in TOOLS}
    assert _QUIT_RE.match("quit spotify").group(1) == "spotify"
    assert _QUIT_RE.match("close the app slack").group(2) == "slack"
    assert all(f.__doc__ for f in TOOLS)
    print("tools_system ok")


if __name__ == "__main__":
    demo()
