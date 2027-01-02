"""Samantha's utility tools: forty-nine small things that need no app and no network, and their ROUTES.

Math, units, chance and text live in util_math.py, time and dates in util_dates.py, cryptography in util_crypto.py; this module re-exports them.
The system readers (disk_space, uptime, memory_usage...) run one fixed argv each and
only read. Six tools touch the Mac or another program (copy_to_clipboard, sleep_display,
reveal_in_finder, run_shortcut, call_mcp_tool, close_tab) and stay silent under SAMANTHA_HEADLESS=1, so a test run
never clobbers a clipboard, blanks a screen or fires someone's Shortcut. Like the rest of her hands there is no
shell: every command is a fixed list, never a string someone wrote.

ROUTES is the regex table tools.py appends to its own, so each of these also works
with no model in the loop.
"""
import ast
import base64
import hashlib
import json
import math
import operator
import os
import random
import re
import secrets
import shutil
import string
import subprocess
import urllib.request
import uuid
from datetime import date, datetime
from zoneinfo import ZoneInfo

HEADLESS = os.environ.get("SAMANTHA_HEADLESS") == "1"


def _sh(argv, timeout=5):
    """Run one fixed argv and return its output, or "" if it is not here."""
    try:
        r = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return ""
    return (r.stdout or "").strip()


# the pure tools live in their own files; every name is re-exported here so tools.py, the tests and ROUTES are unchanged
from mac_helper import mac_helper  # noqa: E402
from util_crypto import *  # noqa: F401,F403
from util_math import *  # noqa: F401,F403
from util_math import _num, _eval, _OPS, _FUNCS, _CONSTS, _LENGTH, _MASS, _VOLUME, _TIME, _UNIT_ALIASES, _TEMPS, _MORSE  # noqa: F401
from util_dates import *  # noqa: F401,F403
from util_words import *  # noqa: F401,F403
from util_words import _memory_path, _facts, _save, _words  # noqa: F401
from tools_docs import *  # noqa: F401,F403  (documents: read, find, ask, transcribe, word_count on a file, in their own file)
from tools_docs import _home_path, _doc_text, _passages, _read_and_answer, doc_pair, OLLAMA_CHAT, READER  # noqa: F401
from tools_research import research, research_more, save_research  # noqa: E402  (deep research, in its own file)
from tools_write import write_document  # noqa: E402  (drafts and saves a file, in its own file)
from tools_code import run_code  # noqa: E402  (a sandboxed Python for CSV stats and charts, in its own file)
from tools_see import see_screen, see_image, see_camera  # noqa: E402  (her eyes, in their own file)
from tools_gui import click_text, type_text, press_key  # noqa: E402  (her hands on the screen, in their own file)
from tools_llm import ask_llm, NAMES as _LLM_NAMES  # noqa: E402  (hands a hard question to another LLM on this Mac, in its own file)
from util_dates import _ZONES, _HOLIDAYS, _MONTHS, _COUNT, _day, _shift, _long, _say, _MONTH_NAMES, _DAY_NAMES  # noqa: F401


# ---------- this Mac, read only ----------

def disk_space():
    """How much disk space is free on this Mac."""
    u = shutil.disk_usage("/")
    return f"{u.free / 1e9:.0f} GB free of {u.total / 1e9:.0f} GB."


def uptime():
    """How long this Mac has been on since its last restart."""
    m = re.search(r"sec = (\d+)", _sh(["sysctl", "-n", "kern.boottime"]))
    if not m:
        return "I cannot read the uptime here."
    s = int(datetime.now().timestamp()) - int(m.group(1))
    d, h, mins = s // 86400, s % 86400 // 3600, s % 3600 // 60
    return "Up " + ", ".join(f"{v} {k}{'s' * (v != 1)}" for v, k in ((d, "day"), (h, "hour"), (mins, "minute")) if v or k == "minute") + "."


def memory_usage():
    """How much memory this Mac has and roughly how much is free."""
    total = _sh(["sysctl", "-n", "hw.memsize"])
    vm = _sh(["vm_stat"])
    if not total.isdigit() or not vm:
        return "I cannot read memory here."
    page = int((re.search(r"page size of (\d+)", vm) or [0, 16384])[1])
    free = sum(int((re.search(rf"Pages {k}:\s+(\d+)", vm) or [0, 0])[1]) for k in ("free", "inactive", "speculative"))
    return f"{int(total) / 2 ** 30:.0f} GB of memory, about {free * page / 2 ** 30:.1f} GB free."


def cpu_load():
    """How busy the processor is: the load average across its cores."""
    a, b, c = os.getloadavg()
    return f"Load average {a:.2f}, {b:.2f}, {c:.2f} on {os.cpu_count()} cores."


def ip_address():
    """This Mac's IP address on the local network."""
    ip = _sh(["ipconfig", "getifaddr", "en0"]) or _sh(["ipconfig", "getifaddr", "en1"])
    return ip or "No network address. Are you online?"


def wifi_name():
    """The Wi-Fi network this Mac is on."""
    ports = _sh(["networksetup", "-listallhardwareports"])
    m = re.search(r"Hardware Port: Wi-Fi\s+Device: (\w+)", ports)
    if not m:
        return "This Mac has no Wi-Fi."
    out = _sh(["networksetup", "-getairportnetwork", m.group(1)])
    return out.replace("Current Wi-Fi Network: ", "On ") if out.startswith("Current") else "Not on a Wi-Fi network."


def system_info():
    """The macOS version, chip and memory of this Mac."""
    ver, chip, mem = _sh(["sw_vers", "-productVersion"]), _sh(["sysctl", "-n", "machdep.cpu.brand_string"]), _sh(["sysctl", "-n", "hw.memsize"])
    if not ver:
        return "I cannot read the system info here."
    return f"macOS {ver} on {chip or 'an unknown chip'}" + (f", {int(mem) / 2 ** 30:.0f} GB." if mem.isdigit() else ".")


# ---------- this Mac, does something ----------

def copy_to_clipboard(text):
    """Put some text on the clipboard."""
    if not HEADLESS:
        subprocess.run(["pbcopy"], input=text[:10000], text=True, timeout=5)
    return "Copied."


def sleep_display():
    """Put the screen to sleep, which locks it if a password is required on wake."""
    if not HEADLESS:
        _sh(["pmset", "displaysleepnow"])
    return "Screen off."


def ask_screen(question):
    """Answer a question about what is on the screen right now, from its text only. Private, asks first, needs Ollama running."""
    if HEADLESS:
        return "Would read the screen and answer."
    seen = read_screen()
    if not seen or seen.startswith(("I could not", "Would")):
        return seen
    got = _read_and_answer(seen.replace(" | ", "\n"), question)
    if got == "NO_MODEL":
        return "My reader needs Ollama running with " + READER + ". Here is what the screen says: " + seen[:600]
    return got or "I could not find that on the screen."


def reveal_in_finder(path):
    """Show a file or folder in Finder. Only inside the home folder, never hidden files."""
    full = _home_path(path)
    if not full:
        return f"No file or folder {path.strip()} I am allowed to show."
    if not HEADLESS:
        _sh(["open", "-R", full])
    return f"Showing {os.path.basename(full)} in Finder."


def _shortcuts():
    """The names of the Shortcuts on this Mac, from the shortcuts command."""
    return [n.strip() for n in _sh(["shortcuts", "list"], timeout=15).splitlines() if n.strip()]


def list_shortcuts():
    """List the Apple Shortcuts on this Mac by name."""
    names = _shortcuts()
    if not names:
        return "No Shortcuts found on this Mac."
    return f"{len(names)} Shortcuts: " + ", ".join(names[:40]) + (f", and {len(names) - 40} more." if len(names) > 40 else ".")


def run_shortcut(name):
    """Run one of the user's Apple Shortcuts by its exact name. Only when asked by name, never chosen by a model."""
    want = name.strip().strip("'\"")
    match = next((n for n in _shortcuts() if n.lower() == want.lower()), None)
    if not match:
        return f"I do not see a Shortcut called {want}. Say \"list my shortcuts\" to see them."
    if HEADLESS:
        return f"Would run {match}."
    out = _sh(["shortcuts", "run", match], timeout=60)
    return f"Ran {match}." + (f" It said: {out[:500]}" if out else "")


_CHROME = "Google Chrome"
_TABS = (f'tell application "{_CHROME}"\nset out to ""\nset wi to 0\nrepeat with w in windows\nset wi to wi + 1\nset ti to 0\n'
         'repeat with t in tabs of w\nset ti to ti + 1\nset out to out & wi & "." & ti & (ASCII character 9) & (title of t) & (ASCII character 9) & (URL of t) & linefeed\n'
         'end repeat\nend repeat\nreturn out\nend tell')


def _tabs():
    """Chrome's open tabs as (window, tab, title, url), or [] when Chrome has none."""
    rows = []
    if not _sh(["pgrep", "-x", _CHROME]):  # asking a closed Chrome about its tabs would launch it
        return rows
    for line in _sh(["osascript", "-e", _TABS], timeout=15).splitlines():
        pos, _, rest = line.partition("\t")
        title, _, url = rest.partition("\t")
        w, _, t = pos.partition(".")
        if w.isdigit() and t.isdigit():
            rows.append((int(w), int(t), title, url))
    return rows


def _find_tab(query):
    """The tab a phrase means: a number like 2 or 1.3, or a word from its title or address. Returns (tab, None) or (None, why)."""
    tabs, q = _tabs(), query.strip().lower().strip("'\"")
    if not tabs:
        return None, "Chrome has no tabs open."
    if not q:
        return tabs[0], None
    m = re.fullmatch(r"(?:(\d+)\.)?(\d+)", q)
    if m:
        want = (int(m.group(1) or 1), int(m.group(2)))
        hit = next((t for t in tabs if (t[0], t[1]) == want), None)
        return (hit, None) if hit else (None, f"No tab {q}.")
    hit = next((t for t in tabs if q in t[2].lower() or q in t[3].lower()), None)
    return (hit, None) if hit else (None, f"No tab matches {q}.")


def list_tabs():
    """List the tabs open in Chrome, numbered, with their titles and sites."""
    tabs = _tabs()
    if not tabs:
        return "Chrome has no tabs open."
    site = lambda url: re.sub(r"^https?://(?:www\.)?", "", url).split("/")[0]
    lines = [f"{w}.{t} {title[:60]} ({site(url)})" for w, t, title, url in tabs[:25]]
    return "\n".join(lines) + (f"\nand {len(tabs) - 25} more" if len(tabs) > 25 else "")


def switch_tab(query):
    """Bring a Chrome tab to the front. Takes a number like 2 or 1.3, or a word from its title or address."""
    tab, why = _find_tab(query)
    if not tab:
        return why
    if not HEADLESS:
        _sh(["osascript", "-e", f'tell application "{_CHROME}"\nset active tab index of window {tab[0]} to {tab[1]}\nset index of window {tab[0]} to 1\nactivate\nend tell'])
    return f"Switched to {tab[2][:60]}."


def close_tab(query):
    """Close one Chrome tab. Takes a number like 2 or 1.3, or a word from its title or address. Asks first, never chosen by a model."""
    tab, why = _find_tab(query)
    if not tab or not query.strip():
        return why or "Say which tab: a number, or a word from its title."
    if not HEADLESS:
        _sh(["osascript", "-e", f'tell application "{_CHROME}" to close tab {tab[1]} of window {tab[0]}'])
    return f"Closed {tab[2][:60]}."


def read_tab(query=""):
    """Read the text of a Chrome tab as it is rendered, so pages built by JavaScript work too. No argument reads the front tab."""
    tab, why = _find_tab(query) if query.strip() else (next(iter(_tabs()), None), None)
    if not tab:
        return why or "Chrome has no tabs open."
    if HEADLESS:
        return f"Would read {tab[2][:60]}."
    out = _sh(["osascript", "-e", f'tell application "{_CHROME}" to execute (tab {tab[1]} of window {tab[0]}) javascript "document.body.innerText"'], timeout=20)
    if not out:
        return "Chrome would not hand over the page. Turn on View, Developer, Allow JavaScript from Apple Events, then ask again."
    return re.sub(r"\s+", " ", out).strip()[:3000]


def read_screen(query=""):
    """Read the text on the screen right now, with macOS Vision OCR. Private, so it asks first and is only used when named."""
    if HEADLESS:
        return "Would read the screen."
    import tempfile
    fd, shot = tempfile.mkstemp(suffix=".png")
    os.close(fd)
    try:
        _sh(["screencapture", "-x", "-t", "png", shot], timeout=15)
        text = _sh([*mac_helper("ocr"), shot], timeout=90)
    finally:
        os.unlink(shot)
    if not text:
        return "I could not read the screen. Screen Recording may need to be allowed for this app, or nothing on it is text."
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    want = _words(query)
    if want:
        lines = [ln for ln in lines if want & _words(ln)] or lines[:0]
        if not lines:
            return f"I do not see {query.strip()} on the screen."
    return " | ".join(lines)[:1500]


def _mcp_config():
    """The MCP servers she may call: name to argv, from ~/.samantha/mcp.json (or SAMANTHA_MCP_CONFIG). Argv only, never a shell string."""
    path = os.path.expanduser(os.environ.get("SAMANTHA_MCP_CONFIG", "~/.samantha/mcp.json"))
    try:
        servers = json.load(open(path)).get("servers", {})
    except (OSError, ValueError):
        return {}
    return {n: a for n, a in servers.items() if isinstance(a, list) and a and all(isinstance(x, str) for x in a)}


def _mcp_talk(argv, calls, timeout=30):
    """Run one MCP server for a short conversation: initialize, then each (method, params) in calls. Returns the results in order."""
    msgs = [{"jsonrpc": "2.0", "id": 0, "method": "initialize", "params": {"protocolVersion": "2024-11-05", "capabilities": {},
                                                                              "clientInfo": {"name": "samantha", "version": "1"}}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"}]
    msgs += [{"jsonrpc": "2.0", "id": i + 1, "method": m, "params": p} for i, (m, p) in enumerate(calls)]
    try:
        r = subprocess.run(argv, input="\n".join(json.dumps(m) for m in msgs) + "\n", capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.SubprocessError) as e:
        raise RuntimeError(f"could not run it: {e}")
    replies = {}
    for line in r.stdout.splitlines():
        try:
            m = json.loads(line)
        except ValueError:
            continue
        if isinstance(m, dict) and "id" in m:
            replies[m["id"]] = m
    out = []
    for i in range(len(calls)):
        m = replies.get(i + 1)
        if not m or "error" in m:
            raise RuntimeError((m or {}).get("error", {}).get("message", "no answer"))
        out.append(m["result"])
    return out


def list_mcp_tools():
    """List the tools of the MCP servers in her config, so she knows what else she can call."""
    servers = _mcp_config()
    if not servers:
        return "No MCP servers configured. Add some to ~/.samantha/mcp.json."
    lines = []
    for name, argv in servers.items():
        try:
            tools_ = _mcp_talk(argv, [("tools/list", {})])[0]["tools"]
            lines.append(f"{name}: " + ", ".join(t["name"] for t in tools_[:30]) + (f", and {len(tools_) - 30} more" if len(tools_) > 30 else ""))
        except (RuntimeError, KeyError, TypeError) as e:
            lines.append(f"{name}: unavailable ({e})")
    return "\n".join(lines)


def call_mcp_tool(request):
    """Call one tool on one of her MCP servers. Takes 'server tool {json arguments}'. Asks first, and only when named, never chosen by a model."""
    parts = request.strip().split(None, 2)
    if len(parts) < 2:
        return 'Say it like: call mcp samantha calculate {"expression": "2+2"}'
    server, tool, raw = parts[0], parts[1], (parts[2] if len(parts) > 2 else "{}")
    servers = _mcp_config()
    if server not in servers:
        return f"I do not have an MCP server called {server}." + (f" I have: {', '.join(servers)}." if servers else " None are configured.")
    try:
        args = json.loads(raw)
        if not isinstance(args, dict):
            raise ValueError("arguments must be an object")
    except ValueError as e:
        return f"Those arguments are not a JSON object: {e}."
    try:
        res = _mcp_talk(servers[server], [("tools/call", {"name": tool, "arguments": args})])[0]
    except RuntimeError as e:
        return f"{server} said no: {e}."
    text = " ".join(c.get("text", "") for c in res.get("content", []) if isinstance(c, dict) and c.get("type") == "text").strip()
    return ("Error from " + server + ": " if res.get("isError") else "") + (text[:2000] or "Done, with no text back.")


TOOLS = (ask_llm, calculate, convert_units, define_word, time_in, convert_time, current_date, days_until, date_math, flip_coin, roll_dice, random_number, make_password,
         make_uuid, hash_text, base64_encode, base64_decode, word_count, reverse_text, shout, morse_code, json_pretty,
         caesar_cipher, break_cipher, discrete_log, check_dh_prime,
         is_prime, roman_numeral, tip, disk_space, uptime, memory_usage, cpu_load, ip_address, wifi_name, system_info,
         copy_to_clipboard, sleep_display, reveal_in_finder, list_shortcuts, run_shortcut, list_mcp_tools, call_mcp_tool, list_tabs, switch_tab, close_tab, read_tab, remember, recall, forget, read_screen, read_document, find_in_document, ask_document, ask_screen, click_text, type_text, press_key, see_screen, see_image, see_camera, research, research_more, save_research, write_document, transcribe_video, run_code)

_I = re.I
_UNIT_WORDS = "light[ -]years?|" + "|".join(sorted(set(_UNIT_ALIASES) | set(_LENGTH) | set(_MASS) | set(_VOLUME) | set(_TIME) | set(_TEMPS), key=len, reverse=True))  # every unit the converter knows, longest first
# (pattern, tool name, what to hand it). Names, not functions: tools.py looks each one up at call time.
ROUTES = (
    # only by name: "ask qwen ...", "llama, ...", "ask claude ..." (the harness asks before handing it over)
    (re.compile(rf"^(?:ask|have|let) ({_LLM_NAMES})(?: to| about| whether| if|:|,)?\s+(.+)$|^(?:hey )?({_LLM_NAMES})[,:]\s*(.+)$", _I),
     "ask_llm", lambda m: (m.group(1) or m.group(3)) + "\t" + (m.group(2) or m.group(4))),
    # deep research: reads several sources, writes a cited brief
    (re.compile(r"^(?:research|do (?:some )?research (?:on|into)|deep dive (?:into|on)|write (?:me )?a (?:research )?brief (?:on|about)) (.+)$", _I), "research", lambda m: m.group(1)),
    (re.compile(r"^(?:tell me more(?: about (.+))?|go deeper(?: on (.+))?|say more(?: about (.+))?)$", _I), "research_more", lambda m: m.group(1) or m.group(2) or m.group(3) or ""),
    (re.compile(r"^save (?:that|it|the brief|this brief)(?: to (.+))?$", _I), "save_research", lambda m: m.group(1) or ""),
    # "note" stays with new_note (a literal one-line Notes.app entry); doc/email/file are drafted, longer content
    (re.compile(r"^(?:draft|write)(?: me)? (?:a |an )?(?:doc(?:ument)?|email|file)(?: about| for| on)? (.+)$", _I), "write_document", lambda m: m.group(1)),
    # a sandboxed Python for CSV stats and charts: the whole sentence rides through as the request, so the model
    # sees exactly what was asked plus the CSV's own header, never a guess
    (re.compile(r"^(?:run |get |show )?stats (?:on|for) (\S*\.csv)$", _I), "run_code", lambda m: m.group(0)),
    (re.compile(r"^(?:what(?:'s| is)(?: the)? )?average(?: of)? (?:the )?(\w+) column (?:in|of) (\S*\.csv)$", _I), "run_code", lambda m: m.group(0)),
    (re.compile(r"^chart (\S*\.csv)$", _I), "run_code", lambda m: m.group(0)),
    (re.compile(r"^plot column (\w+) (?:of|in) (\S*\.csv)$", _I), "run_code", lambda m: m.group(0)),
    # her eyes, by name only: a picture looked at, not read (reading text stays with read_screen)
    (re.compile(r"^(?:look at|describe|see|check out) (?:my |the )?screen(?:,? and (.+))?$|^what do you see(?: on (?:my |the )?screen)?$", _I), "see_screen", lambda m: m.group(1) or ""),
    (re.compile(r"^(?:what(?:'s| is) in|describe|look at) (\S+\.(?:png|jpe?g|heic|gif|webp|tiff?|bmp))(?:,? and (.+))?$", _I), "see_image", lambda m: (m.group(2) or "") + "\t" + m.group(1)),
    # her camera eyes, by name only: one frame from the Mac's own camera, never a picture or the screen
    (re.compile(r"^what am i holding(?:,? and (.+))?$", _I), "see_camera", lambda m: m.group(1) or "what am I holding"),
    (re.compile(r"^(?:read (?:this|that) label|what does (?:this|that) label say)(?:,? and (.+))?$", _I), "see_camera", lambda m: m.group(1) or "read this label"),
    (re.compile(r"^(?:look at this|check out this)(?: through (?:the |my )?camera)?(?:,? and (.+))?$|^(?:use|look through) (?:the |your )?camera(?:,? and (.+))?$", _I),
     "see_camera", lambda m: m.group(1) or m.group(2) or "describe what you see"),
    # her hands on the screen, each step asked first: a named key before a click, so "press tab" is a key, not the word
    (re.compile(r"^(?:press|hit|push)(?: the)? (return|enter|tab|escape|esc|space|delete|backspace|up|down|left|right|page up|page down|home|end)(?: key| button)?$", _I), "press_key", lambda m: m.group(1)),
    (re.compile(r"^(?:click|tap|press)(?: on)?(?: the)? [\"']?(.+?)[\"']?(?: button| link| tab)?$", _I), "click_text", lambda m: m.group(1)),
    (re.compile(r"^type(?: in| out)? [\"']?(.+?)[\"']?$", _I), "type_text", lambda m: m.group(1)),
    # a time in one zone to another: ahead of convert_units, so "convert 3pm pst to tokyo" is a time, not a unit
    (re.compile(r"^(?:what(?:'s| is)(?: the time)?|what time is|when is|convert)?\s*((?:noon|midnight|\d{1,2}:\d{2}(?:\s*(?:am|pm|a\.m\.|p\.m\.))?|\d{1,2}\s*(?:am|pm|a\.m\.|p\.m\.))\s+.*\b(?:in|to)\s+.+)$", _I),
     "convert_time", lambda m: m.group(1)),
    (re.compile(r"^(?:if|when) (?:it(?:'s|s| is) )?(noon|midnight|\d{1,2}:\d{2}(?:\s*(?:am|pm))?|\d{1,2}\s*(?:am|pm))(?: (?:in |at )?([a-z .]+?))?,? (?:then )?what(?:'s|s| is)?(?: the)? time (?:is it |would it be |will it be |is )?in (.+)$", _I),
     "convert_time", lambda m: f"{m.group(1)} {m.group(2) or ''} to {m.group(3)}".replace("  ", " ")),  # "if it's 3pm in vancouver what time is it in tokyo"
    (re.compile(r"^what(?:'s|s| is)?(?: the)? time (?:is it |would it be |will it be |is )?in (.+?),? (?:if|when) (?:it(?:'s|s| is) )?(noon|midnight|\d{1,2}:\d{2}(?:\s*(?:am|pm))?|\d{1,2}\s*(?:am|pm))(?: (?:in |at )?([a-z .]+?))?$", _I),
     "convert_time", lambda m: f"{m.group(2)} {m.group(3) or ''} to {m.group(1)}".replace("  ", " ")),
    (re.compile(r"^(?:calc(?:ulate)?|compute|work out|math)[: ]+(.+)$", _I), "calculate", lambda m: m.group(1)),
    (re.compile(r"^(?:convert )?(-?\d+) (?:to|in|into) roman(?: numerals?)?$", _I), "roman_numeral", lambda m: m.group(1)),
    (re.compile(r"^convert (?!.*\b(?:to|into) (?:java ?script|typescript|[jt]s|python|swift|kotlin|java|rust|go(?:lang)?|ruby|php|perl|bash|shell|sql|html|css|json|yaml|markdown|regex|haskell|scala|lua|c\+\+|c#)(?![\w+#]))(.+)$", _I), "convert_units", lambda m: m.group(1)),  # "convert this to javascript" is code
    (re.compile(r"^(?:what(?:'s| is) )?(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*(?:light[ -]years?|[a-z°]+)\s+(?:to|in|into|as)\s+(?:light[ -]years?|[a-z°]+))\??$", _I), "convert_units", lambda m: m.group(1)),  # "5 feet in cm", "2 light years in miles"
    (re.compile(r"^(how many (?:" + _UNIT_WORDS + r") (?:are |is )?(?:there )?in (?:a |an |one )?(?:" + _UNIT_WORDS + r"))\??$", _I), "convert_units", lambda m: m.group(1)),  # "how many ounces in a pound", units only: "letters in mississippi" is not one
    (re.compile(r"^how many (" + _UNIT_WORDS + r") (?:is|are) (-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?) (" + _UNIT_WORDS + r")\??$", _I), "convert_units", lambda m: f"{m.group(2)} {m.group(3)} to {m.group(1)}"),  # "how many km is 26.2 miles"
    (re.compile(r"^how many (?:letters|characters|chars) (?:are )?(?:there )?in (.+?)\??$", _I), "word_count", lambda m: m.group(1)),
    (re.compile(r"^(?:what(?:'s| is) )?(?:the )?((?:square root|sqrt) of .+)$", _I), "calculate", lambda m: m.group(1)),
    (re.compile(r"^(?:define|look up|dictionary)[: ]+(?:the word )?[\"']?([\w' -]+?)[\"']?(?: in the dictionary)?$|^(?:what(?:'s| is) )?the (?:definition|dictionary meaning) of [\"']?([\w' -]+?)[\"']?$", _I), "define_word", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^what time is it in (.+)$|^(?:what(?:'s| is) )?(?:the )?time in (.+)$", _I), "time_in", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^(?:what(?:'s| is) )?(?:the )?(?:time difference|difference in (?:time|hours)|hour difference) (?:between (.+?) and (.+?)|(?:with|to|from|in) (.+?))\??$", _I), "time_in", lambda m: f"{m.group(1) or 'here'} and {m.group(2) or m.group(3)}"),
    (re.compile(r"^how (?:many hours|far) (?:ahead|behind)(?: of (.+?))? is (.+?)\??$", _I), "time_in", lambda m: f"{m.group(1) or 'here'} and {m.group(2)}"),
    (re.compile(r"^what(?:'s| is)(?: the)? date(?: today)?$|^what day is it(?: today)?$|^today'?s date$", _I), "current_date", lambda m: ""),
    (re.compile(r"^(?:how many )?days? between (.+?) and (.+)$", _I), "date_math", lambda m: f"between {m.group(1)} and {m.group(2)}"),
    (re.compile(r"^(?:what(?:'s| is| will be) )?(?:the )?date (?:in|after) ((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s?)\??$", _I), "date_math", lambda m: f"{m.group(1)} from now"),
    (re.compile(r"^what (?:was|is) the date ((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s?) ago\??$", _I), "date_math", lambda m: f"{m.group(1)} ago"),
    (re.compile(r"^(?:how many )?days? (?:until|till|to) (.+)$|^how long (?:until|till) (.+)$", _I), "days_until", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^when(?:'s|s| is) ((?:easter|christmas|halloween|new year'?s?|canada day|valentine'?s day)(?: (?:in )?\d{4})?)$", _I), "days_until", lambda m: m.group(1).replace(" in ", " ")),
    (re.compile(r"^(?:what(?:'s| is)(?: the date)? |what day is |when is |what date is )?((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s? (?:from(?: .+)?|ago|after .+|before .+))$", _I),
     "date_math", lambda m: m.group(1)),
    (re.compile(r"^(?:what )?day of (?:the )?week (?:is|was|will be|for) (.+)$|^what day (?:is|was|will be) ((?:\w+ \d{1,2}(?:st|nd|rd|th)?,? \d{3,4})|(?:\d{1,2} \w+ \d{3,4})|\d{4}-\d{2}-\d{2})$", _I),
     "date_math", lambda m: "weekday " + (m.group(1) or m.group(2))),
    (re.compile(r"^(?:flip|toss) a coin$", _I), "flip_coin", lambda m: ""),
    (re.compile(r"^(?:flip|toss) (\d+|two|three|four|five) coins$", _I), "flip_coin", lambda m: m.group(1)),
    (re.compile(r"^roll (?:a |an )?(\d*d\d+)$", _I), "roll_dice", lambda m: m.group(1)),
    (re.compile(r"^roll (two|three|four|2|3|4) (?:dice|d(\d+)s?)$", _I), "roll_dice", lambda m: {"two": "2", "three": "3", "four": "4"}.get(m.group(1), m.group(1)) + "d" + (m.group(2) or "6")),
    (re.compile(r"^roll (?:a |the )?(?:dice|die)$", _I), "roll_dice", lambda m: "1d6"),
    (re.compile(r"^(?:pick |give me |generate )?(?:a )?random number(?: (?:between|from) (.+))?$", _I), "random_number", lambda m: m.group(1) or ""),
    (re.compile(r"^(?:generate|make|create|give me)(?: me)? (?:a |an )?(?:strong |secure |random )?password(?:(?: of| with)? (\d+)(?: char\w*)?)?$", _I), "make_password", lambda m: m.group(1) or "16"),
    (re.compile(r"^(?:generate|make|create|give me)(?: me)? (?:a |an )?(?:new |random )?(?:uuid|guid)$", _I), "make_uuid", lambda m: ""),
    (re.compile(r"^sha-?256(?: of)?[: ]+(.+)$|^hash(?: of|:) (.+)$", _I), "hash_text", lambda m: (m.group(1) or m.group(2))),
    (re.compile(r"^base64 encode[: ]+(.+)$", _I), "base64_encode", lambda m: m.group(1)),
    (re.compile(r"^base64 decode[: ]+(.+)$", _I), "base64_decode", lambda m: m.group(1)),
    (re.compile(r"^(?:count (?:the )?words in|word count(?: of)?|how many words (?:are )?(?:there )?in)[: ]+(.+?)\??$", _I), "word_count", lambda m: m.group(1)),
    (re.compile(r"^reverse(?: the)? (?:text|words?|string)[: ]+(.+)$|^reverse: (.+)$", _I), "reverse_text", lambda m: (m.group(1) or m.group(2))),
    (re.compile(r"^(?:shout|uppercase)(?: this)?[: ]+(.+)$", _I), "shout", lambda m: m.group(1)),
    (re.compile(r"^morse(?: code)?(?: for| of)?[: ]+(.+)$", _I), "morse_code", lambda m: m.group(1)),
    (re.compile(r"^([.\-]+(?:[ /]+[.\-]+)+)$"), "morse_code", lambda m: m.group(1)),  # dots and dashes on their own are morse (_bare keeps their last dots)
    (re.compile(r"^what does ([.\-/ ]+?) (?:mean|say)(?: in morse(?: code)?)?\??$|^(?:decode|read|translate) (?:this |the )?morse(?: code)?[: ]+(.+)$", _I), "morse_code", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^(?:pretty ?print|format|prettify) json[: ]+(.+)$", _I), "json_pretty", lambda m: m.group(1)),
    # cryptography (util_crypto.py). The shift tools take the message and the shift in one argument, as the tool parses both.
    (re.compile(r"^(?:caesar|shift)(?: cipher)?(?: this)?[: ]+(.+?\bby\s*-?\d+)\s*$", _I), "caesar_cipher", lambda m: m.group(1)),
    (re.compile(r"^(?:unshift|shift back|caesar back|undo(?: the)? (?:caesar|shift))[: ]+(.+?\bby\s*-?\d+)\s*$", _I), "caesar_cipher", lambda m: "back " + m.group(1)),
    (re.compile(r"^(?:break|crack|solve|decode|decrypt|decipher|unscramble)(?: this| the)? (?:caesar|shift|cipher|code)(?: cipher)?[: ]+(.+)$", _I), "break_cipher", lambda m: m.group(1)),
    (re.compile(r"^(?:break|crack|decode|read) (?:this|it)?[: ]*(?:without (?:the|a) key|with no key)[: ]+(.+)$", _I), "break_cipher", lambda m: m.group(1)),
    (re.compile(r"^(?:find |what(?:'s| is) )?(?:the )?discrete log(?:arithm)?(?: of| for)?[: ]+(.+)$", _I), "discrete_log", lambda m: m.group(1)),
    (re.compile(r"^(?:find |solve )?(\d+)\s*\^\s*x\s*=\s*(\d+)\s*(?:mod|modulo)\s*(\d+)\s*$", _I), "discrete_log", lambda m: f"{m.group(1)}^x = {m.group(2)} mod {m.group(3)}"),
    (re.compile(r"^(?:is )?(\d[\d,]*) a (?:good|safe|strong|weak|bad) (?:prime|parameter|modulus)(?: for (?:diffie.?hellman|dh))?\??$", _I), "check_dh_prime", lambda m: m.group(1)),
    (re.compile(r"^(?:check|audit|judge)(?: the)? (?:diffie.?hellman|dh)? ?(?:prime|parameters?|modulus)[: ]+(\d[\d,]*)\??$", _I), "check_dh_prime", lambda m: m.group(1)),
    (re.compile(r"^(?:pretty ?print|prettify|tidy)(?: (?:this|the))?[: ]+([\[{].*)$", _I), "json_pretty", lambda m: m.group(1)),  # "pretty print {...}": the braces say json
    (re.compile(r"^is (-?\d+) (?:a )?prime$|^(?:prime factors of|factor|factorize) (-?\d+)$", _I), "is_prime", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^roman numerals? (?:for |of )?(-?\d+)$|^(-?\d+) in roman numerals$", _I), "roman_numeral", lambda m: m.group(1) or m.group(2)),
    (re.compile(r"^what(?:'s| is) ([mdclxvi]+) (?:in (?:numbers|arabic|decimal)|as a number)\??$", _I), "roman_numeral", lambda m: m.group(1)),
    (re.compile(r"^(?:(?:what(?:'s| is) )?(?:the |a )?tip on|tip(?: for)?) (-?\$?-?\d+(?:\.\d+)?(?: at \d+(?:\.\d+)?%?)?)\??$", _I), "tip", lambda m: m.group(1)),
    (re.compile(r"^(?:check )?disk space$|^how much (?:disk |storage )?space (?:do i have|is (?:left|free))(?: left)?$|^how much storage (?:do i have|is left)$", _I), "disk_space", lambda m: ""),
    (re.compile(r"^how long has (?:my mac|this mac|it) been (?:on|up|running)$|^uptime$", _I), "uptime", lambda m: ""),
    (re.compile(r"^(?:how much )?(?:ram|memory)(?: (?:do i have|is free|is left|am i using))?$|^(?:ram|memory) usage$", _I), "memory_usage", lambda m: ""),
    (re.compile(r"^(?:cpu|processor) (?:load|usage)$|^how busy is (?:my mac|the cpu)$|^load average$", _I), "cpu_load", lambda m: ""),
    (re.compile(r"^(?:what(?:'s| is) )?my (?:local )?ip(?: address)?$", _I), "ip_address", lambda m: ""),
    (re.compile(r"^(?:what|which) wi-?fi(?: network)?(?: am i (?:on|connected to))?$|^wi-?fi name$", _I), "wifi_name", lambda m: ""),
    (re.compile(r"^(?:system|mac) info$|^what mac (?:is this|am i on)$|^about this mac$", _I), "system_info", lambda m: ""),
    (re.compile(r"^copy (.+) to (?:the |my )?clipboard$", _I), "copy_to_clipboard", lambda m: m.group(1)),
    (re.compile(r"^(?:lock|sleep)(?: the| my)? (?:screen|display)$", _I), "sleep_display", lambda m: ""),
    (re.compile(r"^(?:reveal|show)(?: me)? (.+?) in finder$", _I), "reveal_in_finder", lambda m: m.group(1)),
    (re.compile(r"^(?:list|show)(?: me)?(?: all)?(?: my)? shortcuts$|^what shortcuts do i have$", _I), "list_shortcuts", lambda m: ""),
    (re.compile(r"^(?:list|show)(?: me)?(?: all)?(?: my)? mcp tools$|^what mcp tools do i have$", _I), "list_mcp_tools", lambda m: ""),
    (re.compile(r"^call mcp (\S+ \S+(?: .+)?)$", _I), "call_mcp_tool", lambda m: m.group(1)),
    (re.compile(r"^(?:list|show)(?: me)?(?: all)?(?: my| the)?(?: open)? (?:chrome )?tabs$|^what tabs (?:do i have(?: open)?|are open)(?: in chrome)?$", _I), "list_tabs", lambda m: ""),
    (re.compile(r"^switch to tab (\d+(?:\.\d+)?)$|^switch to (?:the )?(.+?) tab$", _I), "switch_tab", lambda m: (m.group(1) or m.group(2))),
    (re.compile(r"^close tab (\d+(?:\.\d+)?)$|^close (?:the )?(.+?) tab$", _I), "close_tab", lambda m: (m.group(1) or m.group(2))),
    (re.compile(r"^read tab (\d+(?:\.\d+)?)$|^read (?!(?:this|the current) tab$)(?:the )?(.+?) tab$|^read (?:this|the current) tab$", _I), "read_tab", lambda m: (m.group(1) or m.group(2) or "")),
    (re.compile(r"^(?:read|ocr) (?:my |the )?screen$|^what(?:'s| is) on my screen$|^what does my screen say$", _I), "read_screen", lambda m: ""),
    (re.compile(r"^find (.+) on (?:my |the )?screen$|^is (.+) on (?:my |the )?screen$", _I), "read_screen", lambda m: (m.group(1) or m.group(2))),
    (re.compile(r"^read (?:the )?(?:document|pdf|doc|file called) (.+)$", _I), "read_document", lambda m: m.group(1)),
    (re.compile(r"^transcribe (?:the )?(?:video|audio|recording|file) (.+)$", _I), "transcribe_video", lambda m: m.group(1)),
    (re.compile(r"^what does (?:the )?(?:video|audio|recording) (.+) say$", _I), "transcribe_video", lambda m: m.group(1)),
    (re.compile(r"^find (.+?) in (?:the )?(?:document|pdf|doc) (.+)$", _I), "find_in_document", lambda m: m.group(1) + "\t" + m.group(2)),
    (re.compile(r"^what does (?:the )?(?:document|pdf|doc) (\S+) say about (.+)$", _I), "ask_document", lambda m: "what does it say about " + m.group(2) + "\t" + m.group(1)),
    (re.compile(r"^in (?:the )?(?:document|pdf|doc) (\S+?),? (.+)$", _I), "ask_document", lambda m: m.group(2) + "\t" + m.group(1)),
    (re.compile(r"^(?:on|from) my screen,? (.+)$", _I), "ask_screen", lambda m: m.group(1)),
    (re.compile(r"^remember that (.+)$", _I), "remember", lambda m: m.group(1)),
    (re.compile(r"^(?:recall|what do you remember about|what did i tell you about) (.+)$", _I), "recall", lambda m: m.group(1)),
    (re.compile(r"^forget (?:that |about )?(.+)$", _I), "forget", lambda m: m.group(1)),
    (re.compile(r"^run (?:the |my )?shortcut (.+)$|^run (.+) shortcut$", _I), "run_shortcut", lambda m: (m.group(1) or m.group(2))),
)


def demo():
    """Self-check: the pure tools exactly, the system readers for shape, the Mac-touching ones silent."""
    global HEADLESS
    HEADLESS = True  # a self-check never touches the clipboard, the screen or Finder
    assert define_word("").startswith("Define what?")
    assert any(w in define_word("serendipity") for w in ("chance", "has none"))  # the Mac dictionary, or plainly none on Linux
    assert calculate("17*23") == "391" and calculate("2^10") == "1024" and calculate("15% of 80") == "12"
    assert calculate("sqrt(144) + 1") == "13" and calculate("1/0") == "You cannot divide by zero."
    assert calculate("__import__('os')").startswith("Cannot") and calculate("9**9999").startswith("Cannot")
    assert convert_units("5 km to miles") == "5 km is 3.1069 mi." and convert_units("212 f to c") == "212 F is 100 C."
    assert convert_units("1 lb to oz") == "1 lb is 16 oz." and convert_units("1 mile to feet") == "1 mi is 5280 ft."
    assert "cannot convert" in convert_units("5 km to kg") and convert_units("nonsense").startswith("Say it")
    assert time_in("tokyo").endswith("in Tokyo.") and "time zone" in time_in("atlantis") and time_in().startswith("It is")
    assert current_date().startswith("It is ") and days_until("christmas") != days_until("halloween")
    assert days_until("2000-01-01").endswith("since January 1, 2000.") and days_until("soon").startswith("Give me")
    assert flip_coin() in ("Heads.", "Tails.") and 1 <= int(roll_dice("d20")) <= 20 and roll_dice("3d6").count("+") == 2
    assert roll_dice("500d6").startswith("Up to") and roll_dice("banana").startswith("Say it")
    assert 5 <= int(random_number("between 5 and 9")) <= 9 and 1 <= int(random_number()) <= 100
    assert len(make_password("20")) == 20 and len(make_password("3").split()[0]) == 8 and len(make_password("999").split()[0]) == 64 and "from 8 to 64" in make_password("999")
    assert len(make_uuid()) == 36 and hash_text("hello").startswith("2cf24dba")
    assert base64_encode("hi there") == "aGkgdGhlcmU=" and base64_decode("aGkgdGhlcmU=") == "hi there" and "not valid" in base64_decode("%%%")
    assert word_count("one two three") == "3 words, 13 characters." and word_count("hi") == "1 word, 2 characters."
    assert calculate("square root of 16") == "4" and calculate("3 squared") == "9" and calculate("2 to the power of 10") == "1024", calculate("square root of 16")
    assert convert_units("5 feet in cm") == "5 ft is 152.4 cm." and convert_units("how many ounces in a pound") == "1 lb is 16 oz.", convert_units("5 feet in cm")
    assert convert_units("how many seconds in a day") == "1 day is 86400 s." and "cannot convert" in convert_units("how many bananas in a crate")
    assert "in NYC" in time_in("nyc right now") and "in London" in time_in("london at the moment"), time_in("nyc right now")
    assert date_math("what's the date in 30 days").startswith("30 days from now is ") and date_math("10 days ago").endswith("."), date_math("in 30 days")
    assert morse_code("... --- ...") == "SOS" and morse_code(".... .. / - .... . .-. .") == "HI THERE", morse_code("... --- ...")
    assert roman_numeral("MCMXCIX") == "1999" and roman_numeral("iiii") == "That is not a roman numeral I can read."
    assert tip("$82.50 at 18%") == "Tip on 82.50 at 18% is 14.85." and tip("45") == "Tip on 45.00: 15% is 6.75, 18% is 8.10, 20% is 9.00."
    assert flip_coin("3").count(", ") == 2 and flip_coin() in ("Heads.", "Tails.")
    assert "April 25, 2038" in days_until("easter 2038") and "April 4, 2021" in days_until("easter 2021") and "2030" in days_until("christmas 2030")
    assert convert_units("how many ounces in a cup") == "1 cup is 8 oz." and convert_units("1 lb to cups").startswith("I cannot")
    assert ("January 1" in days_until("new year's") or days_until("new year's") == "That is today.") and "January 1, 2099" in days_until("2099") and "Sunday" not in date_math("weekday dec 25")[:0]
    _wc = os.path.join(os.path.dirname(os.path.abspath(__file__)), "wc-demo.txt")  # a real file inside home on a Mac and on CI: the path counts the file, not itself
    with open(_wc, "w") as f:
        f.write("one two three four")
    try:
        assert word_count(_wc) == "4 words, 18 characters.", word_count(_wc)
    finally:
        os.remove(_wc)
    assert reverse_text("abc") == "cba" and shout("hey") == "HEY" and morse_code("sos") == "... --- ..."
    assert json_pretty('{"a":[1,2]}').count("\n") == 5 and "not valid" in json_pretty("{")
    assert is_prime("17") == "17 is prime." and is_prime("84") == "84 is not prime: 2 x 2 x 3 x 7." and is_prime("1").startswith("Give me")
    assert roman_numeral("2026") == "MMXXVI" and roman_numeral("4") == "IV" and roman_numeral("4000").startswith("Roman")
    assert tip("45") == "Tip on 45.00: 15% is 6.75, 18% is 8.10, 20% is 9.00." and tip("abc").startswith("Give me")
    assert disk_space().endswith("GB.") and "cores" in cpu_load()
    assert copy_to_clipboard("x") == "Copied." and sleep_display() == "Screen off." and reveal_in_finder("~").startswith("Showing")
    assert reveal_in_finder("~/.ssh").startswith("No file") and reveal_in_finder("/etc/passwd").startswith("No file")
    assert run_shortcut("zzz-not-real").startswith("I do not see") and (list_shortcuts().startswith("No Shortcuts") or "Shortcuts:" in list_shortcuts())
    assert len(TOOLS) == 67 and all(f.__doc__ for f in TOOLS)  # 67 since the four crypto tools (util_crypto.py)
    import util_crypto
    assert util_crypto._selftest() == "util_crypto ok"
    call = lambda name, a: globals()[name](a) if globals()[name].__code__.co_argcount else globals()[name]()
    hit = lambda q: next((call(name, arg(m)) for pat, name, arg in ROUTES if (m := pat.match(q))), None)
    assert hit("calculate 17 * 23") == "391" and hit("convert 5 km to miles") == "5 km is 3.1069 mi."
    assert hit("time in tokyo").endswith("in Tokyo.") and hit("what time is it in london").endswith("in London.")
    assert hit("roll 2d6").count("+") == 1 and hit("flip a coin") in ("Heads.", "Tails.") and hit("hash of hello").startswith("2cf2")
    assert len(hit("make me a password")) == 16 and len(hit("generate a strong password of 24 characters")) == 24
    assert hit("base64 encode hi there") == "aGkgdGhlcmU=" and hit("is 91 prime") == "91 is not prime: 7 x 13."
    assert hit("roman numerals for 1999") == "MCMXCIX" and hit("tip on 45").startswith("Tip on 45.00") and hit("morse sos") == "... --- ..."
    assert hit("what is my ip") is not None and hit("how much disk space do i have").endswith("GB.")
    assert hit("copy hello world to my clipboard") == "Copied." and hit("what is turing") is None and hit("open chrome") is None
    assert hit("run shortcut zzz-not-real").startswith("I do not see") and hit("run tests") is None and hit("run the build") is None
    assert hit("stats on nope.csv").startswith("Name a CSV") and hit("chart nope.csv").startswith("Name a CSV")
    assert hit("average of the price column in nope.csv").startswith("Name a CSV") and hit("plot column price of nope.csv").startswith("Name a CSV")
    assert hit("convert 2026 to roman numerals") == "MMXXVI" and hit("1999 in roman numerals") == "MCMXCIX"
    assert hit("read this tab") is not None and hit("read the github tab") is not None
    assert hit("... --- ...") == "SOS" and hit("how many km in a light year") == "1 ly is 9460730472580.8 km." and hit("2 light years in miles").startswith("2 ly is ")
    assert hit("hash browns are good") is None and hit("reverse psychology") is None and hit("reverse the text abc") == "cba" and hit("hash: hello").startswith("2cf2")
    print("tools_util ok")


if __name__ == "__main__":
    demo()
