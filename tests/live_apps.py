"""She uses real software on a real machine, in CI only (it opens windows): Notepad on Windows, TextEdit on a Mac, a
browser window on Linux and a Mac. Leaves pictures in shots/. A Mac runner that will not allow Accessibility skips TextEdit,
which is not a pass, and still does the website."""
import ctypes
import io
import json
import os
import shutil
import subprocess
import sys
import time
from unittest import mock

if not os.environ.get("CI"):
    sys.exit("This opens windows and types in them. It only runs in CI.")
os.environ.pop("SAMANTHA_HEADLESS", None)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import desktop  # noqa: E402
import tools  # noqa: E402
import tools_navigate as nav  # noqa: E402

desktop.install()
os.makedirs("shots", exist_ok=True)


def shot(name):
    """A picture of the whole screen."""
    saved = tools.TOOLS["screenshot"]()
    print(saved)
    path = saved.removeprefix("Saved ").rstrip(".")
    if os.path.exists(path):
        shutil.move(path, os.path.join("shots", name + ".png"))


def film(name):
    """Starts recording the screen to shots/<name>.mp4 when ffmpeg is here, and returns what stops it. A missing recorder is never a failure."""
    if not shutil.which("ffmpeg"):
        return lambda: print("no ffmpeg, no film")
    source = ["-f", "gdigrab", "-framerate", "15", "-i", "desktop"] if sys.platform == "win32" else ["-f", "x11grab", "-framerate", "15", "-i", os.environ.get("DISPLAY", ":0")]
    camera = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", *source, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                               "-vf", "crop=trunc(iw/2)*2:trunc(ih/2)*2", os.path.join("shots", name + ".mp4")], stdin=subprocess.PIPE)

    def stop():
        """Lets the last frame sit, then ends the film cleanly."""
        time.sleep(1.5)
        try:
            camera.communicate(b"q", timeout=30)
        except (OSError, subprocess.TimeoutExpired):
            camera.kill()
    time.sleep(1)
    return stop


def say(text):
    """One instruction, yes to everything, timed."""
    t = time.time()
    reply = nav.route(text, log=print, confirm=lambda n, a: print("  asked:", n, a) or True)
    print(f"> {text}\n{reply}\n  {time.time() - t:.1f}s", flush=True)
    return reply or ""


def by_sight():
    """"click ..." on a Mac, with TextEdit in front: a menu opens, then she finds her own sentence by reading the
    screen's pixels, clicks it and types there. Each step is checked on the screen, not on what she says."""
    import tools_gui as gui
    if not shutil.which("cliclick"):
        print("SKIP by sight: no cliclick here")
        return
    said = gui.click_text("Format")
    print(said)
    if "Accessibility" in said:
        print("SKIP by sight: this Mac runner does not allow cliclick")
        return
    time.sleep(2)
    menu = [b[0] for b in gui.screen_boxes()]
    shot("textedit-menu")
    assert said.startswith("Clicked") and any("Plain Text" in line for line in menu), (said, menu)
    print(gui.press_key("escape"))
    time.sleep(2)
    left = [b[0] for b in gui.screen_boxes()]
    assert not any("Plain Text" in line for line in left), ("her Escape left the menu open", left)
    said = ""
    for _ in range(6):  # a busy runner takes a while to close the menu
        time.sleep(1)
        lines = gui.screen_boxes()
        seen = gui.find("Hello from Samantha", lines)
        if seen:
            said = gui.click_text("Hello from Samantha")  # she reads the screen again here, and can miss what was just seen (2026-12-27)
            print(said)
            if said.startswith("Clicked"):
                break
    else:
        shot("textedit-not-seen")
    assert seen, ("her sentence is on the screen and she did not see it", [b[0] for b in lines])
    assert said.startswith("Clicked"), said  # never type without the click: an open menu would take the first letters
    time.sleep(1)  # let the click land before the keys: typed too soon, the first letters are lost (seen 2026-12-27)
    print(gui.press_key("end"))
    time.sleep(1)
    print(gui.type_text(" Found by sight."))
    for _ in range(4):
        time.sleep(1)
        after = gui.screen_boxes()
        if gui.find("Found by sight", after):
            break
    shot("textedit-by-sight")
    assert gui.find("Found by sight", after), [b[0] for b in after]
    kill_switch()


def kill_switch():
    """A real Escape on a Mac ends a screen job: the key goes down and up while she asks, the answer is yes, and the
    click still never runs. Only the model is made up; the key, the watcher and the job loop are the real ones."""
    import tools_screen_agent as agent
    quartz = ctypes.CDLL("/System/Library/Frameworks/ApplicationServices.framework/ApplicationServices")
    quartz.CGEventCreateKeyboardEvent.argtypes = [ctypes.c_void_p, ctypes.c_uint16, ctypes.c_bool]
    quartz.CGEventCreateKeyboardEvent.restype = ctypes.c_void_p
    quartz.CGEventPost.argtypes = [ctypes.c_uint32, ctypes.c_void_p]
    plan = {"message": {"role": "assistant", "content": "", "tool_calls": [
        {"function": {"name": "click_text", "arguments": {"target": "Format"}}}]}}
    asked, clicked = [], []

    def click_text(target):
        """Stands in for the real click, and remembers that it ran."""
        clicked.append(target)
        return f"Clicked {target}."

    def confirm(name, args):
        """Escape held for as long as a person holds it, let go, and then a yes."""
        asked.append(name)
        for down in (True, False):
            quartz.CGEventPost(0, quartz.CGEventCreateKeyboardEvent(None, agent.ESCAPE, down))  # 0: where a keyboard's own keys come in
            time.sleep(0.3)
        return True
    with mock.patch.object(agent, "_tools", return_value={"click_text": click_text}), \
            mock.patch("urllib.request.urlopen", side_effect=lambda *a, **k: io.BytesIO(json.dumps(plan).encode())):
        said = agent.screen_task("click Format", confirm=confirm)
    print("Escape during a screen job:", said)
    assert (said, asked, clicked) == (agent.STOPPED, ["click_text"], []), (said, asked, clicked)


def website(name):
    """Two real websites in a real browser window, then the window closes. Filmed on Linux only."""
    os.environ["SAMANTHA_BROWSER_HEADLESS"] = "0"
    got = say("open example.com, click Learn more and look around")
    shot(name + "-browser")
    assert "I can open or press" in got, got
    cut = film("film-" + name) if sys.platform == "linux" else (lambda: None)
    got = say("open wikipedia, search for Alan Turing and tell me when he was born")
    cut()
    assert "1912" in got, got
    nav._live["hands"].b.quit()


words = "Hello from Samantha. She typed this herself."
if sys.platform == "linux":
    website("linux")
else:
    if sys.platform == "win32":  # an empty desktop at a normal size, for the picture
        subprocess.run(["powershell", "-NoProfile", "-Command", "try { Set-DisplayResolution -Width 1920 -Height 1080 -Force } catch {}; (New-Object -ComObject Shell.Application).MinimizeAll()"])
    app = "notepad" if sys.platform == "win32" else "textedit"
    cut = film("film-" + app) if sys.platform == "win32" else (lambda: None)
    got = say(f"open {app} and look around")
    if "Accessibility" in got:
        print("SKIP: this Mac runner does not allow Accessibility, so only the website is checked")
        website("mac")  # her own browser window needs no permission
        sys.exit(0)
    if sys.platform == "darwin":
        say("in textedit, click New Document")
    got = say(f'in {app}, type "{words}" and read it')
    cut()
    shot(app)
    if words not in got and sys.platform == "win32":  # say what Windows does show, or this is a guess
        import app_hands
        for ask in ([*app_hands._helper(), app, "list"], ["powershell", "-NoProfile", "-Command", "Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes;"
                    "[Windows.Automation.AutomationElement]::RootElement.FindAll('Children',[Windows.Automation.Condition]::TrueCondition)|%{\"$($_.Current.ProcessId) $($_.Current.ClassName) $($_.Current.Name)\"};"
                    "Get-Process|?{$_.MainWindowTitle}|%{\"$($_.Id) $($_.ProcessName) $($_.MainWindowTitle)\"}"]):
            done = subprocess.run(ask, capture_output=True, text=True, encoding="utf-8", errors="replace")
            print(done.stdout[:3000], done.stderr[:1500])
    assert words in got, got
    if sys.platform == "darwin":
        by_sight()
        website("mac")
print("ok")
