"""gui/launcher.sh: the packaged app's first-run setup, a plain sh script so it works with no Xcode
and no Swift toolchain. Runs the real script against a mocked HOME, no network involved (--check
skips the pip install), so this passes on Linux CI the same as on the Mac.

Run: python3 tests/test_launcher.py
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAUNCHER = os.path.join(REPO, "gui", "launcher.sh")


def run_launcher(home):
    """One `sh gui/launcher.sh --check` with HOME pointed at a scratch directory, real stdout/stderr."""
    env = dict(os.environ, HOME=home)
    return subprocess.run(["sh", LAUNCHER, "--check"], env=env, capture_output=True, text=True)


class FirstRun(unittest.TestCase):
    """No venv yet: she says she is setting up, and a real (offline) venv appears once."""

    def setUp(self):
        """A throwaway HOME, cleaned up after, so no test ever touches your real Application Support."""
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.venv = os.path.join(self.home, "Library", "Application Support", "Samantha", "venv")

    def test_missing_venv_shows_setup_and_creates_one(self):
        """A fresh HOME has no venv: the setup line comes first, then a real venv, then launcher ok."""
        self.assertFalse(os.path.exists(self.venv))
        result = run_launcher(self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('{"working": "Setting up Samantha, about two minutes..."}', result.stdout)
        self.assertIn("launcher ok", result.stdout)
        self.assertTrue(os.path.exists(os.path.join(self.venv, "bin", "python3")))

    def test_existing_venv_skips_setup(self):
        """Run it twice: the second run finds the venv already there and says nothing about setting up."""
        run_launcher(self.home)
        result = run_launcher(self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("Setting up Samantha", result.stdout)
        self.assertIn("launcher ok", result.stdout)

    def test_never_installs_requirements_under_check(self):
        """--check proves the env exists without touching pip or the network, even with no requirements.txt around."""
        result = run_launcher(self.home)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("pip", result.stderr.lower())


class Update(unittest.TestCase):
    """An app that needs newer packages than it was installed with fetches them once; a failed fetch never stops her."""

    def setUp(self):
        """A pretend app and an env whose python and pip only write down that they were called."""
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home, ignore_errors=True)
        self.app, bin_ = os.path.join(self.home, "Resources"), os.path.join(self.home, "Library", "Application Support", "Samantha", "venv", "bin")
        self.ready, self.pips = os.path.join(os.path.dirname(bin_), ".ready"), os.path.join(self.home, "pips")
        os.makedirs(os.path.join(self.app, "app"))
        os.makedirs(bin_)
        shutil.copy(LAUNCHER, self.app)
        self.write(os.path.join(self.app, "app", "requirements.txt"), "mlx-lm>=2\n")
        for name, script in (("python3", "echo started"), ("pip", f"echo called >> '{self.pips}'; [ ! -f '{self.home}/offline' ]")):
            self.write(os.path.join(bin_, name), f"#!/bin/sh\n{script}\n")
            os.chmod(os.path.join(bin_, name), 0o755)

    def write(self, path, text):
        """One small file."""
        with open(path, "w") as f:
            f.write(text)

    def launch(self):
        """(what the launcher printed, how often pip has run so far, its exit code)."""
        r = subprocess.run(["sh", os.path.join(self.app, "launcher.sh")], env=dict(os.environ, HOME=self.home), capture_output=True, text=True)
        if not os.path.exists(self.pips):
            return r.stdout, 0, r.returncode
        with open(self.pips) as f:
            return r.stdout, f.read().count("called"), r.returncode

    def test_an_older_env_is_updated_once(self):
        """The empty .ready of earlier versions, or another list, runs pip; the next launch does not."""
        self.write(self.ready, "")
        out, pips, code = self.launch()
        self.assertEqual((pips, code), (1, 0))
        self.assertIn('{"working": "Setting up the update, about a minute..."}', out)
        self.assertLess(out.index('{"working": "Setting up: done"}'), out.index("started"))  # the app's first screen waits for it
        self.assertEqual(self.launch(), ("started\n", 1, 0))

    def test_offline_she_starts_with_what_she_has(self):
        """A failed update starts her all the same and is tried again; a failed first install stops, as before."""
        self.write(os.path.join(self.home, "offline"), "")
        self.write(self.ready, "mlx-lm\n")
        out, _, code = self.launch()
        self.assertEqual(code, 0)
        self.assertIn("started", out)
        self.assertEqual(self.launch()[1], 2)
        os.remove(self.ready)
        out, _, code = self.launch()
        self.assertEqual(code, 1)
        self.assertNotIn("started", out)


if __name__ == "__main__":
    unittest.main()
