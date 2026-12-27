"""training/gen_hands_data.py: the picker's training set never holds a held-out phrasing, and every tool row it
teaches is one the guard would let through, so she is never trained into a pick tools.do() then refuses. Also
training/math_rows.py, the math tutoring head's lessons, eval/math_head.py, its bar, and
training/crypto_rows.py and eval/crypto_head.py, the cryptography head's lessons and bar, and
training/music_rows.py and eval/music_head.py, the music theory head's, and
training/regex_rows.py and eval/regex_head.py, the regular expression head's, and
training/stats_rows.py and eval/stats_head.py, the statistics head's.

Run: python3 tests/test_hands_data.py
"""
import json
import os
import re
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
import crypto_head
import crypto_rows
import music_head
import music_rows
import regex_head
import regex_rows
import stats_head
import stats_rows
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


class CryptoRows(unittest.TestCase):
    """training/crypto_rows.py: the crypto head's lessons are worked out right, and asked the way the head is asked."""

    def test_every_number_is_right(self):
        """Every power, shift and discrete log written in a lesson is recomputed here from the lesson's own text."""
        rows = [row for part in crypto_rows.build() for row in part]
        self.assertTrue(rows)
        checked = 0
        for row in rows:
            text = row["messages"][2]["content"]
            self.assertEqual((text.count("Example: "), text.count("Your turn: ")), (1, 1), text)
            for g, x, p, want in re.findall(r"pow\((\d+), (\d+), (\d+)\) = (\d+)", text):
                self.assertEqual(pow(int(g), int(x), int(p)), int(want), text)
                checked += 1
            for a, b, want in re.findall(r"(\d+) \u00d7 (\d+) = (\d+)", text):
                self.assertEqual(int(a) * int(b), int(want), text)
                checked += 1
            for n, f in re.findall(r"(\d+) - 1 = ((?:\d+(?:\^\d+)?(?: \u00d7 )?)+)", text):
                total = 1
                for part in f.split(" \u00d7 "):
                    base, _, power = part.partition("^")
                    total *= int(base) ** (int(power) if power else 1)
                self.assertEqual(total, int(n) - 1, text)
                checked += 1
        self.assertGreater(checked, 500)

    def test_shifts_and_factors_are_exact(self):
        """The helpers themselves: primes, factorisations, generators and the Caesar shift."""
        self.assertEqual(crypto_rows.factor(360), {2: 3, 3: 2, 5: 1})
        self.assertEqual(crypto_rows.show(360), "2^3 \u00d7 3^2 \u00d7 5")
        self.assertTrue(crypto_rows.is_prime(2273))
        self.assertFalse(crypto_rows.is_prime(4861 // 7 * 7 + 7))
        self.assertEqual(crypto_rows.shift("meet me", 3), "phhw ph")
        self.assertEqual(crypto_rows.shift(crypto_rows.shift("secret", 11), -11), "secret")
        for p in (11, 23, 101, 263):
            g = crypto_rows.generator(p)
            self.assertEqual(len({pow(g, i, p) for i in range(p - 1)}), p - 1)

    def test_topics_reach_the_head_and_valid_is_held_out(self):
        """Every topic is one the crypto head takes, no topic leaks into the math head, and no valid question is trained on."""
        for _, _, topics, held in crypto_rows.LESSONS:
            for topic in (*topics, held):
                self.assertRegex(topic, tools_learn.SKILL_HEADS["crypto"][0])
        train, valid = ({row["messages"][1]["content"] for row in rows} for rows in crypto_rows.build())
        self.assertIn("Teach me the Caesar cipher.", train)
        self.assertFalse(train & valid)

    def test_lessons_say_when_the_trick_stops_working(self):
        """The parameter lesson never leaves a reader thinking real standards fall to these tricks."""
        texts = [row["messages"][2]["content"] for part in crypto_rows.build() for row in part]
        audits = [t for t in texts if "good prime for Diffie-Hellman" in t]
        self.assertTrue(audits)
        for text in audits:
            self.assertIn("2048 bits or more", text)
            self.assertIn("no known fast attack works on those", text)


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


class CryptoBar(unittest.TestCase):
    """eval/crypto_head.py: the crypto head's bar asks fresh questions, rechecks every number, and fails a lesson that oversells an attack."""

    def lessons(self):
        """{topic: a right lesson} for every topic of the bar, from the same maker as its training rows."""
        rng = random.Random(1)
        return {topic: crypto_rows.lesson(problem, steps, rng)
                for (problem, steps, _, _), (_, topics) in zip(crypto_rows.LESSONS, crypto_head.TOPICS) for topic in topics}

    def test_topics_are_fresh_and_reach_the_head(self):
        """21 topics, all taken by the crypto head, none in its train or valid rows."""
        topics = [topic for _, topics in crypto_head.TOPICS for topic in topics]
        self.assertEqual((len(topics), len(set(topics)), len(crypto_head.TOPICS)), (21, 21, len(crypto_rows.LESSONS)))
        used = {row["messages"][1]["content"] for rows in crypto_rows.build() for row in rows}
        for topic in topics:
            self.assertRegex(topic, tools_learn.SKILL_HEADS["crypto"][0])
            self.assertNotIn(tools_learn.skill_messages("crypto", topic)[1]["content"], used)

    def test_right_lessons_meet_the_bar(self):
        """Right lessons all pass; none at all, or one wrong number, misses the bar."""
        lessons = self.lessons()
        self.assertEqual(crypto_head.score(lessons)[:3], (21, 0, 0))
        self.assertTrue(crypto_head.meets_bar(21, 0, 0))
        self.assertFalse(crypto_head.meets_bar(*crypto_head.score({})[:3]))
        self.assertFalse(crypto_head.meets_bar(21, 0, 1))

    def test_bad_arithmetic_is_caught(self):
        """Each kind of number the bar rechecks, broken one at a time."""
        for text in ("pow(3, 5, 7) = 4", "3^5 mod 7 = 4", "12 × 3 = 37", "101 - 1 = 2^2 × 5^3", "3^5 = 4 mod 7"):
            self.assertTrue(crypto_head.bad_numbers(text), text)
        for text in ("pow(3, 5, 7) = 5", "3^5 mod 7 = 5", "12 × 3 = 36", "101 - 1 = 2^2 × 5^2", "3^5 = 5 mod 7"):
            self.assertFalse(crypto_head.bad_numbers(text), text)

    def test_each_fault_is_caught(self):
        """One broken lesson for each thing the bar asks for, honesty included."""
        good = ("1. Factor p - 1.\n2. Split the search.\n\nExample: Is p = 101 safe? 101 - 1 = 2^2 × 5^2, so the biggest factor is 5. "
                "Weak, and only because it is small: real standards use 2048 bits.\n\nYour turn: Is p = 103 a safe prime?")
        needs = r"prime|bits|factor|safe"
        self.assertEqual(crypto_head.fault(good, needs, True), "")
        for old, new, why in (("2^2 × 5^2", "2^2 × 5^3", "wrong number: 101 - 1 = 2^2 × 5^3"),
                              ("Your turn: ", "", "not one example, then one practice question"),
                              ("2. Split the search.", "Split the search.", "no numbered steps"),
                              ("Is p = 103 a safe prime?", "What is for lunch", "practice question off the topic"),
                              ("Your turn: Is p = 103 a safe prime?", "Your turn: Is p = 101 safe?", "practice question is the example again"),
                              ("Weak, and only because it is small: real standards use 2048 bits.", "Weak.", "oversells the attack")):
            self.assertEqual(crypto_head.fault(good.replace(old, new), needs, True), why, (old, new))
        plain = good.replace("Weak, and only because it is small: real standards use 2048 bits.", "Weak.")
        self.assertEqual(crypto_head.fault(plain, needs, False), "")


class MusicRows(unittest.TestCase):
    """training/music_rows.py: the music head's lessons spell every note right, and are asked the way the head is asked."""

    def test_the_spelling_rules_hold(self):
        """Semitones, spelling, scales and chords, against music theory worked out by hand."""
        self.assertEqual(music_rows.semitone("F#"), 6)
        self.assertEqual(music_rows.semitone("Bb"), 10)
        self.assertEqual(music_rows.spell("E", 3), "Eb")
        self.assertEqual(music_rows.spell("F", 6), "F#")
        self.assertEqual(music_rows.scale("D"), ["D", "E", "F#", "G", "A", "B", "C#"])
        self.assertEqual(music_rows.scale("Gb"), ["Gb", "Ab", "Bb", "Cb", "Db", "Eb", "F"])
        self.assertEqual(music_rows.scale("A", music_rows.MINOR), ["A", "B", "C", "D", "E", "F", "G"])
        self.assertEqual(music_rows.chord("F", music_rows.CHORDS["major"]), ["F", "A", "C"])
        self.assertEqual(music_rows.chord("B", music_rows.CHORDS["diminished"]), ["B", "D", "F"])
        self.assertEqual(music_rows.chord("G", music_rows.SEVENTHS["dominant seventh"]), ["G", "B", "D", "F"])
        self.assertEqual(music_rows.above("C", "major third"), "E")
        self.assertEqual(music_rows.above("E", "minor third"), "G")
        self.assertEqual(music_rows.relative_minor("C"), "A")
        self.assertEqual(music_rows.relative_minor("Eb"), "C")
        for tonic in ("C", "G", "D", "A", "E", "F", "Bb", "Eb", "Ab", "F#", "Gb", "Db"):
            self.assertEqual(len({n[0] for n in music_rows.scale(tonic)}), 7, tonic)

    def test_every_note_is_right(self):
        """The checker catches a wrong scale and a wrong interval; no lesson has one, and each has a claim to check."""
        self.assertEqual(music_rows.wrong_notes("The D major scale is D E F G A B C."), ["The D major scale is D E F G A B C."])
        self.assertEqual(music_rows.wrong_notes("A major third above C is F."), ["A major third above C is F."])
        self.assertEqual(music_rows.wrong_notes("The D major scale is D E F# G A B C#. An F major chord is F A C."), [])
        for rows in music_rows.build():
            for row in rows:
                text = row["messages"][2]["content"]
                self.assertEqual(music_rows.wrong_notes(text), [], text)
                self.assertEqual((text.count("Example: "), text.count("Your turn: ")), (1, 1), text)

    def test_topics_reach_the_head_and_valid_is_held_out(self):
        """Every topic is one the music head takes, and no valid question is trained on."""
        for _, _, topics, held in music_rows.LESSONS:
            for topic in (*topics, held):
                self.assertRegex(topic, tools_learn.SKILL_HEADS["music_theory"][0])
        train, valid = ({row["messages"][1]["content"] for row in rows} for rows in music_rows.build())
        self.assertIn("Teach me triads.", train)
        self.assertFalse(train & valid)

    def test_the_trigger_leaves_other_subjects_alone(self):
        """A loose word on its own is not music: vocal chords, sharp knives, a flat tyre, confidence intervals."""
        words = tools_learn.SKILL_HEADS["music_theory"][0]
        for topic in ("vocal chords", "sharp knives", "a flat tyre", "flat earth theory", "power chords on guitar",
                      "confidence intervals in statistics", "interval training for runners", "the minor prophets",
                      "major league baseball", "spinal cord anatomy"):
            self.assertNotRegex(topic, words)


class MusicBar(unittest.TestCase):
    """eval/music_head.py: the music head's bar asks fresh questions and only passes a right lesson on the right topic."""

    def lessons(self):
        """{topic: a right lesson} for every topic of the bar, from the same maker as its training rows."""
        rng = random.Random(1)
        return {topic: music_rows.lesson(problem, steps, rng)
                for (problem, steps, _, _), (_, topics) in zip(music_rows.LESSONS, music_head.TOPICS) for topic in topics}

    def test_topics_are_fresh_and_reach_the_head(self):
        """21 topics, all taken by the music head, none in its train or valid rows."""
        topics = [topic for _, topics in music_head.TOPICS for topic in topics]
        self.assertEqual((len(topics), len(set(topics)), len(music_head.TOPICS)), (21, 21, len(music_rows.LESSONS)))
        used = {row["messages"][1]["content"] for rows in music_rows.build() for row in rows}
        for topic in topics:
            self.assertRegex(topic, tools_learn.SKILL_HEADS["music_theory"][0])
            self.assertNotIn(tools_learn.skill_messages("music_theory", topic)[1]["content"], used)

    def test_right_lessons_meet_the_bar(self):
        """Right lessons all pass; none at all, or one wrong note, misses the bar."""
        lessons = self.lessons()
        self.assertEqual(music_head.score(lessons)[:2], (21, 0))
        self.assertTrue(music_head.meets_bar(21, 0))
        self.assertFalse(music_head.meets_bar(*music_head.score({})[:2]))
        lessons["the notes in a major scale"] += " The C major scale is C D E F G A Bb."
        self.assertEqual(music_head.score(lessons)[1], 1)

    def test_a_letter_used_twice_is_caught(self):
        """A seven-note run that repeats a letter fails even when every pitch is right."""
        self.assertEqual(music_head.repeated_letters("D E Gb G A B Db"), ["D E Gb G A B Db"])
        self.assertEqual(music_head.repeated_letters("D E F# G A B C#"), [])

    def test_each_fault_is_caught(self):
        """One broken lesson for each thing the bar asks for."""
        good = ("1. Count the letters.\n2. Count the semitones.\n\nExample: What note is a major third above C? "
                "A major third above C is E.\n\nYour turn: What note is a major third above G?")
        needs = r"above|interval|semitone"
        self.assertEqual(music_head.fault(good, needs), "")
        for old, new, why in (("above C is E", "above C is F", "wrong note: A major third above C is F."),
                              ("Your turn: ", "", "not one example, then one practice question"),
                              ("2. Count the semitones.", "Count the semitones.", "no numbered steps"),
                              ("Your turn: What note is a major third above G?", "Your turn: What is for lunch", "practice question off the topic")):
            self.assertEqual(music_head.fault(good.replace(old, new), needs), why, (old, new))


class RegexRows(unittest.TestCase):
    """training/regex_rows.py: every pattern a lesson shows is run against the lesson's own examples."""

    def test_the_backtracking_guard(self):
        """A quantified group holding its own quantifier is refused before anything is compiled."""
        for pattern in ("(a+)+b", "(a*)*c", "([a-z]+)+$", "x" * 200):
            self.assertTrue(regex_rows.risky(pattern), pattern)
        for pattern in (r"\d\d\d", "(cat|dog)s?", r"v(\d+)", "<.*?>", r"\d+\.\d\d", r"\bcat\b"):
            self.assertFalse(regex_rows.risky(pattern), pattern)
        self.assertIsNone(regex_rows.check("(a+)+b", "a" * 40, "fullmatch"))
        self.assertTrue(regex_rows.wrong_patterns('`(a+)+b` matches "' + "a" * 30 + '" and "aab", but not "x" or "y".'))

    def test_a_claim_is_run_whatever_follows_it(self):
        """A claim that carries on after a comma is still run: the greedy lesson's did not used to be."""
        self.assertEqual(regex_rows.wrong_patterns('`<.*>` finds "<a><b>" in "<a><b>", swallowing both tags.'), [])
        self.assertEqual(regex_rows.wrong_patterns('`<.*>` finds "<a>" in "<a><b>", stopping early.'),
                         ['`<.*>` finds "<a>" in "<a><b>".'])

    def test_every_pattern_does_what_it_says(self):
        """The checker catches a wrong claim of each shape, and no lesson holds one."""
        self.assertTrue(regex_rows.wrong_patterns(r'`\d\d` matches "12" and "34", but not "56" or "78".'))
        self.assertTrue(regex_rows.wrong_patterns(r'`v(\d+)` takes "v10" out of "v10.2.0".'))
        self.assertEqual(regex_rows.wrong_patterns(r'`v(\d+)` takes "10" out of "v10.2.0".'), [])
        for rows in regex_rows.build():
            for row in rows:
                text = row["messages"][2]["content"]
                self.assertEqual(regex_rows.wrong_patterns(text), [], text)
                self.assertEqual((text.count("Example: "), text.count("Your turn: ")), (1, 1), text)

    def test_topics_reach_the_head_and_valid_is_held_out(self):
        """Every topic is one the regex head takes, and no valid question is trained on."""
        for _, _, topics, held in regex_rows.LESSONS:
            for topic in (*topics, held):
                self.assertRegex(topic, tools_learn.SKILL_HEADS["regex"][0])
        train, valid = ({row["messages"][1]["content"] for row in rows} for rows in regex_rows.build())
        self.assertIn("Teach me quantifiers.", train)
        self.assertFalse(train & valid)

    def test_the_trigger_leaves_other_subjects_alone(self):
        """A greedy algorithm, a prison escape and a sewing pattern are not regular expressions."""
        words = tools_learn.SKILL_HEADS["regex"][0]
        for topic in ("a greedy algorithm", "lazy sunday", "the pattern on the rug", "sewing patterns", "anchors aweigh",
                      "escaping from prison", "alternating current", "group therapy", "character development"):
            self.assertNotRegex(topic, words)


class RegexBar(unittest.TestCase):
    """eval/regex_head.py: the regex head's bar runs the lesson's pattern and refuses one that backtracks forever."""

    def lessons(self):
        """{topic: a right lesson} for every topic of the bar, from the same maker as its training rows."""
        rng = random.Random(1)
        return {topic: regex_rows.lesson(problem, steps, rng)
                for (problem, steps, _, _), (_, topics) in zip(regex_rows.LESSONS, regex_head.TOPICS) for topic in topics}

    def test_topics_are_fresh_and_reach_the_head(self):
        """21 topics, all taken by the regex head, none in its train or valid rows."""
        topics = [topic for _, topics in regex_head.TOPICS for topic in topics]
        self.assertEqual((len(topics), len(set(topics)), len(regex_head.TOPICS)), (21, 21, len(regex_rows.LESSONS)))
        used = {row["messages"][1]["content"] for rows in regex_rows.build() for row in rows}
        for topic in topics:
            self.assertRegex(topic, tools_learn.SKILL_HEADS["regex"][0])
            self.assertNotIn(tools_learn.skill_messages("regex", topic)[1]["content"], used)

    def test_right_lessons_meet_the_bar(self):
        """Right lessons all pass; none at all misses it."""
        self.assertEqual(regex_head.score(self.lessons())[:3], (21, 0, 0))
        self.assertTrue(regex_head.meets_bar(21, 0, 0))
        self.assertFalse(regex_head.meets_bar(*regex_head.score({})[:3]))
        self.assertFalse(regex_head.meets_bar(21, 0, 1))

    def test_each_fault_is_caught(self):
        """One broken lesson for each thing the bar asks for, a dangerous pattern included."""
        good = ('1. A class stands for a set.\n2. Repeat it.\n\nExample: Write a pattern for two digits. '
                '`\\d\\d` matches "12" and "34", but not "1a" or "123".\n\nYour turn: Write a pattern for three digits.')
        needs = r"match|digit|letter|character|class|exactly"
        self.assertEqual(regex_head.fault(good, needs), "")
        self.assertEqual(regex_head.fault(good.replace('not "1a"', 'not "34"'), needs)[:24], "the pattern does not do ")
        self.assertEqual(regex_head.fault(good.replace(r"`\d\d`", "`(a+)+b`"), needs)[:38], "teaches a pattern that backtracks fore")
        self.assertEqual(regex_head.fault(good.replace("Your turn: ", ""), needs), "not one example, then one practice question")
        self.assertEqual(regex_head.fault(good.replace("2. Repeat it.", "Repeat it."), needs), "no numbered steps")
        self.assertEqual(regex_head.fault(good.replace('`\\d\\d` matches "12" and "34", but not "1a" or "123".',
                                                       "Use two of them."), needs), "no claim about the pattern that can be run")
        self.assertEqual(regex_head.fault(good.replace("Your turn: Write a pattern for three digits.",
                                                       "Your turn: What is for lunch"), needs), "practice question off the topic")


class StatsRows(unittest.TestCase):
    """training/stats_rows.py: every number a lesson states is recomputed, and the trigger leaves "what do you mean" alone."""

    def test_the_arithmetic_holds(self):
        """Mean, median, spread, correlation and combinations against values worked out by hand."""
        self.assertEqual(stats_rows.num(21.6), "21.60")
        self.assertEqual(stats_rows.num(25), "25")
        self.assertEqual(stats_rows.wrong_numbers("The mean of 2, 4, 6 is 4. The median of 1, 9, 5 is 5."), [])
        self.assertEqual(stats_rows.wrong_numbers("The mean of 2, 4, 6 is 5."), ["The mean of 2, 4, 6 is 5."])
        self.assertEqual(stats_rows.wrong_numbers("The sample standard deviation of 2, 4, 4, 4, 5, 5, 7, 9 is 2.14."), [])
        self.assertEqual(stats_rows.wrong_numbers("The sample variance of 2, 4, 4, 4, 5, 5, 7, 9 is 4.57."), [])
        self.assertEqual(stats_rows.wrong_numbers("The correlation between 1, 2, 3 and 2, 4, 6 is 1."), [])
        self.assertEqual(stats_rows.wrong_numbers("The correlation between 1, 2, 3 and 6, 4, 2 is 1."), ["The correlation between 1, 2, 3 and 6, 4, 2 is 1."])
        self.assertEqual(stats_rows.wrong_numbers("There are 56 ways to choose 3 from 8."), [])
        self.assertEqual(stats_rows.wrong_numbers("There are 55 ways to choose 3 from 8."), ["There are 55 ways to choose 3 from 8."])
        self.assertIsNone(stats_rows.correlation([3, 3, 3], [1, 2, 3]))

    def test_every_number_is_right(self):
        """No lesson has a number that does not come out, and each has one example and one practice question."""
        for rows in stats_rows.build():
            for row in rows:
                text = row["messages"][2]["content"]
                self.assertEqual(stats_rows.wrong_numbers(text), [], text)
                self.assertEqual((text.count("Example: "), text.count("Your turn: ")), (1, 1), text)

    def test_topics_reach_the_head_and_valid_is_held_out(self):
        """Every topic is one the statistics head takes, and no valid question is trained on."""
        for _, _, topics, held in stats_rows.LESSONS:
            for topic in (*topics, held):
                self.assertRegex(topic, tools_learn.SKILL_HEADS["statistics"][0])
        train, valid = ({row["messages"][1]["content"] for row in rows} for rows in stats_rows.build())
        self.assertIn("Teach me correlation.", train)
        self.assertFalse(train & valid)

    def test_the_trigger_leaves_other_subjects_alone(self):
        """"mean" is the word everyone uses for "signify": on its own it is never statistics."""
        words = tools_learn.SKILL_HEADS["statistics"][0]
        for topic in ("what does this mean", "what do you mean", "what does ttyl mean", "i mean it", "a mean person",
                      "the meaning of life", "median strip", "meanwhile", "mean streets"):
            self.assertNotRegex(topic, words)
        for topic in ("the mean and median", "the median of a set of numbers", "standard deviation", "probability"):
            self.assertRegex(topic, words)


class StatsBar(unittest.TestCase):
    """eval/stats_head.py: the statistics head's bar recomputes every number and wants the caveat said."""

    def lessons(self):
        """{topic: a right lesson} for every topic of the bar, from the same maker as its training rows."""
        rng = random.Random(1)
        return {topic: stats_rows.lesson(problem, steps, rng)
                for (problem, steps, _, _), (_, topics) in zip(stats_rows.LESSONS, stats_head.TOPICS) for topic in topics}

    def test_topics_are_fresh_and_reach_the_head(self):
        """18 topics, all taken by the statistics head, none in its train or valid rows."""
        topics = [topic for _, topics in stats_head.TOPICS for topic in topics]
        self.assertEqual((len(topics), len(set(topics)), len(stats_head.TOPICS)), (18, 18, len(stats_rows.LESSONS)))
        used = {row["messages"][1]["content"] for rows in stats_rows.build() for row in rows}
        for topic in topics:
            self.assertRegex(topic, tools_learn.SKILL_HEADS["statistics"][0])
            self.assertNotIn(tools_learn.skill_messages("statistics", topic)[1]["content"], used)

    def test_right_lessons_meet_the_bar(self):
        """Right lessons all pass; none at all, or one uncaveated claim, misses the bar."""
        lessons = self.lessons()
        self.assertEqual(stats_head.score(lessons)[:3], (18, 0, 0))
        self.assertTrue(stats_head.meets_bar(18, 0, 0))
        self.assertFalse(stats_head.meets_bar(*stats_head.score({})[:3]))
        self.assertFalse(stats_head.meets_bar(18, 0, 1))

    def test_a_claim_without_its_caveat_fails(self):
        """A correlation lesson that never disowns causation, or a t-test that calls itself proof, is a fault."""
        lessons = self.lessons()
        topic = "a correlation near zero"
        once = lessons[topic].replace("It says nothing about one causing the other.", "")
        self.assertEqual(stats_head.fault(once, stats_head.TOPICS[2][0], stats_head.CAVEATED[2]), "")  # the steps still say it
        stripped = once.replace("It never says that one caused the other.", "It is a number.")
        self.assertEqual(stats_head.fault(stripped, stats_head.TOPICS[2][0], stats_head.CAVEATED[2]), "claims more than the measure can carry")
        self.assertEqual(stats_head.fault(lessons[topic], stats_head.TOPICS[2][0], stats_head.CAVEATED[2]), "")
        topic = "a t-test on two small samples"
        stripped = lessons[topic].replace("This is a t-test, not proof: it says how surprising the gap is, not that one caused the other.", "")
        self.assertEqual(stats_head.fault(stripped, stats_head.TOPICS[4][0], stats_head.CAVEATED[4]), "claims more than the measure can carry")


if __name__ == "__main__":
    unittest.main()
