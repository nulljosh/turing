"""What she keeps for you: routines, scheduled asks, chats, instructions and memories, watched pages, flashcards and quizzes.
Everything lives in a throwaway folder, every web page is made up here, and no model is ever asked.

Run: python3 tests/test_teach.py
"""
import datetime
import json
import os
import shutil
import stat
import sys
import tempfile
import unittest
from unittest import mock

os.environ["SAMANTHA_HEADLESS"] = "1"
os.environ["SAMANTHA_NO_LLM"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import chat  # noqa: E402
import chat_pipe  # noqa: E402
import harness  # noqa: E402
import keep  # noqa: E402
import tools  # noqa: E402
import tools_about  # noqa: E402
import tools_chats  # noqa: E402
import tools_files  # noqa: E402
import tools_llm  # noqa: E402
import tools_make  # noqa: E402
import tools_routines  # noqa: E402
import tools_schedule  # noqa: E402
import tools_study  # noqa: E402
import tools_watch  # noqa: E402
import untrusted  # noqa: E402


class Kept(unittest.TestCase):
    """A throwaway home and keep folder, and a session that says yes and writes down what it was asked."""

    def setUp(self):
        """Fresh folders, and no state left from the last test."""
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.patches = [mock.patch.object(tools_files, "HOME", self.tmp), mock.patch.object(tools_make, "HEADLESS", False),
                        mock.patch.dict(os.environ, {"HOME": self.tmp, "SAMANTHA_KEEP": os.path.join(self.tmp, "keep"), "SAMANTHA_OUT": self.tmp,
                                                     "SAMANTHA_MEMORY": os.path.join(self.tmp, "memory.json"), "SAMANTHA_UNDO": os.path.join(self.tmp, "undo.jsonl")})]
        for p in self.patches:
            p.start()
        tools_routines.RECENT.clear()
        tools_study.QUIZ.clear()
        tools_chats.NOW.clear()
        tools_chats.TEMPORARY[0] = False
        self.asked, self.log = [], []
        self.s = harness.Session(confirm=lambda n, a: self.asked.append(n) or True, log=self.log.append)

    def tearDown(self):
        """Put it all back."""
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, name, text):
        """A file in the throwaway home."""
        with open(os.path.join(self.tmp, name), "w", encoding="utf-8") as f:
            f.write(text)


class Routines(Kept):
    """Teach once, run by name."""

    def test_teach_and_run(self):
        """Every step runs in order, and the one that writes asks again when it runs."""
        self.assertIn('Say "wrap up"', self.s.ask("when I say wrap up, convert 10 km to miles; take a note done for today"))
        self.asked.clear()
        self.assertEqual(self.s.ask("wrap up").splitlines(), ["10 km is 6.2137 mi.", "Noted: done for today"])
        self.assertEqual(self.asked, ["new_note"])
        no = harness.Session(confirm=lambda n, a: False, log=lambda line: None)
        self.assertIn("Okay, I will not.", no.ask("wrap up"))

    def test_a_no_keeps_nothing(self):
        """Saying no to the teaching saves nothing."""
        harness.Session(log=lambda line: None).ask("when I say wrap up, flip a coin")
        self.assertEqual(keep.load("routines", {}), {})

    def test_refusals(self):
        """A name she already answers to, a step she cannot do, and a routine that teaches a routine."""
        self.assertIn("already means something", self.s.ask("when i say flip a coin, roll a die"))
        self.assertIn("already means something", self.s.ask("when i say good, roll a die"))
        self.assertIn('how to do "dance on the ceiling"', self.s.ask("when i say party, flip a coin; dance on the ceiling"))
        self.assertIn("I do not know how", self.s.ask("when i say loop, forget the loop routine"))

    def test_save_what_was_just_done(self):
        """Record and replay: the last commands, not the talk about routines."""
        self.s.ask("convert 10 km to miles")
        self.s.ask("list my routines")
        self.s.ask("convert 5 km to miles")
        self.s.ask("save the last 2 steps as a routine called sums")
        self.assertEqual(self.s.ask("run the sums routine").splitlines(), ["10 km is 6.2137 mi.", "5 km is 3.1069 mi."])
        self.s.ask("forget the sums routine")
        self.assertIsNone(tools_routines.steps("sums"))

    def test_a_broken_file_is_not_a_crash(self):
        """A routines file someone broke by hand reads as empty."""
        os.makedirs(os.environ["SAMANTHA_KEEP"])
        self.write("keep/routines.json", '{"wrap up": "not a list"')
        self.assertIn("No routines yet", tools_routines.list_routines())
        self.write("keep/routines.json", '{"wrap up": "not a list"}')
        self.assertIsNone(tools_routines.steps("wrap up"))


class Schedules(Kept):
    """A clock of our own: Monday 2026-01-05."""

    def at(self, *when):
        """Set her clock."""
        return mock.patch.object(tools_schedule, "now", lambda: datetime.datetime(*when))

    def test_runs_once_when_due(self):
        """Not before its time, once after it, and not again until the next weekday."""
        with self.at(2026, 1, 5, 7, 0):
            self.assertIn("I do not run in the background", self.s.ask("every weekday at 8am, convert 10 km to miles"))
            self.assertEqual(tools_schedule.late(self.log.append), "")
        with self.at(2026, 1, 5, 8, 30):
            self.assertEqual(tools_schedule.late(self.log.append), "Scheduled, every weekday at 8 AM: convert 10 km to miles\n10 km is 6.2137 mi.")
            self.assertEqual(tools_schedule.late(self.log.append), "")
        with self.at(2026, 1, 9, 9, 0):
            self.assertIn("10 km is 6.2137 mi.", tools_schedule.late(self.log.append))
        with self.at(2026, 1, 11, 12, 0):  # Sunday
            self.assertEqual(tools_schedule.late(self.log.append), "")

    def test_every_hour_and_day_names(self):
        """Times are read the way people say them."""
        for said, want in (("every hour, flip a coin", "every hour: flip a coin"), ("every monday at 17:30: flip a coin", "every Monday at 5:30 PM: flip a coin"),
                           ("every morning, flip a coin", "every day at 8 AM: flip a coin"), ("daily at noon flip a coin", "every day at 12 PM: flip a coin"),
                           ("every day at 12am, flip a coin", "every day at 12 AM: flip a coin")):
            job, why = tools_schedule._parse(said)
            self.assertIsNone(why)
            self.assertEqual(tools_schedule._said(job), want)
        self.assertIn("not a time", tools_schedule.schedule_ask("every day at 25, flip a coin"))

    def test_never_a_write(self):
        """Nothing that writes can be scheduled, not even inside a routine."""
        self.assertIn("only schedule things that look something up", self.s.ask("every day at 9, take a note hello"))
        self.s.ask("when i say diary, flip a coin; take a note hello")
        self.assertIn("only schedule things that look something up", self.s.ask("every day at 9, diary"))
        self.assertEqual(tools_schedule.list_schedule(), "Nothing is scheduled.")

    def test_a_write_put_in_the_file_by_hand_is_still_refused(self):
        """The session that answers what is due says no to every write."""
        keep.save("schedule", [{"on": "hour", "h": 0, "m": 0, "ask": "take a note hello", "since": "2026-01-01T00:00:00"}, {"half": "a job"}])
        self.assertIn("Okay, I will not.", tools_schedule.late(self.log.append))

    def test_cancel(self):
        """By number, by words, and all."""
        for said in ("every hour, flip a coin", "every day at 9, roll a die", "every day at 10, convert 10 km to miles"):
            self.s.ask(said)
        self.assertIn("roll a die", self.s.ask("cancel scheduled task 2"))
        self.assertIn("flip a coin", self.s.ask("cancel the scheduled task flip a coin"))
        self.s.ask("cancel all my scheduled tasks")
        self.assertEqual(tools_schedule.list_schedule(), "Nothing is scheduled.")

    def test_the_window_gets_it_after_the_answer(self):
        """Through the app's own door: the answer you asked for first, then what was due."""
        self.s.ask("every hour, convert 10 km to miles")
        kept = keep.load("schedule", [])
        kept[0]["since"] = "2026-01-01T00:00:00"
        keep.save("schedule", kept)
        reply = chat_pipe._real_ask("convert 5 km to miles", self.log.append, lambda n, a: False)
        self.assertEqual(reply, "5 km is 3.1069 mi.\n\nScheduled, every hour: convert 10 km to miles\n10 km is 6.2137 mi.")


class Chats(Kept):
    """Off until asked, then only here."""

    def talk(self, *said):
        """Turns through the app's own door, answered by an echo."""
        sent = iter([json.dumps({"ask": s}) for s in said])
        got = []
        chat_pipe.run(lambda: next(sent, None), got.append, lambda q, log, confirm: f"echo {q}")
        return got

    def test_nothing_is_kept_until_you_say_so(self):
        """No file before, one line a turn after, for this user only."""
        self.talk("the bread recipe")
        self.assertFalse(os.path.exists(tools_chats._file()))
        self.s.ask("keep my chats")
        self.talk("the wifi password is on the fridge")
        self.assertEqual(stat.S_IMODE(os.stat(tools_chats._file()).st_mode), 0o600)
        self.assertIn("wifi password", self.s.ask("search my chats for wifi"))
        self.assertIn("Nothing in your kept chats", self.s.ask("search my chats for bread"))
        self.assertIn("wifi password", self.s.ask("what did we talk about today"))

    def test_temporary_and_off(self):
        """A temporary chat leaves nothing, and neither does turning it off."""
        self.s.ask("keep my chats")
        self.s.ask("start a temporary chat")
        self.talk("a secret thing")
        self.s.ask("end the temporary chat")
        self.s.ask("stop keeping my chats")
        self.talk("another secret thing")
        self.assertEqual(tools_chats._kept(), [])

    def test_delete_and_save(self):
        """Delete removes the file. Save this chat writes what was said in this one."""
        self.s.ask("keep my chats")
        self.talk("hello there")
        said = self.s.ask("save this chat")
        name = said.split("~/")[1].rstrip(".")
        self.assertIn("**You:** hello there", open(os.path.join(self.tmp, name), encoding="utf-8").read())
        self.assertIn("gone for good", self.s.ask("delete my chats"))
        self.assertFalse(os.path.exists(tools_chats._file()))

    def test_old_chats_are_text_not_orders(self):
        """What a search brings back is marked as something she read, so it can never run."""
        self.assertLessEqual({"search_chats", "chats_on", "check_pages", "start_quiz", "table_answer"}, untrusted.READING)


class About(Kept):
    """Instructions and memories."""

    def test_instructions_reach_the_model(self):
        """Kept, listed, put into both prompts, and gone when forgotten."""
        self.s.ask("from now on, answer in one sentence")
        self.s.ask("call me Sam")
        self.s.ask("call me Alex")
        self.assertEqual(self.s.ask("what are my instructions"), "1. answer in one sentence\n2. call me Alex")
        self.assertIn("answer in one sentence. call me Alex.", tools_about.for_prompt())
        self.assertIn("- call me Alex", chat.build_prompt([], "", "hi", tools_about.lines()))
        seen = []
        with mock.patch.dict(os.environ), mock.patch.object(tools_llm, "_get", return_value={}), mock.patch.object(tools_llm, "_own_ready", return_value=False), \
                mock.patch.object(tools_llm, "_ask_omlx", side_effect=lambda messages, model: seen.append(messages) or ("Blue.", False)):
            del os.environ["SAMANTHA_NO_LLM"]
            tools_llm.fallback("why is the sky blue")
        self.assertIn("call me Alex", seen[0][0]["content"])
        self.s.ask("forget instruction 1")
        self.s.ask("forget my instructions")
        self.assertEqual(tools_about.for_prompt(), "")

    def test_memory_all_at_once(self):
        """List, export, forget everything, and import it back."""
        self.s.ask("remember that the dog is called Biscuit")
        self.s.ask("remember that the car is blue")
        self.assertIn("2 things, kept only on this computer:\n- the dog is called Biscuit", self.s.ask("what do you remember about me"))
        name = self.s.ask("export my memories").split("~/")[1].rstrip(".")
        self.assertEqual(self.s.ask("forget everything"), "Forgot all 2 things. Your files, notes and chats are untouched.")
        self.assertIn("Remembered 2 new things", self.s.ask(f"import memories from ~/{name}"))
        self.assertIn("nothing new", self.s.ask(f"import memories from ~/{name}"))

    def test_other_assistants_exports(self):
        """A bullet list with dates, and JSON. Never an instruction."""
        self.write("a.txt", "# Memories\n[2025-04-01] - Likes tea in the morning\n- Lives near the sea\n2. Has two cats\n")
        self.write("b.json", json.dumps({"memories": [{"content": "Plays the piano"}, {"id": 3}]}))
        self.s.ask("import memories from ~/a.txt")
        self.s.ask("import memories from ~/b.json")
        self.assertEqual(json.load(open(os.environ["SAMANTHA_MEMORY"])), ["Likes tea in the morning", "Lives near the sea", "Has two cats", "Plays the piano"])
        self.assertEqual(tools_about.lines(), [])


PAGE = "<html><head><title>Tickets</title><script>var x = 1;</script></head><body><h1>The Big Show</h1><p>Doors open at eight in the evening.</p><p>{}</p><p>{} views</p></body></html>"


class Watching(Kept):
    """Pages made up here; the network is never touched."""

    def pages(self, *versions):
        """Serve these pages one after another."""
        return mock.patch.object(tools_watch, "_get", side_effect=list(versions))

    def test_says_what_changed(self):
        """New and gone lines, a view counter is not news, and no change is said too."""
        with self.pages(PAGE.format("Sold out", 10), PAGE.format("Sold out", 11), PAGE.format("Tickets on sale", 12), None):
            self.assertIn("Watching example.com/show.", self.s.ask("watch example.com/show"))
            self.assertEqual(self.s.ask("check my watched pages"), "example.com/show: no change.")
            self.assertEqual(self.s.ask("check my watched pages"), "example.com/show: changed.\n  new: Tickets on sale\n  gone: Sold out")
            self.assertIn("could not read it this time", self.s.ask("check my watched pages"))
        self.assertIn("Stopped watching", self.s.ask("stop watching example.com/show"))
        self.assertIn("not watching any", self.s.ask("check my watched pages"))

    def test_a_word_to_wait_for(self):
        """Watching for words says when they turn up."""
        with self.pages(PAGE.format("Sold out", 1), PAGE.format("On sale now", 1)):
            self.assertIn('does not say "on sale"', self.s.ask("watch example.com for on sale"))
            self.assertIn('now says "on sale"', self.s.ask("check my watched pages"))

    def test_a_page_it_cannot_read(self):
        """Nothing is watched when there is nothing to read, and the home network is off limits."""
        with self.pages("<html><script>app()</script></html>"):
            self.assertIn("I am not watching it", self.s.ask("watch example.com"))
        self.assertIsNone(tools_watch._get("http://127.0.0.1/admin"))
        self.assertEqual(keep.load("watched", {}), {})


NOTES = "# Biology\n\n- Mitochondria: the power plant of the cell\n- Osmosis - water moving through a membrane\n- DNA: carries genes\n\nSee https://example.com/a: b\n"


class Study(Kept):
    """Cards from real notes, no model."""

    def test_cards(self):
        """Pairs in lists, tables and Q and A lines; a link is not a card."""
        self.assertEqual([a for a, _ in tools_study.pairs(tools_make.office.blocks(NOTES))], ["Mitochondria", "Osmosis", "DNA"])
        self.assertEqual(tools_study.pairs([("table", [["Word", "Meaning"], ["chat", "cat"], ["chien", "dog"]])]), [("chat", "cat"), ("chien", "dog")])
        self.assertEqual(tools_study.pairs([("p", "Q: Capital of Peru?"), ("p", "A: Lima"), ("p", "Q: Capital of Chile?"), ("p", "A: Santiago")]), [("Capital of Peru?", "Lima"), ("Capital of Chile?", "Santiago")])

    def test_flashcards_page(self):
        """One page, the words escaped, nothing that runs."""
        self.write("bio.md", NOTES.replace("genes", "<b>genes</b>"))
        self.assertEqual(self.s.ask("make flashcards from ~/bio.md"), "Made ~/bio-flashcards.html. 3 cards.")
        page = open(os.path.join(self.tmp, "bio-flashcards.html"), encoding="utf-8").read()
        self.assertEqual(page.count("<details>"), 3)
        self.assertIn("&lt;b&gt;genes", page)
        self.assertNotIn("<script", page)

    def test_quiz(self):
        """Right, wrong, skip, a command in the middle, and the score."""
        self.write("bio.md", NOTES)
        with mock.patch.object(tools_study.random, "sample", side_effect=lambda x, n: list(x)[:n]):
            self.assertEqual(self.s.ask("quiz me on ~/bio.md"), "3 questions on bio. Say skip or stop any time.\n1 of 3: Mitochondria")
        self.assertEqual(self.s.ask("power plant of the cell"), "Right.\n2 of 3: Osmosis")
        self.assertEqual(self.s.ask("convert 10 km to miles"), "10 km is 6.2137 mi.")
        self.assertEqual(self.s.ask("a kind of dance"), "Not quite. It is: water moving through a membrane\n3 of 3: DNA")
        self.assertEqual(self.s.ask("i don't know"), "It is: carries genes\nYou got 1 of 3. Look again at: Osmosis; DNA.")
        self.assertIsNone(tools_study.turn("anything"))

    def test_grading(self):
        """A typing slip is fine; a wrong year, or a not, is wrong."""
        for said, answer, want in (("lima", "Lima", True), ("the mitochondira", "mitochondria", True), ("1789", "1789", True), ("1788", "1789", False), ("in 1788", "1789", False),
                                   ("it is not legal", "it is legal", False), ("", "x", False), ("water passing a membrane by moving", "water moving through a membrane", True)):
            self.assertEqual(tools_study.right(said, answer), want, said)

    def test_no_pairs_and_no_model(self):
        """Prose needs a model, and without one she says so and makes nothing up."""
        self.write("prose.txt", "The sea was calm that day and nobody spoke.\n")
        with mock.patch.object(tools_llm, "ask_llm", return_value="I could not reach a local model."):
            self.assertIn("I found no pairs", self.s.ask("quiz me on ~/prose.txt"))
        with mock.patch.object(tools_llm, "ask_llm", return_value="Q: Who?\nA: Nobody\n\nQ: How was it?\nA: Calm\n(Answered by m on this Mac, not by me.)"):
            self.assertIn("A small model wrote them", self.s.ask("quiz me on ~/prose.txt"))


if __name__ == "__main__":
    unittest.main()
