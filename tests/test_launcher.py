"""gui/launcher.sh: the packaged app's first-run setup, run for real against a mocked HOME with a pretend uv, so no network.
The real download is tests/first_run_mac.py, on GitHub's Macs.

Run: python3 tests/test_launcher.py
"""
import json
import os
import shutil
import subprocess
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCHER = os.path.join(REPO, "gui", "launcher.sh")
UV = """#!/bin/sh
echo "$1" >> "$HOME/calls"
[ ! -f "$HOME/offline" ] || exit 1
if [ "$1" = venv ]; then
    for D; do :; done
    mkdir -p "$D/bin"; printf '#!/bin/sh\necho started\n' > "$D/bin/python3"; chmod +x "$D/bin/python3"
fi
"""


class Setup(unittest.TestCase):
    """Once on a new Mac, once more when what she needs changes, and never a half-made env left in use."""

    def setUp(self):
        """A pretend app, an empty home and a uv that only writes down what it was asked."""
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.app, self.sup = os.path.join(self.home, "Resources"), os.path.join(self.home, "Library", "Application Support", "Samantha")
        os.makedirs(os.path.join(self.app, "app"))
        os.makedirs(self.sup)
        shutil.copy(LAUNCHER, self.app)
        self.needs("mlx-lm\n")
        with open(LAUNCHER) as f:
            version = f.read().split("\nUV=")[1].split("\n")[0]
        self.uv = os.path.join(self.sup, "uv-" + version)
        with open(self.uv, "w") as f:
            f.write(UV)
        os.chmod(self.uv, 0o755)

    def needs(self, text):
        """What requirements.txt says."""
        with open(os.path.join(self.app, "app", "requirements.txt"), "w") as f:
            f.write(text)

    def launch(self, *args, **env):
        """(what the launcher printed, how often uv has run so far, its exit code)."""
        r = subprocess.run(["sh", os.path.join(self.app, "launcher.sh"), *args], env=dict(os.environ, HOME=self.home, **env), capture_output=True, text=True)
        calls = os.path.join(self.home, "calls")
        if not os.path.exists(calls):
            return r.stdout, 0, r.returncode
        with open(calls) as f:
            return r.stdout, len(f.readlines()), r.returncode

    def test_a_new_mac_sets_up_once(self):
        """Progress, then done, then her; the next launch goes straight to her. macOS's own python3 is never asked for."""
        self.assertEqual(self.launch("--check"), ("needs setup\n", 0, 0))
        out, calls, code = self.launch()
        self.assertEqual((calls, code), (2, 0))
        lines = out.splitlines()
        self.assertEqual(lines[-1], "started")
        said = [json.loads(line)["working"] for line in lines[:-1]]
        self.assertTrue(all(s.startswith("Setting up") for s in said), said)  # the app shows those as progress, not as chat
        self.assertEqual(said[-1], "Setting up: done")
        self.assertEqual(self.launch(), ("started\n", 2, 0))
        self.assertEqual(self.launch("--check")[0], "ready\n")

    def test_the_old_env_is_replaced(self):
        """The venv earlier versions made on macOS's Python goes, but only once the new one works."""
        old = os.path.join(self.sup, "venv")
        os.makedirs(old)
        open(os.path.join(self.home, "offline"), "w").close()
        self.assertEqual(self.launch()[2], 75)
        self.assertTrue(os.path.isdir(old))
        os.remove(os.path.join(self.home, "offline"))
        self.assertEqual(self.launch()[2], 0)
        self.assertFalse(os.path.exists(old))

    def test_a_failed_setup_says_so_and_can_be_tried_again(self):
        """A reason in the chat and exit 75, which the app does not restart by itself; back online, it works."""
        open(os.path.join(self.home, "offline"), "w").close()
        out, _, code = self.launch()
        self.assertEqual(code, 75)
        self.assertIn("couldn't finish setting up", json.loads(out.splitlines()[-1])["answer"])
        self.assertNotIn("started", out)
        os.remove(os.path.join(self.home, "offline"))
        self.assertIn("started", self.launch()[0])

    def test_an_update_offline_starts_with_what_she_has(self):
        """New needs run setup again; with no network the working env is kept and the next launch tries again."""
        self.launch()
        self.needs("mlx-lm\nmlx-vlm\n")
        open(os.path.join(self.home, "offline"), "w").close()
        out, before, code = self.launch()
        self.assertEqual(code, 0)
        self.assertIn("started", out)
        os.remove(os.path.join(self.home, "offline"))
        out, after, _ = self.launch()
        self.assertGreater(after, before)
        self.assertEqual(self.launch(), ("started\n", after, 0))

    def test_a_wrong_download_is_never_run(self):
        """A uv that is not the pinned file fails its checksum: nothing is installed."""
        os.remove(self.uv)
        fake = os.path.join(self.home, "fake.tgz")
        with open(fake, "w") as f:
            f.write("not uv")
        out, calls, code = self.launch(SAMANTHA_UV_URL="file://" + fake)
        self.assertEqual((calls, code), (0, 75))
        self.assertFalse(os.path.exists(self.uv))


if __name__ == "__main__":
    unittest.main()
