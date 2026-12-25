"""app/mac_apps.py: every Apple app since 2001 is known, an old name opens the new app, and jobs find their app."""
import os
import sys
import unittest
from unittest import mock

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import mac_apps  # noqa: E402
import tools  # noqa: E402

HERE = {n.lower(): n for n in ("Music", "Photos", "System Settings", "Calendar", "Contacts", "Messages", "Preview", "Rectangle", "Screenshot", "Spotlight")}


class MacApps(unittest.TestCase):
    """The table, the two tools, and opening by an old name."""

    def test_table(self):
        """Every app says what it does, years read as years, and everything it points at is in the table."""
        self.assertGreaterEqual(len(mac_apps.APPS), 120)
        for a in mac_apps.APPS.values():
            self.assertTrue(a["does"], a)
            self.assertRegex(a["years"], r"^(?:(?:19|20)\d\d(?:-20\d\d)?)?$")
            self.assertFalse(a["now"] and "-" not in a["years"], a)  # only an app that ended was replaced
        for _, app, how in mac_apps.JOBS:
            self.assertIn(app.lower(), mac_apps.APPS)
            self.assertTrue(how.endswith("."), how)

    def test_routes(self):
        """Questions about an app go to about_app, jobs to app_to_use, and everything else is left alone."""
        for q, want in (("what is itunes", ("about_app", ("itunes",))), ("what happened to iPhoto?", ("about_app", ("iPhoto",))), ("what does the console app do", ("about_app", ("console",))),
                        ("what is grapher", ("about_app", ("grapher",))), ("what is motion on a mac", ("about_app", ("motion",))), ("what is the rectangle app", ("about_app", ("rectangle",))),
                        ("which app do i use to combine pdfs", ("app_to_use", ("combine pdfs",))), ("which app combines pdfs", ("app_to_use", ("combines pdfs",))), ("how do i record my screen on my mac", ("app_to_use", ("record my screen",))),
                        ("how do I sign a pdf in Preview", ("app_to_use", ("sign a pdf",))), ("which app is best for making slides", ("app_to_use", ("making slides",)))):
            self.assertEqual(tools.plan(q), [want], q)
        for q in ("what is music", "what is home", "what is motion", "how do i cook rice", "how do i fix my bike", "how do i move house", "which app should i build next", "what is a preview",
                  "what does the garage do", "how do i write a poem", "tell me about news", "what is the weather"):
            self.assertFalse({"about_app", "app_to_use"} & {name for name, _ in tools.plan(q)}, q)

    def test_open_by_old_name(self):
        """iTunes opens Music and says why. A name nobody replaced is still a plain no."""
        ran = []
        with mock.patch.object(tools, "installed_apps", lambda: HERE), mock.patch.object(tools, "_run", ran.append):
            self.assertEqual(tools.open_app("itunes"), "iTunes ended in 2019. Opened Music.")
            self.assertEqual(tools.open_app("iPhoto"), "iPhoto ended in 2015. Opened Photos.")
            self.assertEqual(tools.open_app("system preferences"), "System Preferences is called System Settings now. Opened System Settings.")
            self.assertEqual(tools.open_app("music"), "Opened Music.")
            self.assertIn("No app called 'iDVD'", tools.open_app("iDVD"))
            self.assertIn("Nothing from Apple replaced it", tools.open_app("iDVD"))
            self.assertEqual(tools.open_app("frobnicator"), "No app called 'frobnicator' on this Mac.")
        self.assertEqual([r[-1] for r in ran], ["Music", "Photos", "System Settings", "Music"])

    def test_open_a_settings_page(self):
        """"Open wifi settings" opens that page of System Settings. A page nobody listed is still something to look for."""
        ran = []
        with mock.patch.object(tools, "installed_apps", lambda: HERE), mock.patch.object(tools, "_run", lambda argv: ran.append(argv) or ""):
            self.assertEqual(tools.plan("open my wifi settings"), [("open_app", ("my wifi settings",))])
            self.assertEqual(tools.plan("open router settings"), [("open_url", ("router settings",))])
            self.assertEqual(tools.act("open my wifi settings"), "Opened Wi-Fi in System Settings.")
            self.assertEqual(tools.act("open the sound preferences"), "Opened Sound in System Settings.")
            self.assertEqual(tools.open_app("settings"), "Settings is called System Settings now. Opened System Settings.")
        self.assertEqual(ran, [["open", "x-apple.systempreferences:com.apple.wifi-settings-extension"],
                               ["open", "x-apple.systempreferences:com.apple.Sound-Settings.extension"], ["open", "-a", "System Settings"]])
        with mock.patch.object(tools, "installed_apps", lambda: {}):  # no System Settings here: looked for, as before
            self.assertEqual(tools.plan("open wifi settings"), [("open_url", ("wifi settings",))])

    def test_open_a_folder(self):
        """"Open my downloads folder" opens it in Finder. "Open music" is still the app."""
        ran = []
        with mock.patch.object(tools, "installed_apps", lambda: HERE), mock.patch.object(tools, "_run", lambda argv: ran.append(argv) or ""):
            self.assertEqual(tools.plan("open my downloads folder"), [("open_app", ("my downloads folder",))])
            self.assertEqual(tools.open_app("my downloads folder"), "Opened Downloads in Finder.")
            self.assertEqual(tools.open_app("music folder"), "Opened Music in Finder.")
            self.assertEqual(tools.open_app("music"), "Opened Music.")
            self.assertEqual(tools.plan("open my applications folder"), [("open_app", ("my applications folder",))])
            self.assertEqual(tools.open_app("my applications folder"), "Opened Applications in Finder.")
            self.assertEqual(tools.open_app("home folder"), "Opened Home in Finder.")
        self.assertEqual(ran, [["open", os.path.expanduser("~/Downloads")], ["open", os.path.expanduser("~/Music")], ["open", "-a", "Music"],
                               ["open", "/Applications"], ["open", os.path.expanduser("~")]])
        ran.clear()
        with mock.patch.object(tools, "installed_apps", lambda: HERE), mock.patch.object(tools, "_run", lambda argv: ran.append(argv) or ""):
            self.assertEqual(tools.plan("open the trash"), [("open_app", ("the trash",))])
            self.assertEqual(tools.open_app("the trash"), "Opened Trash in Finder.")
            self.assertEqual(tools.plan("open icloud drive"), [("open_app", ("icloud drive",))])
            self.assertEqual(tools.open_app("icloud drive"), "Opened iCloud Drive in Finder.")
        self.assertEqual(ran, [["open", os.path.expanduser("~/.Trash")],
                               ["open", os.path.expanduser("~/Library/Mobile Documents/com~apple~CloudDocs")]])

    def test_answers(self):
        """Plain sentences, true dates."""
        self.assertEqual(tools.TOOLS["about_app"]("itunes"), "iTunes played music and films, ran the store and synced iPods and iPhones. It was on the Mac from 2001 to 2019. Use Music now.")
        self.assertTrue(tools.TOOLS["app_to_use"]("combine pdfs").startswith("Preview. Open the first PDF"))
        self.assertIn("isn't on this computer", tools.TOOLS["about_app"]("frobnicator"))


if __name__ == "__main__":
    unittest.main()
