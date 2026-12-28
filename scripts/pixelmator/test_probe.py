"""Tests for probe.py: the three scripts and how their answers are judged. No Mac, no app needed."""
import unittest
from unittest import mock

import probe
import pxm

SAME = "9 13107 26214 39321"


class ProbeScripts(unittest.TestCase):
    """Tests for the AppleScript each way sends."""
    def test_each_way_differs_only_where_it_should(self):
        """The baseline sets the fill after make, one way puts it inside, one builds in a group."""
        after, inside, group = (probe.probe_script(way, 9) for way in probe.WAYS)
        self.assertIn("set fill color of styles of L to {13107, 26214, 39321}", after)
        self.assertIn("styles:{fill color:{13107, 26214, 39321}}", inside)
        self.assertNotIn("set fill color", inside)
        self.assertIn("make new group layer", group)
        self.assertNotIn("group layer", after + inside)
        for script in (after, inside, group):
            self.assertIn("repeat with i from 1 to 9\n", script)
            self.assertEqual(script.count("close d saving no"), 2)  # on error and at the end


class ProbeResults(unittest.TestCase):
    """Tests for judging what the app answered."""
    def run_probe(self, *answers):
        """Rows from a probe of 9 layers with the app's answers faked, after the version call."""
        with mock.patch.object(pxm, "run_applescript", side_effect=("3.8",) + answers):
            return probe.probe(9)

    def test_matching_ways_are_timed(self):
        """Every way that built the same thing gets a time."""
        rows = self.run_probe(SAME, SAME, SAME)
        self.assertEqual([r[0] for r in rows], list(probe.WAYS))
        self.assertTrue(all(r[1] is not None for r in rows))

    def test_a_refusal_or_an_ignored_fill_is_reported_not_timed(self):
        """A refused way and one whose fill was dropped get a note, and the rest still run."""
        rows = self.run_probe(SAME, "9 0 0 0", pxm.PxmError("no groups", number=-10000))
        self.assertEqual([r[1] for r in rows][1:], [None, None])
        self.assertIn("built something else", rows[1][2])
        self.assertIn("no groups", rows[2][2])

    def test_a_broken_baseline_or_a_mac_that_is_not_ready_stops_it(self):
        """No baseline, too few layers, or no permission means there is nothing to compare."""
        for answers in ((pxm.PxmError("no"),), ("3 0 0 0",), (SAME, pxm.PxmError("denied", code=pxm.EXIT_ENV))):
            with self.subTest(answers=answers), self.assertRaises(pxm.PxmError):
                self.run_probe(*answers)

    def test_the_fastest_way_is_kept_only_when_it_clearly_wins(self):
        """A clear win is kept; a near tie, a slower way or one that did not count leaves today's way."""
        after, inside, group = probe.WAYS
        for times, want in (((10, 6, 8), inside), ((10, 8, 6), group), ((10, 9.5, 12), after), ((10, None, None), after)):
            with self.subTest(times=times):
                self.assertEqual(probe.keep([(way, t, "") for way, t in zip(probe.WAYS, times)]), want)


if __name__ == "__main__":
    unittest.main()
