"""The harness: it shows the tool log, asks before writes, remembers, and never lets a no through."""
import os
import sys
import unittest
from unittest import mock

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import harness
import tools
import tools_apps


class HarnessTests(unittest.TestCase):
    """Uses a mocked _run so no note is ever really made."""

    def session(self, answer):
        """A session whose confirm answers as told, plus the lists of what was asked and shown."""
        asked, shown = [], []
        s = harness.Session(confirm=lambda n, a: asked.append((n, a)) or answer, log=shown.append)
        return s, asked, shown

    def test_a_no_stops_the_write(self):
        """A no stops the write."""
        s, asked, shown = self.session(False)
        with mock.patch.object(tools_apps, "_app") as run:
            self.assertEqual(s.ask("take a note buy milk"), "Okay, I will not.")
        run.assert_not_called()
        self.assertEqual(asked, [("new_note", ("buy milk",))])
        self.assertEqual(shown, ["  [new_note(buy milk)]"])

    def test_a_yes_runs_it_once(self):
        """A yes runs it once."""
        s, asked, _ = self.session(True)
        with mock.patch.object(tools_apps, "_app") as run:
            self.assertEqual(s.ask("take a note buy milk"), "Noted: buy milk")
        self.assertEqual(run.call_count, 1)
        self.assertEqual(len(asked), 1)

    def test_reads_never_ask(self):
        """Reads never ask."""
        s, asked, shown = self.session(False)
        self.assertEqual(s.ask("calculate 17*23"), "391")
        self.assertEqual(asked, [])
        self.assertEqual(shown, ["  [calculate(17*23)]"])

    def test_it_remembers_what_it_did(self):
        """It remembers what it did."""
        s, _, _ = self.session(False)
        s.ask("calculate 2+2")
        s.ask("roman numerals for 2026")
        self.assertEqual(s.recall(), "calculate 2+2: [calculate(2+2)]\nroman numerals for 2026: [roman_numeral(2026)]")
        self.assertEqual(s.ask("what did you just do"), s.recall())

    def test_a_broken_tool_is_a_reply_not_a_crash(self):
        """A tool whose command is missing or hangs says so, the chat keeps going, and the turn is recorded."""
        import subprocess
        s, _, _ = self.session(True)
        with mock.patch("subprocess.run", side_effect=FileNotFoundError(2, "No such file", "osascript")):
            reply = s.ask("set the volume to 30")
        self.assertEqual(reply, "I tried set_volume(30), but it did not work: osascript is not on this machine.")
        with mock.patch("subprocess.run", side_effect=subprocess.TimeoutExpired("osascript", 10)):
            self.assertIn("longer than 10 seconds", s.ask("set the volume to 40"))
        self.assertEqual(s.ask("calculate 2+2"), "4")
        self.assertEqual(len(s.history), 3)

    def test_photoshop_means_the_photo_editor_this_mac_has(self):
        """"open photoshop" opens Pixelmator when there is no Photoshop, and Photoshop when there is."""
        with mock.patch.object(tools, "installed_apps", return_value={"pixelmator pro": "Pixelmator Pro"}):
            self.assertEqual(tools._app_match("photoshop"), "Pixelmator Pro")
        with mock.patch.object(tools, "installed_apps", return_value={"adobe photoshop 2026": "Adobe Photoshop 2026", "pixelmator pro": "Pixelmator Pro"}):
            self.assertEqual(tools._app_match("adobe photoshop"), "Adobe Photoshop 2026")

    def test_a_photo_edit_asks_first(self):
        """An exact photo command is a write: it is shown and asked about before Pixelmator is touched."""
        s, asked, shown = self.session(False)
        with mock.patch.object(tools, "grayscale_image") as edit:
            self.assertEqual(s.ask("make ~/Desktop/cat.png black and white"), "Okay, I will not.")
        edit.assert_not_called()
        self.assertEqual(asked, [("grayscale_image", ("~/Desktop/cat.png",))])

    def test_again_repeats_the_last_command_and_still_asks(self):
        """"do that again" runs the last command once more, and a write asks again."""
        s, asked, _ = self.session(False)
        self.assertEqual(s.ask("again"), "Nothing to do again yet.")
        self.assertEqual(s.ask("calculate 6*7"), "42")
        self.assertEqual(s.ask("do that again"), "42")
        s.ask("take a note buy milk")
        self.assertEqual(s.ask("one more time"), "Okay, I will not.")
        self.assertEqual(len(asked), 2)

    def test_plain_commands_chain_without_a_model(self):
        """Two commands in one sentence both run, in order, each shown, and a write in the chain still asks."""
        s, asked, shown = self.session(False)
        with mock.patch.object(tools, "_run", return_value=""):
            self.assertEqual(s.ask("open youtube and set the volume to 20"), "Opened https://youtube.com in Chrome.\nVolume at 20.")
            self.assertEqual(shown, ["  [open_url(youtube)]", "  [set_volume(20)]"])
            reply = s.ask("calculate 6*7, then take a note buy milk")
        self.assertEqual(reply, "42\nSkipped new_note.")
        self.assertEqual(asked, [("new_note", ("buy milk",))])

    def test_an_and_inside_one_command_is_not_a_chain(self):
        """A route for the whole sentence wins, and a later step only a catch-all takes is words, not a command."""
        for command in ("open chrome and go to github.com", "make a logo for salt and pepper", "remind me to call mom and open the garage", "search for cats and dogs", "rock and roll"):
            self.assertIsNone(tools.chain(command), command)

    def test_a_searched_question_is_answered_with_its_source(self):
        """"google how tall is everest" opens the search and answers it; a non-question only opens the tab; a lookup that fails never fails the search."""
        import ask
        s, _, _ = self.session(False)
        with mock.patch.object(tools, "_run", return_value=""), \
             mock.patch.object(ask, "general_knowledge", return_value=("Everest is 8,849 m tall.", "Wikipedia")) as gk:
            self.assertEqual(s.ask("google how tall is everest"),
                             "Everest is 8,849 m tall. (Source: Wikipedia.)\nSearching for 'how tall is everest' in Chrome.")
            gk.assert_called_once_with("how tall is everest", hands=False)
            self.assertEqual(s.ask("google best pizza in vancouver"), "Searching for 'best pizza in vancouver' in Chrome.")
        with mock.patch.object(tools, "_run", return_value=""), mock.patch.object(ask, "general_knowledge", side_effect=OSError("offline")):
            self.assertEqual(s.ask("search for who painted the mona lisa"), "Searching for 'who painted the mona lisa' in Chrome.")
        with mock.patch.object(tools, "_run", return_value=""), mock.patch.object(ask, "general_knowledge", return_value=(None, ask.UNREACHABLE)):
            self.assertEqual(s.ask("google how tall is everest"), "Searching for 'how tall is everest' in Chrome.")

    def test_it_and_that_point_at_the_last_page(self):
        """"read it" reads the page she last opened, "open it" after a search opens that search, and with nothing opened they are not guessed."""
        s, _, shown = self.session(False)
        self.assertEqual(s.point_back("read it"), None)
        with mock.patch.object(tools, "_run", return_value=""), mock.patch.object(tools, "read_page", return_value="Hello page") as read:
            s.ask("go to github.com/nulljosh/turing")
            self.assertEqual(s.ask("read it"), "Hello page")
            read.assert_called_once_with("https://github.com/nulljosh/turing")
            self.assertEqual(s.ask("what does that page say"), "Hello page")
            s.ask("search for mlx lora")
            self.assertEqual(s.ask("open it again"), "Opened https://duckduckgo.com/?q=mlx+lora in Chrome.")
        self.assertIn("  [read_page(https://github.com/nulljosh/turing)]", shown)

    def test_plan_runs_nothing(self):
        """Plan runs nothing."""
        with mock.patch.object(tools, "_run", return_value="") as run:
            self.assertEqual(tools.plan("set the volume to 30"), [("set_volume", ("30",))])
            self.assertEqual(tools.plan("what is turing"), [])
        run.assert_not_called()
        self.assertTrue(callable(tools.set_volume) and tools.set_volume.__name__ == "set_volume")  # swapped back

    def test_a_question_is_handed_back_for_the_chat(self):
        """With or_none a sentence that is not a command comes back as None and is not recorded, so chat.py can answer it."""
        s, _, _ = self.session(False)
        with mock.patch.object(tools, "pick", return_value=None):
            self.assertIsNone(s.ask("what is the capital of france", or_none=True))
            self.assertEqual(s.history, [])
            self.assertEqual(s.ask("calculate 2+2", or_none=True), "4")

    def test_every_write_is_a_real_tool(self):
        """Every write is a real tool."""
        self.assertLessEqual(tools.WRITES, set(tools.TOOLS))


class AgentGrounding(unittest.TestCase):
    """The multi-step agent answers only after a tool or a fetched page: its own words alone are a guess."""

    def reply(self, *messages):
        """A stand-in Ollama that answers each request with the next message."""
        queue = list(messages)

        def urlopen(req, timeout=None):
            """Hand back the next scripted message."""
            import io, json
            return io.BytesIO(json.dumps({"message": queue.pop(0)}).encode())
        return mock.patch("urllib.request.urlopen", side_effect=urlopen)

    def test_an_answer_with_no_tool_is_handed_back(self):
        """No tool call and no page: None, so the answer chain looks it up instead (score.py caught invented answers)."""
        with self.reply({"role": "assistant", "content": "The loss chart is typically sourced from a backend API."}):
            self.assertIsNone(tools.agent("How does the landing page get its loss chart data?"))
        with self.reply({"role": "assistant", "content": '{"name": "memory_usage", "arguments": {"}}'}):
            self.assertIsNone(tools.agent("How long does an answer take?"))

    def test_an_answer_after_a_tool_stands(self):
        """A tool ran, so the closing answer is read from its result and kept."""
        call = {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "flip_coin", "arguments": {}}}]}
        with self.reply(call, {"role": "assistant", "content": "It came up heads."}):
            self.assertEqual(tools.agent("flip a coin and tell me"), "It came up heads.")

    def test_questions_her_faq_answers_skip_her_hands(self):
        """The FAQ outranks the picker and agent, never an exact route: "how much memory does it use" is about her."""
        with mock.patch.object(tools, "pick", side_effect=AssertionError("picked")), mock.patch.object(tools, "agent", side_effect=AssertionError("agent")):
            self.assertIsNone(tools.do("How long does it take to get an answer, and how much memory does it use?"))
        self.assertIn("4", tools.do("calculate 2+2"))  # exact routes still answer first

    def test_a_tab_needs_a_word_for_it(self):
        """current_tab only when the sentence speaks of a tab, page or browser: "what's blocked in this project" is not one."""
        self.assertFalse(tools._sound("current_tab", "", "What's blocked or paused in this project right now?"))
        self.assertTrue(tools._sound("current_tab", "", "what page am i on"))

    def test_round_eight_tools_need_their_own_word(self):
        """The 36 tools round eight covered had no evidence words yet: a canonical phrasing for each still
        passes, and a sentence with no word for that tool still gets refused, same bar as the older tools."""
        self.assertTrue(tools._sound("dark_mode", "off", "switch to light mode"))
        self.assertFalse(tools._sound("dark_mode", "off", "what should i focus on today"))
        self.assertTrue(tools._sound("do_not_disturb", "off", "turn off do not disturb"))
        self.assertFalse(tools._sound("do_not_disturb", "off", "what's my git status"))
        self.assertTrue(tools._sound("copy_file", "~/desktop/a.txt\t~/documents", "copy ~/desktop/a.txt to ~/documents"))
        self.assertFalse(tools._sound("copy_file", "~/desktop/a.txt\t~/documents", "what's on my calendar tomorrow"))
        self.assertTrue(tools._sound("git_status", "", "what's my git status"))
        self.assertFalse(tools._sound("git_status", "", "what's the commit history"))
        self.assertTrue(tools._sound("open_prs", "", "any open pull requests"))
        self.assertFalse(tools._sound("open_prs", "", "kick off the tests"))

    def test_round_nine_tools_need_their_own_word(self):
        """Round nine's guard gaps: a day/week window is evidence for free_when, "urgent" for
        needs_attention, "space"/"take up" for folder_size, a resolved path's own folder name
        counts as evidence for zip_file/folder_size, and append_note recovers its note name even
        when the model folds it into the copied text instead of splitting on tab."""
        self.assertTrue(tools._sound("free_when", "next tuesday", "how does my schedule look next tuesday"))
        self.assertFalse(tools._sound("free_when", "next tuesday", "what's the weather like today"))
        self.assertTrue(tools._sound("needs_attention", "", "what's urgent for me right now"))
        self.assertFalse(tools._sound("needs_attention", "", "what time is it in tokyo"))
        self.assertTrue(tools._sound("folder_size", "~/Pictures", "how much space is my pictures folder taking up"))
        self.assertFalse(tools._sound("folder_size", "~/Pictures", "what's on my calendar tomorrow"))
        self.assertTrue(tools._sound("zip_file", "~/Desktop", "zip the desktop folder for me"))
        self.assertFalse(tools._sound("zip_file", "~/Desktop", "what's my wifi network called"))
        self.assertTrue(tools._sound("append_note", "buy milk to the note shopping", "please append buy milk to the note shopping"))
        self.assertFalse(tools._sound("append_note", "buy milk to nowhere", "please append buy milk to the note shopping"))

    def test_round_ten_thin_tools_need_their_own_word(self):
        """Round ten's guard gaps: resize_image and read_file had no evidence at all, so a wrong
        pick with its argument copied verbatim always passed; open_app and new_note had matching
        words leak in from mail, Finder, tab, test-suite and note/research phrasings that are
        really about a different tool. Canonical phrasings for the real tool still pass."""
        self.assertTrue(tools._sound("resize_image", "~/a.png to 500", "resize ~/a.png to 500"))
        self.assertFalse(tools._sound("resize_image", "~/Desktop/dog.jpeg", "make ~/Desktop/dog.jpeg bigger"))
        self.assertTrue(tools._sound("read_file", "~/notes.txt", "read the file ~/notes.txt"))
        self.assertFalse(tools._sound("read_file", "sales.csv", "crunch the numbers in sales.csv"))
        self.assertTrue(tools._sound("open_app", "chrome", "open chrome"))
        self.assertFalse(tools._sound("open_app", "the bank", "new email from the bank"))
        self.assertFalse(tools._sound("open_app", "nimble", "open nimble in the finder"))
        self.assertFalse(tools._sound("open_app", "reddit", "go to the reddit tab"))
        self.assertFalse(tools._sound("open_app", "tests", "kick off the tests"))
        self.assertTrue(tools._sound("new_note", "about the meeting", "write a note about the meeting"))
        self.assertFalse(tools._sound("new_note", "qwen3 benchmarks", "write a brief on qwen3 benchmarks"))
        self.assertFalse(tools._sound("new_note", "car insurance", "do my notes mention car insurance"))

    def test_round_eleven_tools_need_their_own_word(self):
        """Round eleven's guard gaps: bare arithmetic questions ("what is 2+2") firing calculate
        even though calculate() itself can't parse a word operator like "times"; open_app catching
        any phrasal go-to/pull-up/click verb, a uuid/guid, "prs" or her own name; recent_downloads'
        own "downloads folder" phrasing; a question word marking ask_document, not find_in_document;
        days_until's own "until"/"sleeps"; folder_size's own "take up"; a browser tab or URL marking
        read_tab/read_page, not read_document; weather's own topic leaking into web_search; date_math
        needing a real argument. Canonical phrasings for the real tool still pass."""
        self.assertTrue(tools._sound("calculate", "8*9", "calculate 8*9"))
        # 7.27: calculate() reads spoken operators now, so a sum that works out runs even after "what is"
        self.assertTrue(tools._sound("calculate", "2+2", "what is 2+2"))
        self.assertTrue(tools._sound("calculate", "10 times 7", "what is 10 times 7"))
        self.assertFalse(tools._sound("calculate", "5 km in miles", "what's 5 km in miles"))
        self.assertFalse(tools._sound("calculate", "100 fahrenheit", "how many celsius is 100 fahrenheit"))
        self.assertTrue(tools._sound("open_app", "chrome", "open chrome"))
        self.assertFalse(tools._sound("open_app", "reddit", "pull up reddit"))
        self.assertFalse(tools._sound("open_app", "youtube", "i want to go to youtube"))
        self.assertFalse(tools._sound("open_app", "sign in", "click Sign in"))
        self.assertFalse(tools._sound("open_app", "samantha", "samantha could you please any openings this week asap"))
        self.assertTrue(tools._sound("list_dir", "~/Desktop", "list the files on my desktop"))
        self.assertFalse(tools._sound("list_dir", "~/Downloads", "show me what's in my downloads folder"))
        self.assertTrue(tools._sound("ask_document", "the deadline\t~/plan.pdf", "in the document ~/plan.pdf, what is the deadline"))
        self.assertFalse(tools._sound("find_in_document", "the deadline\t~/plan.pdf", "in the document ~/plan.pdf, what is the deadline"))
        self.assertTrue(tools._sound("days_until", "2027-03-14", "how many days until 2027-03-14"))
        self.assertFalse(tools._sound("date_math", "2027-03-14", "how many sleeps until 2027-03-14"))
        self.assertFalse(tools._sound("date_math", "", "what's today's date"))
        self.assertTrue(tools._sound("folder_size", "~/Desktop", "how big is ~/Desktop"))
        self.assertFalse(tools._sound("disk_space", "", "how much space does ~/Desktop take up"))
        self.assertFalse(tools._sound("read_document", "the docs tab", "what does the docs tab say"))
        self.assertFalse(tools._sound("web_search", "the weather in vancouver", "look up the weather in vancouver"))

    def test_round_thirteen_no_evidence_tools_and_general_knowledge_abstain(self):
        """Round thirteen's guard gaps: a set of no-argument tools (screenshot, clipboard, battery,
        weather, calendar_today, current_date, feedback_summary, list_mcp_tools) and thin-argument
        text tools (base64, reverse_text, shout, json_pretty) had zero _EVIDENCE, so any pick passed
        trivially on an empty or coincidental argument. Also: a question shaped like trivia or
        opinion ("what's a good song to play", "is it cold in Paris usually") must not fire a
        knowledge-sensitive utility tool just because it shares a bare word, while the same tool's
        own real, personal-context phrasing still passes."""
        self.assertTrue(tools._sound("screenshot", "", "take a screenshot"))
        self.assertTrue(tools._sound("screenshot", "", "get a picture of my screen"))
        self.assertFalse(tools._sound("screenshot", "", "what's a good picture to use as a wallpaper"))
        self.assertTrue(tools._sound("clipboard", "", "what's on my clipboard"))
        self.assertTrue(tools._sound("clipboard", "", "what did i just copy"))
        self.assertTrue(tools._sound("battery", "", "how much juice is left"))
        self.assertFalse(tools._sound("battery", "", "why is a battery measured in volts"))
        self.assertTrue(tools._sound("weather", "", "what's the weather"))
        self.assertTrue(tools._sound("weather", "vancouver", "how cold is it in vancouver"))
        self.assertFalse(tools._sound("weather", "", "is it cold in paris usually"))
        self.assertTrue(tools._sound("calendar_today", "", "what's on my calendar today"))
        self.assertTrue(tools._sound("music", "playing", "who is this artist"))
        self.assertFalse(tools._sound("flip_coin", "", "which coin is usually worth more, a penny or a nickel"))
        self.assertTrue(tools._sound("flip_coin", "", "flip a coin"))
        self.assertFalse(tools._sound("json_pretty", "{}", "why does json even exist"))
        self.assertTrue(tools._sound("json_pretty", '{"a": 1}', 'pretty print {"a": 1}'))

    def test_round_fifteen_wrong_tools_stand_down(self):
        """Round fifteen: a wrong pick with a copied argument and no word about the tool itself, or a word
        that names another tool's domain, does not fire. The tool's own phrasing still does."""
        self.assertFalse(tools._sound("flip_image", "hello there", "flip hello there backwards"))
        self.assertTrue(tools._sound("flip_image", "~/a.png", "mirror ~/a.png"))
        self.assertFalse(tools._sound("time_in", "5pm pst in paris", "what time is 5pm pst in paris"))
        self.assertTrue(tools._sound("time_in", "paris", "what time is it in paris"))
        self.assertFalse(tools._sound("date_math", "denver", "how late is it in denver"))
        self.assertTrue(tools._sound("date_math", "10 days from now", "what date is 10 days from now"))
        self.assertFalse(tools._sound("say", "goodbye in german", "how would i say goodbye in german"))
        self.assertFalse(tools._sound("say", "the ride", "i wanted to say thanks for the ride"))
        self.assertTrue(tools._sound("say", "dinner is ready", "say dinner is ready"))
        self.assertFalse(tools._sound("new_note", "call mom to my todo", "add call mom to my todo note"))
        self.assertFalse(tools._sound("cpu_load", "", "is my ram full"))
        self.assertFalse(tools._sound("shout", "zoom", "kill zoom, it hung"))
        self.assertFalse(tools._sound("web_search", "groceries", "search my notes for groceries"))
        self.assertFalse(tools._sound("system_info", "", "what wifi am i on"))
        self.assertTrue(tools._sound("calculate", "20% of 50", "whats 20% of 50"))
        self.assertTrue(tools._sound("paint_image", "~/a.jpg", "rebuild ~/a.jpg in pixelmator"))

    def test_round_sixteen_points_without_naming_asks_which(self):
        """Round sixteen: "trash this file" names the tool but not its target. A guessed target never runs; she
        asks which. Chit-chat and a named, sound target are not questions."""
        self.assertIn("Which file", tools.needs_target("trash_file", "~/Documents", "trash this file for me"))
        self.assertIn("Which image", tools.needs_target("crop_square", "original", "crop this image to a square"))
        self.assertIn("Which words", tools.needs_target("translate", "this to spanish", "translate this to spanish"))
        self.assertIsNone(tools.needs_target("trash_file", "~/a.txt", "trash ~/a.txt"))  # sound: runs, no question
        self.assertIsNone(tools.needs_target("open_app", "that", "that's so beautiful"))
        self.assertIsNone(tools.needs_target("zip_file", "", "that was a fun trip"))
        self.assertFalse(tools._sound("read_file", "~/x/roadmap.txt", "show me the text from this file"))
        self.assertTrue(tools._sound("read_file", "~/notes.txt", "read ~/notes.txt"))
        self.assertFalse(tools._sound("open_app", "traveling", "traveling really opens your mind"))
        self.assertFalse(tools._sound("music", "play", "i love collecting vinyl records"))
        self.assertTrue(tools._sound("music", "playing", "who sings this"))
        self.assertTrue(tools._sound("set_volume", "55", "turn it to 55"))
        # Round seventeen: music needs its own verb, and a no-argument tool ignores a stray argument.
        self.assertFalse(tools._sound("music", "pause", "this song keeps getting stuck in my head"))
        self.assertTrue(tools._sound("music", "pause", "cut the music"))
        self.assertTrue(tools._sound("music", "play", "put some music on"))
        self.assertTrue(tools._sound("needs_attention", "urgency", "what needs urgent action"))
        self.assertFalse(tools._sound("battery", "", "my battery of tests went well"))
        # Round nineteen: an app name is short and never a file; list_dir copies its folder; "a 45 second timer" is
        # 45 seconds; a file name is not a website; "the michael voice" is set_voice, "use your voice to say" is say.
        self.assertFalse(tools._sound("open_app", "draft.docx", "track down draft.docx"))
        self.assertFalse(tools._sound("open_app", "urgent", "what's urgent right now when you get a sec"))
        self.assertTrue(tools._sound("open_app", "finder", "launch finder"))
        self.assertFalse(tools._sound("list_dir", "~/Documents/Code/airbnb.json", "what's in that config file"))
        self.assertTrue(tools._sound("list_dir", "~/Downloads", "what's in ~/Downloads"))
        self.assertTrue(tools._sound("timer", "45 seconds", "give me a 45 second timer"))
        self.assertFalse(tools._sound("open_url", "report.pdf", "track down report.pdf"))
        self.assertFalse(tools._sound("say", "michael", "let me hear the michael voice"))
        self.assertTrue(tools._sound("say", "ship it", "use your voice to say ship it"))
        self.assertTrue(tools._sound("new_reminder", "call mom at 10am", "remind me to call mom tomorrow at 10am"))
        # Round twenty: a vague ask with no file named asks which; cp/mv; "on for two hours" is on; a document pair
        # with no tab; translate takes its language from the sentence when the copy left it out.
        self.assertIn("Which file", tools.needs_target("move_file", "~/Documents", "move my project folder to a different location"))
        self.assertIn("Which app", tools.needs_target("quit_app", "the app", "close that app"))
        self.assertIsNone(tools.needs_target("move_file", "x", "move ~/a.txt somewhere"))  # a named file is not vague
        self.assertTrue(tools._sound("copy_file", "~/dl/invoice\t~/finances", "cp ~/dl/invoice to ~/finances"))
        self.assertTrue(tools._sound("do_not_disturb", "on for two hours", "turn on do not disturb for two hours"))
        self.assertEqual(tools.doc_pair("xyz in ~/report.pdf"), ("xyz", "~/report.pdf"))
        self.assertEqual(tools.repair("translate", "buenos dias", "translate 'buenos dias' to english"), "buenos dias\tenglish")
        # Round twenty-one: a newline where the tab belongs; chit-chat about taste and weather stays chat.
        self.assertEqual(tools.repair("append_note", "ideas\nproject ideas", "append ideas to the project ideas note"), "ideas\tproject ideas")
        self.assertFalse(tools._sound("music", "playing", "what kind of music do you like"))
        self.assertFalse(tools._sound("weather", "", "can you believe the weather today"))
        # 2026-12-23: words she is asked to keep are not a sign of another tool; the command around them still is.
        self.assertTrue(tools._sound("new_reminder", "call Mark", "remind me to call Mark"))
        self.assertTrue(tools._sound("new_note", "research heat pumps", "make a note: research heat pumps"))
        for q in ("remind me tomorrow to call Mark", "remind me at 5 to call Mark", "set a reminder to call Mark", "don't let me forget to call Mark"):
            self.assertTrue(tools._sound("new_reminder", "call Mark", q), q)
        for q in ("set a reminder for 5pm to call Mark", "add a reminder tomorrow morning to call Mark", "i need a reminder to call Mark",
                  "make a reminder: call Mark", "new reminder call Mark"):
            self.assertTrue(tools._sound("new_reminder", "call Mark", q), q)
        self.assertTrue(tools._sound("new_reminder", "Mark lands at 6", "remind me that Mark lands at 6"))
        self.assertFalse(tools._sound("new_reminder", "call mom", "mark the reminder for 5pm to call mom as done"))
        self.assertTrue(tools._sound("new_note", "the draft is due friday", "make a note that the draft is due friday"))
        self.assertTrue(tools._sound("new_note", "the draft is due friday", "jot down that the draft is due friday"))
        self.assertFalse(tools._sound("new_note", "eggs", "jot down eggs in my groceries note"))
        self.assertTrue(tools._sound("new_reminder", "bring my notes", "don't let me forget to bring my notes"))
        self.assertFalse(tools._sound("new_reminder", "the lease", "my notes say don't let me forget to sign the lease"))
        for q in ("nudge me to call Mark", "ping me at 5 to call Mark"):
            self.assertTrue(tools._sound("new_reminder", "call Mark", q), q)
        self.assertTrue(tools._sound("new_note", "the draft is due friday", "write down that the draft is due friday"))
        for q in ("search the web for bluetooth headphones", "google bluetooth headphones", "can you google bluetooth headphones"):
            self.assertTrue(tools._sound("web_search", "bluetooth headphones", q), q)
        for q in ("turn on bluetooth headphones", "google maps bluetooth headphones", "search my notes for bluetooth headphones"):
            self.assertFalse(tools._sound("web_search", "bluetooth headphones", q), q)
        for q in ("mark the call mom reminder as done", "mark my reminder to call mom complete", "what reminders about call mom did i set"):
            self.assertFalse(tools._sound("new_reminder", "call mom", q), q)
        self.assertFalse(tools._sound("new_note", "eggs to my groceries note", "add a note saying eggs to my groceries note"))
        # 2026-12-27: "tell me to" and "look online for" lead into her words the same way.
        self.assertTrue(tools._sound("new_reminder", "call Mark", "tell me to call Mark"))
        for q in ("look online for bluetooth headphones", "look on the web for bluetooth headphones"):
            self.assertTrue(tools._sound("web_search", "bluetooth headphones", q), q)
        self.assertFalse(tools._sound("web_search", "bluetooth headphones", "look for bluetooth headphones"))
        for q in ("put in a reminder to call Mark", "schedule a reminder to call Mark"):
            self.assertTrue(tools._sound("new_reminder", "call Mark", q), q)
        self.assertTrue(tools._sound("new_reminder", "Mark lands at 6", "don't let me forget that Mark lands at 6"))
        self.assertIn("Which project", tools.needs_target("open_in_editor", "this code project", "open this code project in my IDE"))
        with mock.patch.object(tools, "pick", return_value=("ask", "Which file? Name it.")):
            self.assertEqual(tools.do("trash this file"), "Which file? Name it.")


class GuardTables(unittest.TestCase):
    """The guard's rule tables, as written."""

    def test_no_rule_key_written_twice(self):
        """A dict literal keeps only the last of two equal keys, silently: web_search lost a rule that way for six
        rounds, and calculate nearly did in round twenty-one."""
        import ast
        import collections
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "app", "tools_registry.py")).read()
        for node in ast.walk(ast.parse(src)):
            if isinstance(node, ast.Dict):
                keys = collections.Counter(k.value for k in node.keys if isinstance(k, ast.Constant))
                self.assertEqual([k for k, n in keys.items() if n > 1], [], f"line {node.lineno}")


class SpawnTests(unittest.TestCase):
    """Subagents: every task gets its own, the answers come back in order, and the turn is recorded."""

    def test_spawn_splits_and_keeps_order(self):
        """Each task runs once, the reply lists them in the order asked."""
        shown = []
        s = harness.Session(log=shown.append)
        real = harness.spawn
        with mock.patch.object(harness, "spawn", lambda tasks, log: real(tasks, log, run=str.upper)):
            reply = s.ask("spawn agents: check the weather; what's on my calendar")
        self.assertEqual(reply, "check the weather:\nCHECK THE WEATHER\n\nwhat's on my calendar:\nWHAT'S ON MY CALENDAR")
        self.assertEqual(sorted(shown), ["  [subagent(check the weather)]", "  [subagent(what's on my calendar)]"])
        self.assertEqual(s.recall(), "spawn agents: check the weather; what's on my calendar: [subagent(check the weather)], [subagent(what's on my calendar)]")

    def test_other_phrasings(self):
        """ "in parallel:" and "fan out subagents to" both spawn; a plain command does not."""
        for q in ("in parallel: a; b", "fan out subagents to a; b", "send out two agents: a; b"):
            self.assertEqual(harness._SPAWN.match(q).group(1), "a; b")
        self.assertIsNone(harness._SPAWN.match("open safari"))


if __name__ == "__main__":
    unittest.main()
