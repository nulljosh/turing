"""The same words on Windows and Linux. Her tools were written for a Mac; install() swaps in versions that use what the
other system has (the Start menu, PowerShell, xdg-open, playerctl, wpctl), under the same names, so the router, her
picker and the yes-first rule are untouched. A tool with no counterpart says so in a sentence and does nothing: it
never claims something happened. On a Mac install() does nothing at all.

Notes and reminders have no shared app outside a Mac, so she keeps them in ~/Samantha as plain text you can open.
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import time
import webbrowser
from datetime import datetime

WINDOWS = sys.platform == "win32"
FOLDER = os.path.join(os.path.expanduser("~"), "Samantha")
SYSTEM = "Windows" if WINDOWS else "Linux"
# Mac-only by nature: each needs Finder, Mail, Calendar, Shortcuts, AppleScript or Apple's own frameworks
NOT_HERE = ("current_tab", "list_tabs", "switch_tab", "close_tab", "read_tab", "calendar_today", "calendar_tomorrow", "add_event", "free_when", "unread_mail",
            "needs_attention", "morning_brief", "send_email", "complete_reminder", "append_note", "dark_mode", "do_not_disturb", "set_bluetooth",
            "bluetooth_status", "set_brightness", "quit_app", "list_shortcuts", "run_shortcut", "make_shortcut", "read_screen", "ask_screen", "see_screen",
            "see_camera", "click_text", "type_text", "press_key", "transcribe_video", "keep_memory", "join_pdfs", "pdf_pages", "count_pages")


def sh(argv, text=None, timeout=20):
    """Run one fixed command. (worked, output); a command that is not installed is a plain False."""
    try:
        r = subprocess.run(argv, input=text, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    except (OSError, subprocess.SubprocessError):
        return False, ""
    return r.returncode == 0, r.stdout.strip()


def ps(script, **given):
    """Run a fixed PowerShell script. What you said rides in the environment, never inside the script."""
    env = {**os.environ, **{"SAM_" + k.upper(): str(v) for k, v in given.items()}}
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$ErrorActionPreference='Stop';" + script],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=40, env=env)
    except (OSError, subprocess.SubprocessError):
        return False, ""
    return r.returncode == 0, r.stdout.strip()


def first(*commands, text=None):
    """The first of several commands that works here: Linux desktops differ. (worked, output)."""
    for argv in commands:
        if shutil.which(argv[0]):
            ok, out = sh(argv, text=text)
            if ok:
                return True, out
    return False, ""


def apps():
    """The programs on this computer: lower case name to (name, how to start it)."""
    found = {}
    if WINDOWS:
        ok, out = ps("Get-StartApps | Select-Object Name, AppID | ConvertTo-Json -Compress")
        try:
            rows = json.loads(out) if ok and out else []
        except ValueError:
            rows = []
        for row in rows if isinstance(rows, list) else [rows]:
            found.setdefault(row["Name"].lower(), (row["Name"], row["AppID"]))
        return found
    homes = [os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share"), *(os.environ.get("XDG_DATA_DIRS") or "/usr/local/share:/usr/share").split(":"),
             "/var/lib/flatpak/exports/share", "/var/lib/snapd/desktop"]
    for path in (p for h in homes for p in sorted(glob.glob(os.path.join(h, "applications", "*.desktop")))):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                entry = f.read().split("\n[")[0]
        except OSError:
            continue
        name = re.search(r"^Name=(.+)$", entry, re.M)
        if name and not re.search(r"^(?:NoDisplay|Hidden)=true", entry, re.M | re.I):
            found.setdefault(name[1].strip().lower(), (name[1].strip(), path))
    return found


# what people say, for the names each system uses
_SAME = {"calculator": ("calculator", "galculator", "kcalc", "gnome calculator"), "notes": ("sticky notes", "notes", "notepad"), "textedit": ("notepad", "text editor", "gedit", "mousepad", "kate"),
         "text editor": ("text editor", "notepad", "gedit", "mousepad", "kate"), "terminal": ("terminal", "windows terminal", "konsole", "xterm", "command prompt"),
         "chrome": ("google chrome", "chromium", "chromium web browser"), "finder": ("files", "file explorer"), "files": ("files", "file explorer", "dolphin", "thunar"),
         "settings": ("settings", "system settings"), "system settings": ("settings", "system settings"), "vs code": ("visual studio code", "code")}


def app_match(name):
    """The installed program a name means, by its own spelling, or None."""
    here, key = apps(), re.sub(r"^(?:the |my )|(?: app)$", "", name.strip().lower())
    for want in (key, *_SAME.get(key, ())):
        if want in here:
            return here[want][0]
    return next((here[n][0] for n in sorted(here) if key and n.startswith(key)), None)


def open_app(name):
    """Open an installed program by name."""
    match = app_match(name)
    if not match:
        return f"No app called {name!r} on this computer."
    how = apps()[match.lower()][1]
    ok = ps("Start-Process ('shell:AppsFolder\\' + $env:SAM_ID)", id=how)[0] if WINDOWS else \
        first(["gio", "launch", how], ["gtk-launch", os.path.basename(how)])[0]
    return f"Opened {match}." if ok else f"I found {match}, but it would not start."


def _browse(url):
    """Open an address in your own browser. True when one took it."""
    try:
        return webbrowser.open(url)
    except webbrowser.Error:
        return False


def open_url(target):
    """Open a website in your browser. Returns no page contents. Takes a URL, a bare domain, or a known site name."""
    import tools
    url = tools._url(target)
    if not url:
        return web_search(target)
    return f"Opened {url} in your browser." if _browse(url) else f"I could not find a browser to open {url}."


def web_search(query):
    """Open a web search in your browser. A question is also answered, with its source."""
    import tools
    if not query.strip():
        return "Search for what? Give me a few words."
    opened = f"Searching for {query!r} in your browser." if _browse(tools.search_url(query)) else "I could not find a browser to search in."
    answer = tools.search_answer(query)
    return f"{answer}\n{opened}" if answer else opened


def screenshot():
    """Take a screenshot of the screen and return the file path."""
    import tools_image
    path = tools_image.output("samantha-shot.png")
    if WINDOWS:
        ok = ps("Add-Type -AssemblyName System.Windows.Forms,System.Drawing;$b=[Windows.Forms.SystemInformation]::VirtualScreen;$i=New-Object Drawing.Bitmap $b.Width,$b.Height;"
                "$g=[Drawing.Graphics]::FromImage($i);$g.CopyFromScreen($b.Location,[Drawing.Point]::Empty,$b.Size);$i.Save($env:SAM_PATH)", path=path)[0]
    else:
        ok = first(["gnome-screenshot", "-f", path], ["spectacle", "-b", "-n", "-o", path], ["grim", path], ["scrot", "-o", path], ["import", "-window", "root", path])[0]
    return f"Saved {path}." if ok and os.path.exists(path) else "I could not take a picture of this screen." + ("" if WINDOWS else " Installing gnome-screenshot, grim or scrot fixes that.")


def clipboard():
    """Read what is on the clipboard."""
    out = ps("Get-Clipboard -Raw")[1] if WINDOWS else first(["wl-paste", "-n"], ["xclip", "-selection", "clipboard", "-o"], ["xsel", "-b", "-o"])[1]
    return out[:2000] or "The clipboard is empty."


def copy_to_clipboard(text):
    """Put some text on the clipboard."""
    text = text[:10000]
    if WINDOWS:
        ok = ps("Set-Clipboard -Value $env:SAM_TEXT", text=text)[0]
    else:  # wl-copy and xclip stay alive to serve the clipboard: hold no pipe of theirs, or this waits forever
        ok = False
        for argv in (["wl-copy"], ["xclip", "-selection", "clipboard"], ["xsel", "-b", "-i"]):
            if shutil.which(argv[0]):
                try:
                    ok = subprocess.run(argv, input=text, text=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5).returncode == 0
                except (OSError, subprocess.SubprocessError):
                    ok = False
                if ok:
                    break
    return "Copied." if ok else "I could not reach the clipboard." + ("" if WINDOWS else " Installing wl-clipboard or xclip fixes that.")


# Windows has no command for the volume, so this asks the sound system itself (Core Audio) through a few lines of C#
_AUDIO = r'''Add-Type -TypeDefinition 'using System;using System.Runtime.InteropServices;
[Guid("5CDF2C82-841E-4546-9722-0CF74078229A"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]public interface IVol{int a();int b();int c();int d();int SetLevel(float f,Guid g);int e();int GetLevel(out float f);}
[Guid("D666063F-1587-4E43-81F1-B948E807363F"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]public interface IDev{int Activate(ref Guid i,int c,IntPtr p,[MarshalAs(UnmanagedType.IUnknown)]out object o);}
[Guid("A95664D2-9614-4F35-A746-DE8DB63617E6"),InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]public interface IEnum{int a();int GetDefault(int f,int r,out IDev d);}
[ComImport,Guid("BCDE0395-E52F-467C-8E3D-C4579291692E")]public class Enumr{}
public static class Vol{static IVol V(){IDev d;Marshal.ThrowExceptionForHR(((IEnum)new Enumr()).GetDefault(0,1,out d));Guid g=typeof(IVol).GUID;object o;Marshal.ThrowExceptionForHR(d.Activate(ref g,23,IntPtr.Zero,out o));return (IVol)o;}
public static int Get(){float f;Marshal.ThrowExceptionForHR(V().GetLevel(out f));return (int)Math.Round(f*100);}public static void Set(int n){Marshal.ThrowExceptionForHR(V().SetLevel(n/100f,Guid.Empty));}}';'''


def current_volume():
    """The output volume, or None if it cannot be read."""
    if WINDOWS:
        out = ps(_AUDIO + "[Vol]::Get()")[1]
        return int(out) if out.isdigit() else None
    out = first(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"], ["pactl", "get-sink-volume", "@DEFAULT_SINK@"], ["amixer", "get", "Master"])[1]
    percent, share = re.search(r"(\d+)%", out), re.search(r"Volume: (\d+\.\d+)", out)
    return int(percent[1]) if percent else round(float(share[1]) * 100) if share else None


def set_volume(level):
    """Set the output volume. Takes 0 to 100, or "up" or "down"."""
    step = {"up": 15, "down": -15}.get(str(level).strip().lower())
    now = current_volume() if step else 0
    if now is None:
        return "I cannot reach the sound on this computer."
    n = max(0, min(100, now + step if step else int(float(level))))
    ok = ps(_AUDIO + "[Vol]::Set([int]$env:SAM_N)", n=n)[0] if WINDOWS else \
        first(["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{n}%"], ["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{n}%"], ["amixer", "set", "Master", f"{n}%"])[0]
    return f"Volume at {n}." if ok else "I cannot reach the sound on this computer."


def battery():
    """Battery or power status of this computer."""
    if WINDOWS:
        out = ps("$b=Get-CimInstance Win32_Battery;if($b){\"$($b.EstimatedChargeRemaining)% $(if($b.BatteryStatus -eq 1){'on battery'}else{'plugged in'})\"}")[1]
        return out + "." if out else "This computer has no battery."
    for spot in sorted(glob.glob("/sys/class/power_supply/BAT*")):
        try:
            with open(spot + "/capacity") as c, open(spot + "/status") as s:
                return f"{c.read().strip()}% {s.read().strip().lower()}."
        except OSError:
            continue
    return "This computer has no battery."


def say(text):
    """Speak text out loud."""
    text = text[:500]
    ok = ps("Add-Type -AssemblyName System.Speech;(New-Object Speech.Synthesis.SpeechSynthesizer).Speak($env:SAM_TEXT)", text=text)[0] if WINDOWS else \
        first(["spd-say", "-w", text], ["espeak-ng", text], ["espeak", text])[0]
    return f"Saying: {text[:80]}" if ok else "I have no voice on this computer." + ("" if WINDOWS else " Installing speech-dispatcher or espeak-ng fixes that.")


def music(command):
    """Control whatever is playing. command is one of: play, pause, next, previous, playing."""
    c = command.strip().lower()
    if c not in ("play", "pause", "next", "previous", "playing"):
        return "Here I can play, pause, skip, go back, or tell you what's playing."
    if WINDOWS:  # the media keys every player listens to
        if c == "playing":
            return "I cannot see what is playing on Windows yet."
        key = {"play": 0xB3, "pause": 0xB3, "next": 0xB0, "previous": 0xB1}[c]
        ok = ps("Add-Type -Namespace W -Name K -MemberDefinition '[DllImport(\"user32.dll\")] public static extern void keybd_event(byte v,byte s,uint f,UIntPtr e);';"
                "[W.K]::keybd_event([int]$env:SAM_K,0,0,[UIntPtr]::Zero);[W.K]::keybd_event([int]$env:SAM_K,0,2,[UIntPtr]::Zero)", k=key)[0]
        return "I pressed the media key for that." if ok else "I could not press the media key."
    if c == "playing":
        return first(["playerctl", "metadata", "--format", "{{title}} by {{artist}}"])[1] or "Nothing is playing."
    ok = first(["playerctl", c])[0]
    return {"play": "Playing.", "pause": "Paused.", "next": "Skipped.", "previous": "Went back one."}[c] if ok else "Nothing here is playing music I can reach (playerctl)."


def notify(message):
    """Show a note on the screen."""
    if WINDOWS:
        return ps("Add-Type -AssemblyName System.Windows.Forms,System.Drawing;$n=New-Object Windows.Forms.NotifyIcon;$n.Icon=[Drawing.SystemIcons]::Information;$n.Visible=$true;"
                  "$n.ShowBalloonTip(8000,'Samantha',$env:SAM_TEXT,'Info');Start-Sleep 9;$n.Dispose()", text=message)[0]
    return first(["notify-send", "Samantha", message])[0]


def timer(minutes):
    """Start a timer. Takes a length of time: "5", "90 seconds", "half an hour". Notifies and speaks when it is done."""
    from tools_apps import duration
    span = duration(minutes)
    if span is None:
        return f"{minutes!r} is not a length of time."
    secs = span * 60
    if not 0 < secs <= 86400:
        return "A timer runs from a second to a day."
    quiet = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}  # no console window
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--ring", str(secs)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **quiet)
    return f"Timer set for {secs / 60:g} minutes." if secs >= 60 else f"Timer set for {secs:g} seconds."


def _keep(name, line):
    """Add a line to one of her files in ~/Samantha."""
    os.makedirs(FOLDER, exist_ok=True)
    with open(os.path.join(FOLDER, name), "a", encoding="utf-8") as f:
        f.write(line.replace("\n", " ") + "\n")


def _lines(name):
    """The lines of one of her files, [] before there is one."""
    try:
        with open(os.path.join(FOLDER, name), encoding="utf-8") as f:
            return [l.strip() for l in f if l.strip()]
    except OSError:
        return []


def new_note(text):
    """Write a note down in ~/Samantha/notes.txt."""
    _keep("notes.txt", f"{datetime.now():%Y-%m-%d %H:%M}  {text}")
    return f"Noted: {text[:80]}\nIt is in Samantha/notes.txt in your home folder."


def search_notes(query):
    """Search your notes in ~/Samantha/notes.txt."""
    hits = [l for l in _lines("notes.txt") if query.strip().lower() in l.lower()]
    return "\n".join(hits[:10]) or f"No notes mention {query.strip()!r}."


def new_reminder(text):
    """Add a reminder. With a time today or tomorrow she shows it then; every one is kept in ~/Samantha/reminders.txt."""
    from tools_apps import _when
    title, due, why = _when(text.strip())
    if why:
        return why
    _keep("reminders.txt", (f"{due:%Y-%m-%d %H:%M}  " if due else "") + title)
    if not due:
        return f"I'll keep it: {title[:80]}\nIt is in Samantha/reminders.txt. Give me a time and I will show it then."
    secs = (due - datetime.now()).total_seconds()
    said = f"{title[:80]}, {due:%A %B} {due.day} at {due.hour % 12 or 12}:{due:%M %p}."
    if not 0 < secs <= 86400:
        return f"I wrote it down: {said}\nI can only pop one up within a day, so this one is in Samantha/reminders.txt."
    quiet = {"creationflags": 0x08000000} if WINDOWS else {"start_new_session": True}
    subprocess.Popen([sys.executable, os.path.abspath(__file__), "--ring", str(secs), title[:200]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **quiet)
    return f"I'll remind you: {said}"


def list_reminders(query=""):
    """Your reminders from ~/Samantha/reminders.txt."""
    hits = [l for l in _lines("reminders.txt") if query.strip().lower() in l.lower()]
    return "\n".join(hits[-20:]) or "No reminders."


def reveal_in_finder(path):
    """Show a file or folder in the file manager. Only inside the home folder, never hidden files."""
    from tools_docs import _home_path
    full = _home_path(path)
    if not full:
        return f"No file or folder {path.strip()} I am allowed to show."
    if WINDOWS:
        subprocess.Popen(["explorer", "/select,", full])  # explorer returns 1 even when it worked
        return f"Showing {os.path.basename(full)}."
    return f"Showing {os.path.basename(full)}." if first(["xdg-open", full if os.path.isdir(full) else os.path.dirname(full)])[0] else "I could not open the file manager."


def find_file(name):
    """Find files in the home folder by name. Up to ten, newest first; hidden folders are skipped."""
    name = name.strip().strip("'\"").lower()
    if not name:
        return "Find what? Give me a file name, like report.pdf."
    home, hits, end = os.path.expanduser("~"), [], time.time() + 15
    skip = {"node_modules", "venv", "site-packages", "AppData", "__pycache__"}
    for folder, dirs, files in os.walk(home):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d not in skip]
        hits += [os.path.join(folder, f) for f in files if name in f.lower() and not f.startswith(".")]
        if len(hits) >= 200 or time.time() > end:
            break
    hits = sorted((h for h in hits if os.path.exists(h)), key=os.path.getmtime, reverse=True)[:10]
    return "\n".join("~" + h[len(home):] for h in hits) or f"No file named {name!r} in your home folder."


def trash_file(path):
    """Move a file or folder to the bin (recoverable, never a hard delete), inside the home folder. Asks first."""
    from tools_files import HOME, _home, _short
    full = _home(path)
    if not full or not os.path.exists(full) or full == HOME:
        return f"No file or folder {path.strip()} I am allowed to touch."
    ok = ps("Add-Type -AssemblyName Microsoft.VisualBasic;$p=$env:SAM_PATH;if(Test-Path -LiteralPath $p -PathType Container){[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteDirectory($p,"
            "'OnlyErrorDialogs','SendToRecycleBin')}else{[Microsoft.VisualBasic.FileIO.FileSystem]::DeleteFile($p,'OnlyErrorDialogs','SendToRecycleBin')}", path=full)[0] if WINDOWS else \
        first(["gio", "trash", full], ["trash-put", full])[0]
    if ok and not os.path.exists(full):
        import tools_undo
        tools_undo.note("trashed", full)
    return f"Moved {_short(full)} to the bin." if ok and not os.path.exists(full) else f"I could not move {_short(full)} to the bin, so it is still there."


def sleep_display():
    """Lock the screen."""
    ok = sh(["rundll32.exe", "user32.dll,LockWorkStation"])[0] if WINDOWS else first(["loginctl", "lock-session"], ["xdg-screensaver", "lock"])[0]
    return "Screen locked." if ok else "I could not lock the screen."


def running_apps():
    """The programs with a window open."""
    if WINDOWS:
        out = ps("(Get-Process | Where-Object MainWindowTitle | ForEach-Object { if ($_.Description) { $_.Description } else { $_.ProcessName } } | Sort-Object -Unique) -join ', '")[1]
    else:
        out = ", ".join(sorted({l.split(None, 4)[2].split(".")[-1] for l in first(["wmctrl", "-lx"])[1].splitlines() if len(l.split(None, 4)) > 3}))
    return f"Running: {out}." if out else "I cannot see the open windows here." + ("" if WINDOWS else " Installing wmctrl fixes that.")


def uptime():
    """How long this computer has been on since its last restart."""
    if WINDOWS:
        import ctypes
        ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_uint64
        s = int(ctypes.windll.kernel32.GetTickCount64() // 1000)
    else:
        with open("/proc/uptime") as f:
            s = int(float(f.read().split()[0]))
    d, h, m = s // 86400, s % 86400 // 3600, s % 3600 // 60
    return "Up " + ", ".join(f"{v} {k}{'s' * (v != 1)}" for v, k in ((d, "day"), (h, "hour"), (m, "minute")) if v or k == "minute") + "."


def _memory():
    """(total, free) bytes of memory, or None."""
    if WINDOWS:
        out = ps("$o=Get-CimInstance Win32_OperatingSystem;\"$($o.TotalVisibleMemorySize) $($o.FreePhysicalMemory)\"")[1].split()
        return (int(out[0]) * 1024, int(out[1]) * 1024) if len(out) == 2 else None
    with open("/proc/meminfo") as f:
        kb = dict(re.findall(r"^(\w+):\s+(\d+)", f.read(), re.M))
    return int(kb["MemTotal"]) * 1024, int(kb.get("MemAvailable", 0)) * 1024


def memory_usage():
    """How much memory this computer has and roughly how much is free."""
    got = _memory()
    return f"{got[0] / 2 ** 30:.0f} GB of memory, about {got[1] / 2 ** 30:.1f} GB free." if got else "I cannot read memory here."


def cpu_load():
    """How busy the processor is."""
    if WINDOWS:
        out = ps("(Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average).Average")[1]
        return f"The processor is {float(out):.0f}% busy, on {os.cpu_count()} cores." if out else "I cannot read the processor here."
    return "Load average {:.2f}, {:.2f}, {:.2f} on {} cores.".format(*os.getloadavg(), os.cpu_count())


def ip_address():
    """This computer's address on the local network."""
    import socket
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.0.2.1", 9))  # an address nobody has: nothing is sent, this only asks which way out is
        return s.getsockname()[0]
    except OSError:
        return "No network address. Are you online?"
    finally:
        s.close()


def wifi_name():
    """The Wi-Fi network this computer is on."""
    out = sh(["netsh", "wlan", "show", "interfaces"])[1] if WINDOWS else first(["nmcli", "-t", "-f", "active,ssid", "dev", "wifi"])[1]
    m = re.search(r"^\s*SSID\s*:\s*(.+)$", out, re.M) if WINDOWS else re.search(r"^yes:(.+)$", out, re.M)
    return f"On {m[1].strip()}" if m else "Not on a Wi-Fi network."


def system_info():
    """The system, version and memory of this computer."""
    import platform
    name = f"Windows {platform.release()}" if WINDOWS else (re.search(r'^PRETTY_NAME="?(.+?)"?$', open("/etc/os-release").read(), re.M) or ["", "Linux"])[1] if os.path.exists("/etc/os-release") else "Linux"
    got = _memory()
    return f"{name} on {platform.machine()}" + (f", {got[0] / 2 ** 30:.0f} GB." if got else ".")


SWAPS = (open_app, open_url, web_search, screenshot, clipboard, copy_to_clipboard, set_volume, battery, say, music, timer, new_note, search_notes, new_reminder,
         list_reminders, reveal_in_finder, find_file, trash_file, sleep_display, running_apps, uptime, memory_usage, cpu_load, ip_address, wifi_name, system_info)


def _needs_mac(name, fn):
    """A stand-in with the same arguments that says the tool is Mac-only, and does nothing."""
    said = f"I can't do that on {SYSTEM} yet, only on a Mac. I did nothing."
    if fn.__code__.co_argcount:
        def missing(arg=""):
            """Say it needs a Mac."""
            return said
    else:
        def missing(**_):
            """Say it needs a Mac."""
            return said
    missing.__name__, missing.__doc__ = name, fn.__doc__
    return missing


def install(system=None):
    """On Windows and Linux, put these versions behind the names her router and picker already use. A no-op on a Mac."""
    system = system or sys.platform
    if system == "darwin":
        return False
    import tools
    new = {f.__name__: f for f in SWAPS}
    new.update({n: _needs_mac(n, tools.TOOLS[n]) for n in NOT_HERE if n in tools.TOOLS and n not in new})
    for name, fn in new.items():
        if name in tools.TOOLS:
            tools.TOOLS[name] = fn
            setattr(tools, name, fn)
    tools._app_match, tools.current_volume = app_match, current_volume
    return True


if __name__ == "__main__" and sys.argv[1:2] == ["--ring"]:
    time.sleep(float(sys.argv[2]))
    what = sys.argv[3] if len(sys.argv) > 3 else "Time is up."
    notify(what)
    say(what)
