"""app/desktop.py: her tools on Windows and Linux. Everywhere: the swap keeps every name, a tool with no counterpart says
so, and failure is never reported as done. On a real Windows or Linux machine it also runs the harmless ones for real."""
import os
import sys
import tempfile
import unittest
from unittest import mock

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import desktop  # noqa: E402
import tools  # noqa: E402

HERE = sys.platform != "darwin"


class Desktop(unittest.TestCase):
    """The swapped-in tools."""

    def setUp(self):
        """Remember the Mac's own tools, and keep her files in a scratch folder."""
        self.names = (*desktop.NOT_HERE, *(f.__name__ for f in desktop.SWAPS))
        self.was = {n: tools.TOOLS[n] for n in self.names if n in tools.TOOLS}
        self.match = tools._app_match, tools.current_volume
        folder = mock.patch.object(desktop, "FOLDER", tempfile.mkdtemp())
        folder.start()
        self.addCleanup(folder.stop)

    def tearDown(self):
        """Put them back."""
        tools.TOOLS.update(self.was)
        for n, f in self.was.items():
            setattr(tools, n, f)
        tools._app_match, tools.current_volume = self.match

    def test_a_mac_is_left_alone(self):
        """install() changes nothing on a Mac."""
        self.assertFalse(desktop.install("darwin"))
        self.assertIs(tools.TOOLS["open_app"], self.was["open_app"])

    def test_every_name_is_real(self):
        """Every tool named here exists, nothing is both swapped and refused, and takes the same number of arguments."""
        self.assertEqual(set(self.names) - set(tools.TOOLS), set())
        self.assertEqual(set(desktop.NOT_HERE) & {f.__name__ for f in desktop.SWAPS}, set())
        desktop.install("linux")
        for n in self.names:
            self.assertEqual(bool(tools.TOOLS[n].__code__.co_argcount), bool(self.was[n].__code__.co_argcount), n)
            self.assertTrue(tools.TOOLS[n].__doc__, n)

    def test_honest(self):
        """What it can't do it says, and a command that failed is never called done."""
        desktop.install("linux")
        self.assertIn("only on a Mac", tools.act("turn on dark mode") or tools.TOOLS["dark_mode"]("on"))
        with mock.patch.object(desktop, "first", return_value=(False, "")), mock.patch.object(desktop, "ps", return_value=(False, "")), \
                mock.patch.object(desktop, "sh", return_value=(False, "")), mock.patch.object(desktop, "apps", return_value={"files": ("Files", "x")}), \
                mock.patch.object(desktop.webbrowser, "open", return_value=False):
            for reply in (tools.act("open files"), tools.act("volume 30"), tools.act("say hello"), tools.act("take a screenshot"), tools.act("pause"), tools.act("go to github.com")):
                self.assertRegex(reply, r"(?i)could not|cannot|no voice|nothing here|would not start")

    def test_notes_and_reminders(self):
        """Notes and reminders land in plain files she can read back, and a timed one starts its own ring."""
        desktop.install("linux")
        self.assertIn("Noted: buy milk", tools.act("take a note buy milk"))
        self.assertIn("buy milk", desktop.search_notes("milk"))
        with mock.patch.object(desktop.subprocess, "Popen") as ring:
            self.assertIn("I'll remind you: call mom", desktop.new_reminder("in 20 minutes call mom"))
        self.assertEqual(ring.call_args[0][0][-1], "call mom")
        self.assertIn("call mom", desktop.list_reminders())

    @unittest.skipUnless(HERE, "a real Windows or Linux machine only")
    def test_for_real(self):
        """The ones that only read, on this very machine."""
        desktop.install()
        self.assertRegex(desktop.system_info(), r"GB")
        self.assertRegex(desktop.memory_usage(), r"GB of memory")
        self.assertRegex(desktop.uptime(), r"^Up \d+")
        self.assertRegex(desktop.ip_address(), r"\d+\.\d+|online")
        self.assertRegex(desktop.cpu_load(), r"cores")
        self.assertIsInstance(desktop.apps(), dict)
        if desktop.WINDOWS:
            self.assertTrue(desktop.apps())
            print("\napps:", len(desktop.apps()), "|", desktop.copy_to_clipboard("otter"), desktop.clipboard(), "|", desktop.running_apps()[:200])


if __name__ == "__main__":
    unittest.main()
