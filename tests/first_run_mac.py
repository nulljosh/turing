"""The Mac app's first run as a stranger gets it: the packaged layout, macOS's own python3, an empty home, then real questions
sent while she is still setting up. Every question must be answered in time; if one is not, her threads are printed.
Downloads her packages, so it runs on GitHub's Macs (.github/workflows/first-run.yml), not in the test suite.

Run: python3 tests/first_run_mac.py [seconds for setup] [seconds per question]
"""
import json
import os
import queue
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASKS = ["hello", "what is the capital of france", "what is 12 times 9", "how do you work", "why is the sky blue",
        "write me a short poem about rain", "write a python function that adds two numbers"]


def package(to):
    """The layout gui/package.sh ships, without the window."""
    app = os.path.join(to, "app")
    os.makedirs(os.path.join(app, "docs"))
    shutil.copytree(os.path.join(REPO, "app"), os.path.join(app, "app"), ignore=shutil.ignore_patterns("__pycache__"))
    for name in ("requirements.txt", "VERSION"):
        shutil.copy(os.path.join(REPO, name), app)
    shutil.copy(os.path.join(REPO, "docs", "FAQ.md"), os.path.join(app, "docs"))
    shutil.copy(os.path.join(REPO, "gui", "launcher.sh"), to)
    return os.path.join(to, "launcher.sh")


def main(setup=600, each=120):
    """0 when every question was answered in time."""
    work = tempfile.mkdtemp()
    home = os.path.join(work, "home")
    os.makedirs(home)
    env = {"HOME": home, "PATH": "/usr/bin:/bin:/usr/sbin:/sbin", "PYTHONFAULTHANDLER": "1", "TMPDIR": work}  # what Finder gives an app
    env.update({k: v for k, v in os.environ.items() if k.startswith("SAMANTHA_")})
    log = os.path.join(work, "err.log")
    began = time.time()
    with open(log, "w") as err:
        p = subprocess.Popen([package(os.path.join(work, "Resources"))], env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=err, text=True, bufsize=1)
    lines = queue.Queue()

    def read():
        """Her lines, then None when she is gone."""
        for line in p.stdout:
            lines.put(line)
        lines.put(None)
    threading.Thread(target=read, daemon=True).start()
    slow = 0
    for n, ask in enumerate(ASKS):
        p.stdin.write(json.dumps({"ask": ask}) + "\n")
        sent, limit = time.time(), each + (0 if n else setup)
        while True:
            try:
                line = lines.get(timeout=max(0.1, sent + limit - time.time()))
            except queue.Empty:
                line = None
            if line is None:
                print(f"FAIL {ask!r}: no answer in {limit}s, running: {p.poll() is None}", flush=True)
                if p.poll() is None:
                    p.send_signal(signal.SIGABRT)  # faulthandler writes every thread to err.log
                    time.sleep(3)
                    p.kill()
                with open(log) as f:
                    print(f.read()[-9000:])
                subprocess.run([os.path.join(home, "Library/Application Support/Samantha/env/bin/python3"), "-c", "import importlib.metadata as m; print(sorted(d.name+d.version for d in m.distributions()))"], check=False)
                return 1
            print(f"{time.time() - began:6.1f}s {line.strip()[:240]}", flush=True)
            if '"answer"' in line:
                print(f"   ok {ask!r} in {time.time() - sent:.1f}s", flush=True)
                slow = max(slow, time.time() - sent if n else 0)
                break
            if '"confirm"' in line:
                p.stdin.write('{"yes": false}\n')
    p.kill()
    with open(log) as f:
        print(f.read()[-2500:])
    print(f"first run ok, slowest answer after setup {slow:.0f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main(*map(int, sys.argv[1:])))
