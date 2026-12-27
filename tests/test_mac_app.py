"""The built Mac app, driven for real through --demo with a scripted helper: what is left on screen when the helper dies.
Skips where there is no build (gui/build.sh) or no Mac. It opens a window for a few seconds and writes none of your chats.

Run: python3 tests/test_mac_app.py
"""
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILT = os.path.join(ROOT, "gui", "build", "Samantha.app")
HELPER = """import sys, json, time
for line in sys.stdin:
    ask = json.loads(line).get("ask", "")
    if ask == "die now": sys.exit(3)
    if ask == "slow": time.sleep(60)
    if ask == "wait": time.sleep(5)
    print(json.dumps({"answer": "ok " + ask}), flush=True)
    if ask == "die after": sys.exit(3)
"""


@unittest.skipUnless(sys.platform == "darwin" and os.path.exists(BUILT) and not os.environ.get("SAMANTHA_NO_WINDOWS"), "needs a Mac and gui/build.sh")
class HelperDies(unittest.TestCase):
    """Her process can stop at any moment. The window goes on, and so do you."""

    def chat(self, demo, before=""):
        """Everything on screen after the questions in demo, from a copy of the app with its own id and settings."""
        with tempfile.TemporaryDirectory() as tmp:
            app, helper = os.path.join(tmp, "Samantha.app"), os.path.join(tmp, "helper.py")
            shutil.copytree(BUILT, app, symlinks=True)
            with open(helper, "w") as f:
                f.write(before + HELPER)
            info = os.path.join(app, "Contents", "Info.plist")
            with open(info, "rb") as f:
                plist = plistlib.load(f)
            plist.update(PythonPath=sys.executable, ChatPipePath=helper, CFBundleIdentifier="com.heyitsmejosh.samantha.qa")
            with open(info, "wb") as f:
                plistlib.dump(plist, f)
            subprocess.run(["codesign", "--force", "--sign", "-", app], check=True, capture_output=True)
            now = time.localtime()
            args = ["-briefDay", f"{now.tm_year}-{now.tm_mon}-{now.tm_mday}", "-welcomed", "YES", "--demo", demo]
            p = subprocess.Popen([os.path.join(app, "Contents", "MacOS", "SamanthaGUI")] + args, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            timer = threading.Timer(40, p.kill)
            timer.start()
            try:
                return p.stdout.readline() or f"the app ended, exit {p.wait()}"
            finally:
                timer.cancel()
                p.kill()
                p.wait()
                p.stdout.close()

    def test_in_the_middle_of_an_answer(self):
        """It used to wait for ever, with the field and New Chat both locked."""
        got = self.chat("hi|die now|again")
        self.assertIn("Something stopped me", got)
        self.assertIn("ok again", got)

    def test_between_answers(self):
        """The next thing you typed used to end the app (SIGPIPE)."""
        self.assertIn("ok hello", self.chat("die after|hello"))

    def test_stop(self):
        """Stop ends the answer, and the next question is answered."""
        got = self.chat("slow|/stop|hello")
        self.assertIn("Samantha: Stopped.", got)
        self.assertIn("ok hello", got)

    def test_said_while_she_is_busy(self):
        """It waits its turn, in order, and nothing is lost."""
        got = self.chat("wait|+one|+two")
        self.assertRegex(got, r"You: wait.*ok wait.*You: one.*ok one.*You: two.*ok two")

    def test_control_return_ends_nothing(self):
        """The answer she is on is finished, then the one that waited."""
        got = self.chat("wait|+one|/now|two")
        self.assertRegex(got, r"You: wait.*ok wait.*You: one.*ok one.*You: two.*ok two")
        self.assertNotIn("Stopped", got)

    def test_send_now_goes_before_what_waits(self):
        """Two sent now keep their order, both before the one that was only queued, and the answer is not cut."""
        got = self.chat("wait|+later|!now|!and now")
        self.assertRegex(got, r"You: wait.*ok wait.*You: now.*ok now.*You: and now.*ok and now.*You: later.*ok later")
        self.assertNotIn("Stopped", got)

    def test_nothing_you_say_cuts_setup_off(self):
        """Asked, queued, sent now, Control-Return and Stop, all during setup: it runs once, to its end, and each is answered."""
        with tempfile.TemporaryDirectory() as tmp:
            starts = os.path.join(tmp, "starts")
            got = self.chat("one|+two|!three|/now|/stop|four", before=f"""import time
open({starts!r}, "a").write("start\\n")
print('{{"working": "Setting up Samantha: getting Python (1 of 2)"}}', flush=True)
time.sleep(12)
print('{{"working": "Setting up: done"}}', flush=True)
""")
            with open(starts) as f:
                self.assertEqual(f.read(), "start\n")
        self.assertRegex(got, r"You: one.*ok one.*You: three.*ok three.*You: two.*ok two.*You: four.*ok four")
        self.assertNotIn("topped", got)

    def test_a_setup_that_fails_says_so_once(self):
        """Its reason is in the chat, it does not begin again by itself, and what waited is still there to send."""
        with tempfile.TemporaryDirectory() as tmp:
            starts = os.path.join(tmp, "starts")
            got = self.chat("one|+two", before=f"""import sys, time
open({starts!r}, "a").write("start\\n")
print('{{"working": "Setting up Samantha: getting Python (1 of 2)"}}', flush=True)
time.sleep(11)
print('{{"answer": "I could not finish setting up."}}', flush=True)
sys.exit(75)
""")
            time.sleep(2)
            with open(starts) as f:
                self.assertEqual(f.read(), "start\n")
        self.assertIn("I could not finish setting up.", got)
        self.assertNotIn("Something stopped me", got)


if __name__ == "__main__":
    unittest.main()
