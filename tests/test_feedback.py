"""feedback.py: the matcher, the negatives, logging, the summary, feedback_to_data's dedupe and eval-leak
refusal, and harness.Session catching a rating before any tool runs."""
import os
import sys
import tempfile
import unittest

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "training"))
import feedback
import harness
import tools


class MatcherTests(unittest.TestCase):
    """The rating phrases, tight enough that a real sentence never fires them."""

    def test_up_phrasings(self):
        """Every documented up phrasing, and its punctuation variants."""
        for text in ("good", "Good", "good!", "thanks that's right", "thanks, that's right.", "+1", "\U0001F44D"):
            self.assertEqual(feedback.match(text), (1, None), text)

    def test_down_phrasings(self):
        """Every documented down phrasing, and its punctuation variants."""
        for text in ("bad", "wrong", "wrong.", "that's not what I meant", "-1", "\U0001F44E"):
            self.assertEqual(feedback.match(text), (-1, None), text)

    def test_correction(self):
        """"wrong, I meant X" carries the correction text along."""
        self.assertEqual(feedback.match("wrong, I meant open safari"), (-1, "open safari"))
        self.assertEqual(feedback.match("wrong i meant the weather in tokyo"), (-1, "the weather in tokyo"))

    def test_negatives_never_match(self):
        """A real sentence that merely contains a rating word is not a verdict.

        "thanks for nothing" is a judgement call: it reads negative to a person, but it is sarcasm, not one of
        the fixed phrases, and guessing at sarcasm is exactly the kind of false positive this matcher exists to
        avoid, so it stays unrated on purpose, the same as any other sentence outside the fixed list.
        """
        for text in ("good morning", "good morning joshua", "what's wrong with my wifi", "thanks for nothing",
                     "that's not what I ordered", "goodbye", "-100", "+100", "this is bad news", "my wifi is bad"):
            self.assertIsNone(feedback.match(text), text)

    def test_summary_query(self):
        """The read-only summary question, and a sentence that only sounds like it."""
        self.assertTrue(feedback.is_summary("how am I rating you"))
        self.assertTrue(feedback.is_summary("show my feedback?"))
        self.assertFalse(feedback.is_summary("how am I doing"))
        self.assertFalse(feedback.is_summary("what is my feedback about the wifi"))

    def test_parse_calls(self):
        """The tool a turn's log lines named, or "answer" when nothing was called."""
        self.assertEqual(feedback.parse_calls(["  [open_url(github.com)]"]), ("open_url", ("github.com",)))
        self.assertEqual(feedback.parse_calls([]), ("answer", ()))
        self.assertEqual(feedback.parse_calls(None), ("answer", ()))


class RecordTests(unittest.TestCase):
    """Logging to a temporary file, so the real one is never touched."""

    def setUp(self):
        """Point feedback at an empty temporary file."""
        self.path = os.path.join(tempfile.mkdtemp(), "feedback.jsonl")
        os.environ["SAMANTHA_FEEDBACK"] = self.path
        os.environ["SAMANTHA_MISSES"] = self.path + ".misses"  # what she really missed on this Mac is no part of the test

    def tearDown(self):
        """Put the environment back."""
        os.environ.pop("SAMANTHA_FEEDBACK", None)
        os.environ.pop("SAMANTHA_MISSES", None)

    def test_up_is_noted(self):
        """An up logs and replies plainly."""
        self.assertEqual(feedback.record("what is turing", "answer", (), "a project", 1), "Noted.")
        self.assertTrue(os.path.exists(self.path))

    def test_down_with_correction_is_noted(self):
        """A down carries the correction and says she'll learn from it."""
        reply = feedback.record("open chrom", "answer", (), "huh", -1, "open chrome")
        self.assertEqual(reply, "Noted, I'll learn from that.")

    def test_reply_is_capped(self):
        """Her reply is capped at 500 characters in the log, whatever it actually said."""
        feedback.record("q", "answer", (), "x" * 900, -1, "y")
        entries = feedback._entries()
        self.assertEqual(len(entries[0]["reply"]), 500)

    def test_summary_counts_and_lists_last_five_downs(self):
        """The summary counts both directions and lists only the most recent five downs."""
        self.assertEqual(feedback.feedback_summary(), "No feedback yet.")
        feedback.record("q1", "answer", (), "a", 1)
        for i in range(7):
            feedback.record(f"down{i}", "answer", (), "r", -1, f"meant{i}")
        s = feedback.feedback_summary()
        self.assertIn("1 up, 7 down.", s)
        self.assertNotIn("down0", s)  # only the last five
        self.assertIn("down6", s)
        self.assertIn("meant6", s)


class HarnessCatchesRatingTests(unittest.TestCase):
    """The rating phrase is caught before routing: no tool ever sees "good" or "wrong"."""

    def setUp(self):
        """Point feedback at an empty temporary file."""
        self.path = os.path.join(tempfile.mkdtemp(), "feedback.jsonl")
        os.environ["SAMANTHA_FEEDBACK"] = self.path
        os.environ["SAMANTHA_MISSES"] = self.path + ".misses"  # what she really missed on this Mac is no part of the test

    def tearDown(self):
        """Put the environment back."""
        os.environ.pop("SAMANTHA_FEEDBACK", None)
        os.environ.pop("SAMANTHA_MISSES", None)

    def session(self):
        """A session that records what it was asked to confirm, and never confirms."""
        asked = []
        return harness.Session(confirm=lambda n, a: asked.append((n, a)) or False, log=lambda line: None), asked

    def test_rating_after_a_tool_call_never_reaches_a_tool(self):
        """A command runs, then "good" rates it without going near tools.do again."""
        s, asked = self.session()
        s.ask("what time is it")
        reply = s.ask("good")
        self.assertEqual(reply, "Noted.")
        self.assertEqual(asked, [])  # nothing was ever offered up for a write confirmation
        entries = feedback._entries()
        self.assertEqual(entries[-1]["rating"], 1)
        self.assertEqual(entries[-1]["query"], "what time is it")

    def test_correction_is_logged_against_the_last_query(self):
        """"wrong, I meant X" logs the previous turn's own query with the correction."""
        s, _ = self.session()
        s.ask("what time is it")
        reply = s.ask("wrong, I meant the weather")
        self.assertEqual(reply, "Noted, I'll learn from that.")
        entries = feedback._entries()
        self.assertEqual(entries[-1]["correction"], "the weather")

    def test_no_history_is_honest(self):
        """A rating with nothing said yet this session is a plain answer, never a crash."""
        s, _ = self.session()
        self.assertEqual(s.ask("good"), "Nothing to rate yet.")

    def test_good_morning_is_not_a_rating(self):
        """A real sentence that starts with "good" still reaches the normal answer chain, not the logger."""
        s, _ = self.session()
        reply = s.ask("good morning")
        self.assertNotIn(reply, ("Noted.", "Noted, I'll learn from that."))

    def test_record_lets_a_generated_answer_be_rated(self):
        """chat.py's Session.record files a turn that never went through tools.do, so a rating right after it
        still has something to rate."""
        s, _ = self.session()
        s.record("what is the capital of france", "Paris.")
        reply = s.ask("good")
        self.assertEqual(reply, "Noted.")
        entries = feedback._entries()
        self.assertEqual(entries[-1]["query"], "what is the capital of france")
        self.assertEqual(entries[-1]["tool"], "answer")

    def test_summary_question_is_read_only(self):
        """"how am I rating you" answers straight from the log, no history needed."""
        s, _ = self.session()
        self.assertEqual(s.ask("how am I rating you"), "No feedback yet.")
        feedback.record("q", "answer", (), "r", 1)
        self.assertIn("1 up, 0 down.", s.ask("show my feedback"))


class FeedbackToDataTests(unittest.TestCase):
    """training/feedback_to_data.py: dedupe, and the refusal to copy an eval phrasing into training."""

    def build(self, entries):
        """build() from feedback_to_data.py, imported lazily so eval/actions.py loads with sys.path set."""
        import feedback_to_data
        return feedback_to_data.build(entries)

    def test_down_without_correction_is_skipped(self):
        """A down that only says something was wrong, with no correction, teaches nothing: skip it."""
        rows = self.build([{"query": "open chrom", "tool": "answer", "args": [], "rating": -1, "correction": None}])
        self.assertEqual(rows, [])

    def test_down_with_correction_is_retargeted(self):
        """The correction is run through the real router, not guessed."""
        rows = self.build([{"query": "open chrom", "tool": "answer", "args": [], "rating": -1, "correction": "open chrome"}])
        self.assertEqual(len(rows), 1)
        self.assertIn("open chrom", rows[0])
        self.assertIn("open_app", rows[0])

    def test_up_confirms_the_tool_already_picked(self):
        """An up becomes a row confirming the same tool and argument. Uses a phrasing eval/actions.py does not
        own, so this checks the confirm path, not the reserved-phrase refusal (see test_never_copies_an_eval_phrasing)."""
        rows = self.build([{"query": "fire up google chrome for me", "tool": "open_app", "args": ["chrome"], "rating": 1}])
        self.assertEqual(len(rows), 1)
        self.assertIn("open_app", rows[0])
        self.assertIn("chrome", rows[0])

    def test_an_argument_with_a_comma_is_taught_whole(self):
        """The log splits an argument at its commas; the row carries it as the user said it, never cut short."""
        import json
        for query, call, want in (("jot down buy milk, eggs and bread", "[new_note(buy milk, eggs and bread)]", "buy milk, eggs and bread"),
                                  ("turn 1,000 lbs into kg", "[convert_units(1,000 lbs into kg)]", "1,000 lbs into kg"),
                                  ("stick milk, eggs on the errands note", "[append_note(milk, eggs\terrands)]", "milk, eggs\terrands"),
                                  ("bring up github using chrome", "[open_url(github, Google Chrome)]", "github")):
            tool, args = feedback.parse_calls([call])
            rows = self.build([{"query": query, "tool": tool, "args": list(args), "rating": 1}])
            self.assertEqual(json.loads(json.loads(rows[0])["messages"][2]["content"]), {"tool": tool, "arg": want})

    def test_dedupes_by_query(self):
        """The same query twice becomes one row."""
        entries = [{"query": "fire up google chrome for me", "tool": "open_app", "args": ["chrome"], "rating": 1}] * 3
        self.assertEqual(len(self.build(entries)), 1)

    def test_never_copies_an_eval_phrasing(self):
        """A query eval/actions.py's CASES already uses is refused, whatever its rating."""
        import feedback_to_data
        from actions import CASES
        reserved_query = CASES[0][0]
        rows = self.build([{"query": reserved_query, "tool": "open_app", "args": ["chrome"], "rating": 1}])
        self.assertEqual(rows, [])
        self.assertIn(reserved_query.lower().rstrip(".?!"), feedback_to_data.reserved_phrases())


class PreferencePairTests(unittest.TestCase):
    """training/feedback_to_data.py's DPO pairs: a correction is a pair, and nothing is written below PAIR_MIN."""

    def pairs(self, entries):
        """build_pairs() from feedback_to_data.py, imported lazily for the same sys.path reason as above."""
        import feedback_to_data
        return feedback_to_data.build_pairs(entries)

    def test_correction_makes_a_pair(self):
        """The call she made is the rejected one, and the call the correction asks for is the chosen one."""
        import json
        pairs = self.pairs([{"query": "open the chrom thing", "tool": "answer", "args": [], "rating": -1, "correction": "open chrome"}])
        self.assertEqual(len(pairs), 1)
        self.assertEqual(json.loads(pairs[0]["chosen"])["tool"], "open_app")
        self.assertIsNone(json.loads(pairs[0]["rejected"])["tool"])
        self.assertEqual([m["role"] for m in pairs[0]["messages"]], ["system", "user"])

    def test_pair_has_the_shape_the_dpo_stage_reads(self):
        """kaggle_train.dpo_stage reads each pair's messages, chosen and rejected: the calls parse as the picker's own picks."""
        import kaggle_train
        pairs = self.pairs([{"query": "open the chrom thing", "tool": "answer", "args": [], "rating": -1, "correction": "open chrome"}])
        self.assertEqual(kaggle_train.parse_tool(pairs[0]["chosen"]), "open_app")
        self.assertIsNone(kaggle_train.parse_tool(pairs[0]["rejected"]))
        self.assertEqual(pairs[0]["messages"][-1]["content"], "open the chrom thing")

    def test_ups_and_bare_downs_make_no_pair(self):
        """An up names no better call, and a down with no correction names none either: neither makes a pair."""
        pairs = self.pairs([
            {"query": "fire up google chrome for me", "tool": "open_app", "args": ["chrome"], "rating": 1},
            {"query": "open the chrom thing", "tool": "answer", "args": [], "rating": -1, "correction": None},
        ])
        self.assertEqual(pairs, [])

    def test_never_pairs_an_eval_phrasing(self):
        """A query eval/actions.py's CASES already uses is refused as a pair, whatever the correction says."""
        import feedback_to_data  # noqa: F401  (puts eval/ on sys.path for the import below)
        from actions import CASES
        pairs = self.pairs([{"query": CASES[0][0], "tool": "answer", "args": [], "rating": -1, "correction": "open chrome"}])
        self.assertEqual(pairs, [])

    def test_too_few_pairs_are_not_written(self):
        """Below PAIR_MIN nothing is written at all; at PAIR_MIN the file holds one row per pair."""
        import feedback_to_data
        pair = {"messages": [], "chosen": "{}", "rejected": "{}"}
        path = os.path.join(tempfile.mkdtemp(), "pairs.jsonl")
        self.assertEqual(feedback_to_data.write_pairs([pair] * (feedback_to_data.PAIR_MIN - 1), path), 0)
        self.assertFalse(os.path.exists(path))
        self.assertEqual(feedback_to_data.write_pairs([pair] * feedback_to_data.PAIR_MIN, path), feedback_to_data.PAIR_MIN)
        with open(path) as f:
            self.assertEqual(len([x for x in f if x.strip()]), feedback_to_data.PAIR_MIN)


class MissTests(unittest.TestCase):
    """She notes what she could not do on her own, and a headless run never touches the real file."""

    def setUp(self):
        """A scratch misses file, and no feedback file either."""
        self.dir = tempfile.mkdtemp()
        self.misses = os.path.join(self.dir, "misses.jsonl")
        os.environ["SAMANTHA_MISSES"] = self.misses
        os.environ["SAMANTHA_FEEDBACK"] = os.path.join(self.dir, "feedback.jsonl")

    def tearDown(self):
        """Drop the scratch paths."""
        os.environ.pop("SAMANTHA_MISSES", None)
        os.environ.pop("SAMANTHA_FEEDBACK", None)

    def lines(self):
        """The noted misses, as parsed rows."""
        import json
        if not os.path.exists(self.misses):
            return []
        with open(self.misses) as f:
            return [json.loads(x) for x in f if x.strip()]

    def test_an_unknown_command_is_noted(self):
        """A sentence no tool takes is noted as unknown, with her words."""
        from unittest import mock
        with mock.patch.object(tools, "do", return_value=None):
            reply = harness.Session().ask("frobnicate the quarterly widgets")
        self.assertIn("not a command I know", reply)
        self.assertEqual([(r["query"], r["why"]) for r in self.lines()], [("frobnicate the quarterly widgets", "unknown")])

    def test_a_broken_tool_is_noted_with_its_error(self):
        """A tool that throws is noted with the error, and she still answers."""
        from unittest import mock
        with mock.patch.object(tools, "do", side_effect=OSError("no such app")):
            harness.Session().ask("open the frobnicator")
        self.assertTrue(self.lines()[0]["why"].startswith("broke: OSError: no such app"))

    def test_a_question_handed_on_is_not_a_miss(self):
        """With or_none, a sentence that is not a command goes to the question chain and is not noted."""
        from unittest import mock
        with mock.patch.object(tools, "do", return_value=None):
            self.assertIsNone(harness.Session().ask("why is the sky blue", or_none=True))
        self.assertEqual(self.lines(), [])

    def test_a_command_she_could_not_do_in_chat_is_a_miss(self):
        """With or_none, a sentence she took for a command that came back empty is noted, then handed on."""
        from unittest import mock
        with mock.patch.object(tools, "do", return_value=None):
            self.assertIsNone(harness.Session().ask("make me a sandwich", or_none=True))
        self.assertEqual([(r["query"], r["why"]) for r in self.lines()], [("make me a sandwich", "unknown")])

    def test_headless_without_a_path_writes_nothing(self):
        """Tests and evals run headless: with no SAMANTHA_MISSES set, nothing is written anywhere."""
        os.environ.pop("SAMANTHA_MISSES", None)
        home = tempfile.mkdtemp()
        from unittest import mock
        with mock.patch.dict(os.environ, {"HOME": home}):
            feedback.note_miss("anything", "unknown")
        self.assertFalse(os.path.exists(os.path.join(home, ".samantha")))

    def test_a_miss_becomes_a_row_only_when_the_router_knows_it(self):
        """The router labels a miss, once; an eval's phrasing is left out, and what no route knows is counted, never guessed."""
        import json
        import feedback_to_data
        for query in ("go ahead and toss a coin please", "Go ahead and toss a coin please!", "flip 3 coins", "frobnicate the quarterly widgets"):
            feedback.note_miss(query, "unknown")
        rows, unlabelled = feedback_to_data.build_misses(feedback_to_data.read_feedback(self.misses))
        said = [json.loads(r)["messages"] for r in rows]
        self.assertEqual([m[1]["content"] for m in said], ["go ahead and toss a coin please"])
        self.assertEqual(json.loads(said[0][2]["content"]), {"tool": "flip_coin", "arg": ""})
        self.assertEqual(unlabelled, 1)

    def test_the_summary_counts_them(self):
        """"how am I rating you" also says how many misses she has noted."""
        feedback.note_miss("one", "unknown")
        feedback.note_miss("two", "unknown")
        self.assertIn("noted 2 things I could not do", feedback.feedback_summary())


if __name__ == "__main__":
    unittest.main()
