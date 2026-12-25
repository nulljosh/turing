"""training/gen_hands_data.py: the picker's training set never holds a held-out phrasing, and every tool row it
teaches is one the guard would let through, so she is never trained into a pick tools.do() then refuses. Also
training/math_rows.py, the math tutoring head's lessons, and eval/math_head.py, its bar.

Run: python3 tests/test_hands_data.py
"""
import json
import os
import random
import sys
import tempfile
import unittest

os.environ["SAMANTHA_HEADLESS"] = "1"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
sys.path.insert(0, os.path.join(REPO, "training"))
sys.path.append(os.path.join(REPO, "eval"))
import gen_hands_data
import math_head
import math_rows
import tools
import tools_learn


class HandsData(unittest.TestCase):
    """Build the real set once, in a temp folder, and check it."""

    @classmethod
    def setUpClass(cls):
        """Run gen_hands_data.main() in a temp folder and load train.jsonl."""
        here, cls.tmp = os.getcwd(), tempfile.mkdtemp()
        try:
            os.chdir(cls.tmp)
            gen_hands_data.main()
            with open("hands-data/train.jsonl") as f:
                cls.rows = [json.loads(line)["messages"] for line in f]
        finally:
            os.chdir(here)

    def test_no_held_out_phrasing_in_training(self):
        """Not one row of heldout, heldout2, heldout3, heldout4 or heldout5 appears in training, however it is punctuated."""
        seen = {m[1]["content"].lower().rstrip(".?!") for m in self.rows}
        for name in ("heldout.jsonl", "heldout2.jsonl", "heldout3.jsonl", "heldout4.jsonl", "heldout5.jsonl", "heldout6.jsonl"):
            with open(os.path.join(REPO, "eval", name)) as f:
                texts = {json.loads(line)["text"].lower().rstrip(".?!") for line in f if line.strip()}
            self.assertFalse(seen & texts, name)

    def test_every_taught_pick_passes_the_guard(self):
        """A training row the guard would refuse teaches a pick that can never run: none allowed."""
        refused = []
        for m in self.rows:
            call = json.loads(m[2]["content"])
            if call["tool"] and call["tool"] != "agent" and not tools._sound(call["tool"], call["arg"], m[1]["content"]):
                refused.append((m[1]["content"], call))
        self.assertEqual(refused[:10], [], f"{len(refused)} rows the guard refuses")

    def test_one_step_site_asks_are_read_page(self):
        """"what's on x.com" is one step: the templates teach read_page, and the teacher's own rows for it are kept."""
        import extra_to_data
        asks = {m[1]["content"].lower().replace("'", ""): json.loads(m[2]["content"])["tool"] for m in self.rows}
        tools_taught = {tool for text, tool in asks.items() if "whats on x.com" in text and "then" not in text and "after that" not in text}
        self.assertLessEqual(tools_taught, {"read_page"})
        with open(os.path.join(REPO, "training", "teacher_batches", "b6.jsonl")) as f:
            rows = {r["text"]: r for r in map(json.loads, f)}
        for text in ("read example.com", "whats on wikipedia.org", "fetch hacker news", "read the bbc news page"):
            self.assertEqual(extra_to_data.keep(rows[text], set())[1], "kept", text)


class FeedbackRows(unittest.TestCase):
    """Her rated turns (hands-data/feedback.jsonl) reach the next retrain's train set, never its test set or an eval's."""

    def test_feedback_reaches_train_not_test(self):
        """A rated sentence lands in train.jsonl; a sentence an eval already owns is kept out of it."""
        from actions import CASES
        owned = CASES[0][0]
        rows = [("that was a lovely idea", json.dumps({"tool": None, "arg": ""})),
                (owned, json.dumps({"tool": None, "arg": ""}))]
        here, tmp = os.getcwd(), tempfile.mkdtemp()
        try:
            os.chdir(tmp)
            os.makedirs("hands-data")
            with open("hands-data/feedback.jsonl", "w") as f:
                for text, call in rows:
                    f.write(json.dumps({"messages": [{"role": "system", "content": "s"}, {"role": "user", "content": text},
                                                     {"role": "assistant", "content": call}]}) + "\n")
            gen_hands_data.main()
            with open("hands-data/train.jsonl") as f:
                train = {json.loads(line)["messages"][1]["content"] for line in f}
            with open("hands-data/test.jsonl") as f:
                test = {json.loads(line)["messages"][1]["content"] for line in f}
        finally:
            os.chdir(here)
        self.assertIn("that was a lovely idea", train)
        self.assertNotIn("that was a lovely idea", test)
        self.assertNotIn(owned, train)


class MathRows(unittest.TestCase):
    """training/math_rows.py: the math tutoring head's lessons are right, and asked the way the head is asked."""

    def test_every_sum_is_right(self):
        """The checker catches a wrong sum and leaves equations with letters alone; no lesson has a wrong sum, and each has one to check."""
        self.assertEqual(math_rows.wrong_sums("3 + 4 = 8, 1/2 = 2/4 and 0.2 × 80 = 15."), ["3 + 4 = 8", "0.2 × 80 = 15"])
        self.assertEqual(math_rows.wrong_sums("Solve 3x + 4 = 19. x² - 5x + 6 = 0. 19 - 4 = 15, so 3x = 15."), [])
        for rows in math_rows.build():
            for row in rows:
                text = row["messages"][2]["content"]
                self.assertEqual(math_rows.wrong_sums(text), [], text)
                self.assertRegex(text, math_rows.SUM)
                self.assertEqual((text.count("Example: "), text.count("Your turn: ")), (1, 1), text)

    def test_topics_reach_the_head_and_valid_is_held_out(self):
        """Every topic is one the math head takes, and no valid question is trained on."""
        for _, _, topics, held in math_rows.LESSONS:
            for topic in (*topics, held):
                self.assertRegex(topic, tools_learn.SKILL_HEADS["math"][0])
        train, valid = ({row["messages"][1]["content"] for row in rows} for rows in math_rows.build())
        self.assertIn("Teach me fractions.", train)
        self.assertFalse(train & valid)


class MathBar(unittest.TestCase):
    """eval/math_head.py: the math head's bar asks fresh questions and only passes a right lesson on the right topic."""

    def lessons(self):
        """{topic: a right lesson} for every topic of the bar, from the same maker as its training rows."""
        rng = random.Random(1)
        return {topic: math_rows.lesson(problem, steps, rng)
                for (problem, steps, _, _), (_, topics) in zip(math_rows.LESSONS, math_head.TOPICS) for topic in topics}

    def test_topics_are_fresh_and_reach_the_head(self):
        """33 topics, all taken by the math head, none in its train or valid rows."""
        topics = [topic for _, topics in math_head.TOPICS for topic in topics]
        self.assertEqual((len(topics), len(set(topics)), len(math_head.TOPICS)), (33, 33, len(math_rows.LESSONS)))
        used = {row["messages"][1]["content"] for rows in math_rows.build() for row in rows}
        for topic in topics:
            self.assertRegex(topic, tools_learn.SKILL_HEADS["math"][0])
            self.assertNotIn(tools_learn.skill_messages("math", topic)[1]["content"], used)

    def test_right_lessons_meet_the_bar(self):
        """Right lessons all pass; none at all, or one wrong sum, misses the bar."""
        lessons = self.lessons()
        self.assertEqual(math_head.score(lessons), (33, 0, []))
        self.assertTrue(math_head.meets_bar(33, 0))
        self.assertFalse(math_head.meets_bar(*math_head.score({})[:2]))
        lessons["how fractions add up"] += " 2 + 2 = 5."
        self.assertEqual(math_head.score(lessons), (32, 1, [("how fractions add up", "wrong sum")]))
        self.assertFalse(math_head.meets_bar(32, 1))

    def test_each_fault_is_caught(self):
        """One broken lesson for each thing the bar asks for."""
        good = "1. Split it.\n2. Add.\n\nExample: What is 12 × 3? 12 × 3 = 36.\n\nYour turn: What is 14 × 3?"
        self.assertEqual(math_head.fault(good, "×"), "")
        for old, new, why in (("= 36", "= 35", "wrong sum"), ("= 36", "= 36. 4 ÷ 0 = 0", "wrong sum"),
                              ("Your turn: ", "", "not one example, then one practice question"), ("2. Add.", "Add.", "no numbered steps"),
                              ("12 × 3 = 36", "It is 36", "no sum in the example"), ("14 × 3", "14 + 3", "practice question off the topic"),
                              ("14 × 3", "12 × 3", "practice question is the example again")):
            self.assertEqual(math_head.fault(good.replace(old, new), "×"), why)


if __name__ == "__main__":
    unittest.main()
