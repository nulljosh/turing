"""Her dictionary and her Swift helpers. define_word: the Mac's dictionary is asked directly, and "no entry" is said only when the dictionary said so.

Run: python3 tests/test_words.py
"""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import mac_helper  # noqa: E402
import util_words  # noqa: E402


class Define(unittest.TestCase):
    """What she answers for a word, a non-word, nothing, and a dictionary she cannot open."""

    @unittest.skipUnless(sys.platform == "darwin", "the Mac's dictionary")
    def test_on_a_mac(self):
        """A real word, one with an accent and a phrase all come back, with no program started."""
        with mock.patch("subprocess.Popen", side_effect=AssertionError("started a program")):
            self.assertIn("chance", util_words.define_word("serendipity"))
            self.assertIn("naive", util_words.define_word("naïve"))
            self.assertIn("frozen", util_words.define_word("ice cream"))
            self.assertIn("has no entry for zzqx", util_words.define_word("zzqx"))

    def test_words_she_cannot_look_up(self):
        """Nothing to define, another system, and a dictionary that will not open are three different answers."""
        self.assertTrue(util_words.define_word(" !? ").startswith("Define what?"))
        with mock.patch.object(util_words.sys, "platform", "linux"):
            self.assertIn("this machine has none", util_words.define_word("otter"))
        with mock.patch.object(util_words.sys, "platform", "darwin"), mock.patch.object(util_words, "_mac_definition", side_effect=OSError):
            self.assertIn("couldn't open", util_words.define_word("otter"))



class Helpers(unittest.TestCase):
    """Where her Swift helpers are found."""

    def test_checkout_and_download(self):
        """A checkout runs the script, which exists; the download runs its compiled copy."""
        with mock.patch.object(mac_helper, "BUILT", ()):
            for name in ("ocr", "ax", "pdf"):
                argv = mac_helper.mac_helper(name)
                self.assertEqual(argv[0], "swift")
                self.assertTrue(os.path.exists(argv[1]), argv)
        with tempfile.TemporaryDirectory() as d, mock.patch.object(mac_helper, "BUILT", ("/nowhere", d)):
            open(os.path.join(d, "ocr"), "w").close()
            os.chmod(os.path.join(d, "ocr"), 0o755)
            self.assertEqual(mac_helper.mac_helper("ocr"), [os.path.normpath(os.path.join(d, "ocr"))])


if __name__ == "__main__":
    unittest.main()
