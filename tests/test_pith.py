"""Pith from her side: what routes to it, what she refuses, and a real file and folder there and back when this computer has pith."""
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))
import tools  # noqa: E402
import tools_files  # noqa: E402
import tools_pith  # noqa: E402


def route(said):
    """The tool and argument a sentence goes to."""
    plan = tools.plan(said)
    return (plan[0][0], plan[0][1][0]) if plan else None


class Pith(unittest.TestCase):
    """Every test gets its own empty home folder with one book in it."""

    def setUp(self):
        """Point her file tools at a scratch home."""
        self.home = os.path.realpath(tempfile.mkdtemp())
        for target, value in (("HOME", self.home), ("HEADLESS", False)):
            p = mock.patch.object(tools_files, target, value)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.dict(os.environ, {"HOME": self.home, "SAMANTHA_UNDO": os.path.join(self.home, "undo.jsonl")})
        p.start()
        self.addCleanup(p.stop)
        self.text = os.path.join(self.home, "book.txt")
        with open(self.text, "w") as f:
            f.write("The tape moves one square at a time. " * 2000)

    def test_routes(self):
        """Her own words reach Pith, and the zip tools keep theirs."""
        for said, want in (("compress ~/book.txt with pith", ("pith_file", "~/book.txt")), ("pith ~/Photos", ("pith_file", "~/Photos")),
                           ('pack "~/My Files" into pith', ("pith_file", "~/My Files")), ("unpack ~/Photos.pith", ("unpith_file", "~/Photos.pith")),
                           ("zip ~/Photos", ("zip_file", "~/Photos")), ("unzip ~/a.zip", ("unzip_file", "~/a.zip"))):
            self.assertEqual(route(said), want, said)
        self.assertNotEqual((route("pith helmet") or ("",))[0], "pith_file")

    def test_refuses(self):
        """Nothing outside home, nothing hidden, nothing over an existing file, and never the whole home folder."""
        for bad in ("/etc/passwd", "~/.ssh", "~/nope.txt"):
            self.assertIn("allowed", tools_pith.pith_file(bad))
        self.assertIn("Not your whole", tools_pith.pith_file("~"))
        self.assertIn("allowed", tools_pith.unpith_file(self.text))
        open(self.text + ".pith", "w").close()
        self.assertIn("already exists", tools_pith.pith_file(self.text))

    def test_missing(self):
        """Without the program she says how to get it and leaves nothing behind."""
        with mock.patch.object(tools_pith, "_exe", return_value=None):
            self.assertIn("brew install", tools_pith.pith_file(self.text))
        self.assertFalse(os.path.exists(self.text + ".pith"))

    @unittest.skipUnless(tools_pith._exe(), "pith is not on this computer")
    def test_there_and_back(self):
        """A file and a folder come back exactly, and a damaged one writes nothing."""
        folder = os.path.join(self.home, "Photos")
        os.makedirs(os.path.join(folder, "empty"))
        with open(os.path.join(folder, "a.bin"), "wb") as f:
            f.write(bytes(range(256)) * 50)
        for path in (self.text, folder):
            self.assertIn("times smaller", tools_pith.pith_file(path))
            self.assertTrue(os.path.exists(path))
            os.rename(path, path + ".was")
            self.assertIn("checksum", tools_pith.unpith_file(path + ".pith"))
        with open(self.text, "rb") as a, open(self.text + ".was", "rb") as b:
            self.assertEqual(a.read(), b.read())
        with open(os.path.join(folder, "a.bin"), "rb") as f:
            self.assertEqual(f.read(), bytes(range(256)) * 50)
        self.assertTrue(os.path.isdir(os.path.join(folder, "empty")))
        os.remove(self.text)
        with open(self.text + ".pith", "r+b") as f:
            f.seek(40)
            f.write(b"\xff\x00\xff\x00")
        self.assertIn("could not", tools_pith.unpith_file(self.text + ".pith"))
        self.assertFalse(os.path.exists(self.text))


if __name__ == "__main__":
    unittest.main()
