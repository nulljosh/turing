"""training/gen_hands_data.py: the picker's training set never holds a held-out phrasing, and every tool row it
teaches is one the guard would let through, so she is never trained into a pick tools.do() then refuses. Also
training/math_rows.py, the math tutoring head's lessons.

Run: python3 tests/test_hands_data.py
"""
import json
import os
import sys
import tempfile
import unittest

os.environ["SAMANTHA_HEADLESS"] = "1"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
sys.path.insert(0, os.path.join(REPO, "training"))
import gen_hands_data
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


if __name__ == "__main__":
    unittest.main()
