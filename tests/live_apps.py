"""She uses real software on a real machine, in CI only (it opens windows): Notepad on Windows, TextEdit on a Mac, a
browser window on Linux. Leaves pictures in shots/. A Mac runner that will not allow Accessibility is a skip, not a pass."""
import os
import shutil
import sys
import time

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


def say(text):
    """One instruction, yes to everything, timed."""
    t = time.time()
    reply = nav.route(text, log=print, confirm=lambda n, a: print("  asked:", n, a) or True)
    print(f"> {text}\n{reply}\n  {time.time() - t:.1f}s", flush=True)
    return reply or ""


words = "Hello from Samantha. She typed this herself."
if sys.platform == "linux":
    os.environ["SAMANTHA_BROWSER_HEADLESS"] = "0"
    got = say("open example.com, click Learn more and look around")
    shot("linux-browser")
    assert "I can open or press" in got, got
    nav._live["hands"].b.quit()
else:
    app = "notepad" if sys.platform == "win32" else "textedit"
    got = say(f"open {app} and look around")
    if "Accessibility" in got:
        print("SKIP: this Mac runner does not allow Accessibility")
        sys.exit(0)
    if sys.platform == "darwin":
        say("in textedit, click New Document")
    got = say(f'in {app}, type "{words}" and read it')
    shot(app)
    assert words in got, got
print("ok")
