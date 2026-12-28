"""app/about_her.py: she answers questions about herself from docs/FAQ.md, nothing else sets it off, the copies the website
and the phones read are the same list, and the JavaScript twin agrees with Python on every sentence here.

Run: python3 tests/test_about_her.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "app"), os.path.join(ROOT, "scripts")]
import about_her  # noqa: E402
import ask  # noqa: E402
import ask_faq  # noqa: E402
import faq  # noqa: E402
import harness  # noqa: E402

HERS = {"are you private": "Your files", "Is Samantha really private?": "Your files", "hey samantha, are you free?": "I'm free", "Samantha are you free": "I'm free", "do you sell my data?": "Your files",
        "Does Samantha work offline?": "Most of", "do you actually need the internet": "Most of", "are you listening to me right now": None, "are you always listening?": "No. I hear",
        "Can you delete my files?": "I ask first", "do u learn from my chats": "No. Nobody", "are you smarter than ChatGPT?": "They know", "are you ever wrong?": "On a Mac I pick",
        "can’t you do": None, "what can't you do?": "I leave", "how do i uninstall you": "On a Mac, drag", "why are you called Samantha?": "After Samantha", "are you Claude?": "I'm Samantha, from",
        "are you a robot?": "I'm software", "what computers does samantha run on": "Mac, Windows"}
NOT_HERS = ["you are wrong", "you're wrong", "you are free", "are you free on friday", "is blender free", "can you delete my downloads", "can you open my files", "do you know the way to san jose", "is it private",
            "are you there", "can you write a poem", "how do i install blender", "how do i delete a file", "what can you do", "remember me tomorrow at 9", "is the internet on", "how much do you know about cats", "",
            "samantha", "are you", "?", "constructor", "who is the president", "can you hear the rain in this song", "what do you run on " * 20]


class AboutHer(unittest.TestCase):
    """Her own questions, and only those."""

    def test_answers(self):
        """However it is put, the answer is the FAQ's, and the app gives it before a tool or the web sees the words."""
        for q, want in HERS.items():
            got = about_her.reply(q)
            self.assertTrue(got is None if want is None else (got or "").startswith(want), (q, got))
            if want:
                self.assertEqual(harness.Session(confirm=lambda *a: self.fail("asked first"), log=lambda line: None).ask(q, or_none=True), got)
                self.assertEqual(ask.local_answer(q, hands=False), (got, "her own FAQ"))

    def test_nothing_else(self):
        """A complaint, a command or somebody else's price is not about her."""
        for q in NOT_HERS:
            self.assertIsNone(about_her.reply(q), q)

    def test_every_way_leads_home(self):
        """Every ask line reaches its own answer: a way listed under two questions would only ever reach the first."""
        self.assertGreater(len(about_her.entries()), 15)
        for question, ways, answer in about_her.entries():
            for way in (question, *ways):
                self.assertEqual(about_her.reply(way), answer, way)

    def test_a_missing_or_changed_file(self):
        """No FAQ is no answer, not an error, and an edit counts at once."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "FAQ.md")
            self.assertEqual(about_her.entries(path), ())
            for n, text in enumerate(("Yes.", "No.")):
                with open(path, "w") as f:
                    f.write(f"# FAQ\n\n## Are you up?\n<!-- ask: are you on -->\n\n{text}\n\n# The rest\n\n## Not hers?\n\nPlain.\n")
                os.utime(path, (n, n))
                self.assertEqual(about_her.entries(path), (("Are you up?", ["are you on"], text),))

    def test_the_fuzzy_matcher_leaves_them_alone(self):
        """"You are wrong" is close to "How often are you wrong?" and is not that question. Nor does a heading leak into an answer."""
        self.assertIsNone(ask.faq_match("you are wrong"))
        theirs = {q for q, _, _ in about_her.entries()}
        for question, answer in ask_faq.load_faq():
            self.assertNotIn(question, theirs)
            self.assertNotIn("<!--", answer, question)
            self.assertNotIn("# About", answer, question)

    def test_the_copies(self):
        """web/faq.json, web/samantha.js and the page say what docs/FAQ.md says: python3 scripts/faq.py writes them."""
        for path, want in faq.copies().items():
            with open(os.path.join(ROOT, path), encoding="utf-8") as f:
                self.assertTrue(f.read() == want, f"{path} is behind docs/FAQ.md: run python3 scripts/faq.py")

    @unittest.skipUnless(shutil.which("node"), "needs node")
    def test_the_twin(self):
        """The script the site, the iPhone and the Android app run gives the same answer, word for word."""
        said = [*HERS, *NOT_HERS, *(w for q, ways, _ in about_her.entries() for w in (q, *ways))]
        js = "require(process.argv[1]); console.log(JSON.stringify(JSON.parse(process.argv[2]).map(q => globalThis.Samantha.aboutHer(q))))"
        out = subprocess.run(["node", "-e", js, os.path.join(ROOT, "web", "samantha.js"), json.dumps(said)], capture_output=True, text=True, timeout=30)
        self.assertEqual(out.returncode, 0, out.stderr)
        for q, got in zip(said, json.loads(out.stdout)):
            self.assertEqual(got, about_her.reply(q), q)


if __name__ == "__main__":
    unittest.main()
