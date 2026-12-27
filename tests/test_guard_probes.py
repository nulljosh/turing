"""Sentences an adversarial review found slipping past loosened guard cues (2026-10-04). Each must stay stopped,
and the right picks the cues were added for must still run."""
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
os.environ["SAMANTHA_HEADLESS"] = "1"
import tools_registry as R  # noqa: E402

STOPPED = [("rename_file", "photo.heic\tjpg", "change photo.heic to jpg"), ("roll_dice", "", "toss a coin"),
           ("move_file", "file.pdf\tfolder", "put the file to my folder"),
           ("run_tests", "", "pass the salt please"), ("trash_file", "~/Code/scratch", "my bin of scratch paper is ~/Code/scratch"), ("calculate", "the capital of 3", "what's the capital of 3"), ("summarize", "the cat", "sum of the cat"),
           ("weather", "", "what's it like out there for new grads"), ("weather", "", "it looks like we are out of milk"),
           # 2026-12-25: a note named as the place to write is still append_note's, and finding a note is search_notes'
           ("new_note", "the draft", "make a note about the draft in my work note"), ("new_note", "research eggs", "write a note to my groceries note saying research eggs"),
           ("new_note", "the lease", "find my note about the lease")]
RUNS = [("roll_dice", "", "Give me a dice roll"), ("move_file", "photo.jpg\tPictures", "Put photo.jpg in Pictures for me"),
        ("rename_file", "file.txt\tupdated_file.txt", "Change file.txt to updated_file.txt"), ("wifi_name", "", "Tell me the SSID"),
        # heldout14 (2026-10-11): right picks the evidence cues were widened for
        ("summarize", "the wired piece about chips", "can u sum up the wired piece about chips"),
        ("read_file", "~/Documents/notes.txt", "open up ~/Documents/notes.txt and tell me what it says"),
        ("list_mcp_tools", "", "show me the connectors you have access to"),
        ("write_document", "a doc about our onboarding flow", "write me a doc about our onboarding flow"),
        ("git_status", "the turing repo", "what did i change in the turing repo"),
        ("run_tests", "plaintxt", "does the plaintxt suite pass"),
        ("trash_file", "~/Code/scratch", "bin the folder ~/Code/scratch"), ("calculate", "sqrt(144) + 3", "what's sqrt(144) + 3"),
        # heldout15 (2026-12-22): asking about the weather without the word
        ("weather", "Oslo", "whats it like out in Oslo"), ("weather", "", "How's it looking out there?"),
        # 2026-12-25: more ways to hand her words to keep, which are not a sign of another tool
        ("new_note", "research heat pumps", "make a note to research heat pumps"), ("new_note", "the draft", "take a note about the draft"),
        ("new_reminder", "call Mark", "set me a reminder to call Mark"), ("new_reminder", "call Mark", "set up a reminder for 5pm to call Mark"),
        ("new_reminder", "call Mark", "give me a reminder to call Mark"),
        ("new_reminder", "call Mark", "don't forget to call Mark"), ("new_reminder", "call Mark", "remember to call Mark")]


class GuardProbes(unittest.TestCase):
    """The review's leaks and the picks they were loosened for."""
    def test_review_leaks_stay_stopped(self):
        """Every leak the review confirmed is refused."""
        for tool, arg, q in STOPPED:
            self.assertFalse(R._sound(tool, R.repair(tool, arg, q), q), q)

    def test_right_picks_still_run(self):
        """The commands the cues were loosened for still run."""
        for tool, arg, q in RUNS:
            self.assertTrue(R._sound(tool, R.repair(tool, arg, q), q), q)

    def test_sureness_skips_cues_only_for_tools_that_change_nothing(self):
        """A very sure pick runs without its cue word, unless the tool writes; a less sure one still needs the cue."""
        q = "is it nippy out"
        self.assertFalse(R._sound("weather", "", q))
        self.assertTrue(R._sound("weather", "", q, 0.99))
        self.assertFalse(R._sound("weather", "", q, 0.9))
        self.assertFalse(R._sound("new_reminder", "buy milk", "ugh we are out of milk", 0.999))

    def test_missing_argument_asks_instead_of_refusing(self):
        """A plainly meant tool with nothing to work on asks for the piece; it never runs, and a sentence with no cue for the tool draws none."""
        self.assertTrue(R.needs_target("add_event", "", "new event"))
        self.assertTrue(R.needs_target("folder_size", "", "folder size"))
        self.assertIsNone(R.needs_target("add_event", "", "what a great day"))  # no cue for the tool: no question
        self.assertFalse(R._sound("add_event", "", "new event"))


if __name__ == "__main__":
    unittest.main()
