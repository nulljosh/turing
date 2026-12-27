"""The Mac app's Check for Updates, for real: a signed older download in Applications is told to update, and must end up as the
signed newer one, open. First a download Joshua did not sign is offered, and must be thrown away.
Opens windows and replaces /Applications/Samantha.app, so it runs on GitHub's Macs only (.github/workflows/update.yml).

Run: python3 tests/update_mac.py OLD_ZIP_URL NEW_FOLDER_URL
"""
import os
import plistlib
import queue
import shutil
import subprocess
import sys
import tempfile
import threading
import time

APP = "/Applications/Samantha.app"
BIN = APP + "/Contents/MacOS/SamanthaGUI"
MINE = '=anchor apple generic and identifier "com.heyitsmejosh.samantha.gui" and certificate leaf[subject.OU] = "QMM486NPYC"'


def sh(*cmd):
    """(worked, what it printed)"""
    p = subprocess.run(cmd, capture_output=True, text=True, check=False)
    return p.returncode == 0, (p.stdout + p.stderr).strip()


def version(app=APP):
    """The version an app says it is."""
    with open(os.path.join(app, "Contents", "Info.plist"), "rb") as f:
        return plistlib.load(f)["CFBundleShortVersionString"]


def running():
    """The process numbers of every open copy."""
    return set(sh("/usr/bin/pgrep", "-f", BIN)[1].split())


def update(base, limit=90):
    """Press the menu item, then the button. What she said (nothing when the app closed itself to update), and her process.
    --update goes last: before "-updateFrom URL", macOS takes the URL for a file to open and shows no window."""
    p = subprocess.Popen([BIN, "-updateFrom", base, "-welcomed", "YES", "--update"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
    lines = queue.Queue()

    def read():
        """Her lines, then an empty one when she is gone."""
        for line in p.stdout:
            lines.put(line.strip())
        lines.put("")
    threading.Thread(target=read, daemon=True).start()
    end = time.time() + limit
    while time.time() < end:
        try:
            return lines.get(timeout=1), p
        except queue.Empty:
            if p.poll() is not None:  # this also lets go of her: until then she still counts as running, and the new one waits
                return "", p
    sh("screencapture", "-x", "stuck.png")
    print(sh("sample", str(p.pid), "1")[1][:4000], flush=True)
    return f"no answer in {limit}s", p


def stop(p):
    """Close a copy that did not close itself."""
    p.kill()
    p.wait()


def check(ok, what):
    """Print one result and pass it on."""
    print(("PASS " if ok else "FAIL ") + what, flush=True)
    return ok


def main(old, new):
    """0 when the fake was refused and the real one went in."""
    if not os.environ.get("CI"):
        sys.exit("This replaces /Applications/Samantha.app, so it runs on GitHub only.")
    work = tempfile.mkdtemp()
    for name, url in (("old.zip", old), ("version.txt", new + "/version.txt")):
        subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", os.path.join(work, name), url], check=True)
    with open(os.path.join(work, "version.txt")) as f:
        want = f.read().strip()
    shutil.rmtree(APP, ignore_errors=True)
    subprocess.run(["ditto", "-x", "-k", os.path.join(work, "old.zip"), "/Applications"], check=True)
    had = version()
    good = [check(had != want and sh("codesign", "--verify", "--deep", "--strict", "-R", MINE, APP)[0], f"starts as the signed {had}, {want} is out")]

    fake = os.path.join(work, "fake")
    shutil.copytree(APP, os.path.join(fake, "Samantha.app"), symlinks=True)
    info = os.path.join(fake, "Samantha.app", "Contents", "Info.plist")
    with open(info, "rb") as f:
        plist = plistlib.load(f)
    with open(info, "wb") as f:
        plistlib.dump({**plist, "CFBundleShortVersionString": "99.0"}, f)
    subprocess.run(["codesign", "--force", "--deep", "-s", "-", os.path.join(fake, "Samantha.app")], check=True, capture_output=True)
    subprocess.run(["ditto", "-c", "-k", "--keepParent", os.path.join(fake, "Samantha.app"), os.path.join(fake, "SamanthaGUI.zip")], check=True)
    with open(os.path.join(fake, "version.txt"), "w") as f:
        f.write("99.0\n")
    said, p = update("file://" + fake)
    good.append(check("signed by Joshua" in said and version() == had and p.poll() is None, f"a download he did not sign is thrown away and {had} stays open: {said}"))
    stop(p)

    said, p = update(new)
    if said:
        stop(p)
    else:
        p.wait(timeout=30)
    good.append(check(not said and version() == want, f"{had} became {version()}. She said: {said or 'nothing, she closed to update'}"))
    good.append(check(sh("codesign", "--verify", "--deep", "--strict", "-R", MINE, APP)[0], "the new one is signed by Joshua"))
    ok, why = sh("spctl", "-a", "-vv", "-t", "exec", APP)
    good.append(check(ok, "macOS accepts it: " + why.replace("\n", ", ")))
    end = time.time() + 40
    while not running() - {str(p.pid)} and time.time() < end:
        time.sleep(1)
    time.sleep(5)  # one that crashes as it opens is gone by now
    good.append(check(bool(running() - {str(p.pid)}), "she opened again by herself"))
    sh("screencapture", "-x", "updated.png")
    return 0 if all(good) else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
