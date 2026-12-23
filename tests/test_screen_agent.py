"""tools_screen_agent.py: multi-step screen jobs. A fake urlopen and fake screen tools stand in, so no test clicks
anything or reaches Ollama.

Run: python3 tests/test_screen_agent.py
"""
import io
import json
import os
import sys
import unittest
from unittest import mock

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import tools
import tools_screen_agent


class FakeOllama:
    """Stands in for urlopen: hands back one scripted assistant message per call, in order."""

    def __init__(self, *messages):
        """Queue up the assistant messages to hand back, in order."""
        self.queue = list(messages)
        self.calls = []

    def __call__(self, req, timeout=None):
        """One request: record its body, then hand back the next queued message."""
        body = json.loads(req.data)
        self.calls.append(body)
        return io.BytesIO(json.dumps({"message": self.queue.pop(0)}).encode())


def call(name, **args):
    """One tool_calls entry, shaped like Ollama's function-calling reply."""
    return {"role": "assistant", "content": "", "tool_calls": [{"function": {"name": name, "arguments": args}}]}


def say(text):
    """A plain closing answer, no tool call."""
    return {"role": "assistant", "content": text}


class ScreenTask(unittest.TestCase):
    """The plan-act loop: every step confirmed, a no stops the whole job, and the tools it may ever touch are fixed."""

    def run_task(self, messages, confirm=lambda n, a: True, max_steps=tools_screen_agent.MAX_STEPS, **fakes):
        """Run screen_task through a fake Ollama and fake screen tools; returns (result, ollama, log lines)."""
        fake_llm = FakeOllama(*messages)
        log = []
        with mock.patch("urllib.request.urlopen", fake_llm), \
                mock.patch.object(tools_screen_agent, "_tools", return_value={
                    "click_text": fakes.get("click_text", lambda target: f"Clicked {target}."),
                    "type_text": fakes.get("type_text", lambda text: f"Typed {text}."),
                    "press_key": fakes.get("press_key", lambda key: f"Pressed {key}."),
                    "see_screen": fakes.get("see_screen", lambda question="": "A login form."),
                }):
            result = tools_screen_agent.screen_task("log me into gmail", max_steps=max_steps, log=log.append, confirm=confirm)
            return result, fake_llm, log

    def test_a_multi_step_plan_runs_click_by_click(self):
        """Click, type, click again, then a plain closing answer: every real step logged, none skipped."""
        result, fake_llm, log = self.run_task([call("click_text", target="Sign in"), call("type_text", text="me@x.com"),
                                               call("click_text", target="Next"), say("Signed in.")])
        self.assertEqual(result, "Signed in.")
        self.assertEqual(log, ["  [click_text(Sign in)]", "  [type_text(me@x.com)]", "  [click_text(Next)]"])
        self.assertEqual(len(fake_llm.calls), 4)

    def test_a_no_stops_the_whole_job_not_just_that_step(self):
        """Refusing one step ends the job outright, and no later step is even attempted."""
        asked = []
        result, fake_llm, log = self.run_task(
            [call("click_text", target="Sign in"), call("type_text", text="me@x.com"), say("never reached")],
            confirm=lambda n, a: (asked.append((n, a)) or n != "type_text"))
        self.assertEqual(result, "Okay, I stopped there.")
        self.assertEqual(asked, [("click_text", ("Sign in",)), ("type_text", ("me@x.com",))])
        self.assertEqual(len(fake_llm.calls), 2)  # the model was never asked for a third step

    def test_she_can_look_before_acting(self):
        """see_screen is a real step too, confirmed like any other, used to find what to click."""
        result, _, log = self.run_task([call("see_screen"), call("click_text", target="Sign in"), say("Done.")],
                                       see_screen=lambda question="": "A page with a Sign in button.")
        self.assertEqual(result, "Done.")
        self.assertIn("  [see_screen()]", log)

    def test_an_unknown_tool_is_an_honest_result_not_a_crash(self):
        """A tool name the model invents is reported back to it, not run."""
        result, _, _ = self.run_task([call("delete_everything"), say("Could not do that.")])
        self.assertEqual(result, "Could not do that.")

    def test_a_broken_tool_is_reported_not_raised(self):
        """A tool that raises comes back as text, so one bad step does not kill the job."""
        result, _, _ = self.run_task([call("click_text", target="Sign in"), say("It failed, trying something else.")],
                                     click_text=lambda target: (_ for _ in ()).throw(RuntimeError("no such window")))
        self.assertEqual(result, "It failed, trying something else.")

    def test_ollama_down_is_a_sentence(self):
        """No Ollama running: an honest reply, never a crash."""
        import urllib.error
        with mock.patch("urllib.request.urlopen", side_effect=urllib.error.URLError("refused")):
            result = tools_screen_agent.screen_task("log me into gmail", confirm=lambda n, a: True)
        self.assertIn("need Ollama running", result)

    def test_runs_out_of_steps(self):
        """A job that never stops itself ends honestly at the step cap, not forever."""
        result, fake_llm, _ = self.run_task([call("click_text", target="Next")] * 3, max_steps=3)
        self.assertIn("ran out of steps", result)
        self.assertEqual(len(fake_llm.calls), 3)  # never a fourth request past the cap


class OnlyByName(unittest.TestCase):
    """Screen jobs route only when named as one, never confused with a single click or research."""

    def test_routes(self):
        """Explicit multi-step phrasing goes to no exact tool: it is left for the screen agent."""
        self.assertEqual(tools.act("log me into gmail"), None)
        self.assertEqual(tools.act("log into gmail and check my email"), None)
        self.assertEqual(tools.act("walk me through checkout"), None)
        self.assertEqual(tools.act("step me through the signup form"), None)

    def test_a_single_click_still_goes_through_the_exact_route(self):
        """"click Sign in" alone is not a job: the instant router still fires, no model involved."""
        self.assertEqual(tools.plan("click Sign in"), [("click_text", ("Sign in",))])

    def test_the_screen_agent_never_reaches_the_general_model_menu(self):
        """click_text, type_text, press_key and see_screen stay off model_tools(): only screen_task's own fixed
        dict ever hands them to a model, and that dict is exactly these four, nothing more."""
        self.assertTrue({"click_text", "type_text", "press_key", "see_screen"} & tools.NOT_FOR_MODELS)
        self.assertFalse({"click_text", "type_text", "press_key", "see_screen"} & set(tools.model_tools()))
        names = set(tools_screen_agent._tools())
        self.assertEqual(names, {"click_text", "type_text", "press_key", "see_screen"})


class LooksAfterActing(unittest.TestCase):
    """After every click, keystroke or key she reads the screen again; the same action changing nothing twice ends the job."""

    def test_reports_change_and_stops_when_stuck(self):
        """A Next that changes nothing, clicked twice, stops the job; the look comes back fenced."""
        fake_llm = FakeOllama(call("click_text", target="Next"), call("click_text", target="Next"), say("never reached"))
        same = [("Page one", 0, 0)]
        with mock.patch("urllib.request.urlopen", fake_llm), \
                mock.patch.object(tools_screen_agent, "_look", return_value=same), \
                mock.patch.object(tools_screen_agent.time, "sleep"), \
                mock.patch.object(tools_screen_agent, "_tools", return_value={"click_text": lambda target: f"Clicked {target}."}):
            result = tools_screen_agent.screen_task("click next")
        self.assertIn("stuck", result)
        self.assertIn("Nothing on the screen changed.", fake_llm.calls[1]["messages"][-1]["content"])
        self.assertIn("BEGIN DATA SHE READ", fake_llm.calls[1]["messages"][-1]["content"])

    def test_quitting_early_gets_one_check_against_the_screen(self):
        """"Done" one click into a sign in: she is shown the screen and the job once, goes on, and is then believed."""
        fake_llm = FakeOllama(call("click_text", target="Sign in"), say("Done."), call("click_text", target="Next"),
                              say("Signed in."))
        screen = [("Sign in", 0, 0)]

        def click(target):
            """Sign in leads to Next, Next to the welcome page."""
            screen[:] = [("Next" if target == "Sign in" else "Welcome", 0, 0)]
            return f"Clicked {target}."
        with mock.patch("urllib.request.urlopen", fake_llm), \
                mock.patch.object(tools_screen_agent, "_look", side_effect=lambda: list(screen)), \
                mock.patch.object(tools_screen_agent.time, "sleep"), \
                mock.patch.object(tools_screen_agent, "_tools", return_value={"click_text": click}):
            result = tools_screen_agent.screen_task("sign me in")
        self.assertEqual(result, "Signed in.")
        self.assertEqual(len(fake_llm.calls), 4)
        asked = fake_llm.calls[2]["messages"][-1]["content"]
        self.assertIn("The job was: sign me in", asked)
        self.assertIn("BEGIN DATA SHE READ", asked)

    def test_quitting_before_any_step_is_reminded_without_a_look(self):
        """"Done" before any step: she is reminded of the job once, and the screen is not read without a yes."""
        fake_llm = FakeOllama(say("Done."), say("I can't do that."))
        with mock.patch("urllib.request.urlopen", fake_llm), \
                mock.patch.object(tools_screen_agent, "_look") as look, \
                mock.patch.object(tools_screen_agent, "_tools", return_value={"click_text": lambda target: "Clicked."}):
            result = tools_screen_agent.screen_task("accept the cookie banner")
        self.assertEqual(result, "I can't do that.")
        look.assert_not_called()
        self.assertIn("The job was: accept the cookie banner", fake_llm.calls[1]["messages"][-1]["content"])

    def test_narrated_step_gets_nudged_into_a_call(self):
        """"Let me click Sign in" with no tool call is a plan, not an answer: she is told to act, then acts."""
        fake_llm = FakeOllama(say("Let me click Sign in first."), call("click_text", target="Sign in"), say("Signed in."))
        with mock.patch("urllib.request.urlopen", fake_llm), \
                mock.patch.object(tools_screen_agent, "_tools", return_value={"click_text": lambda target: f"Clicked {target}."}):
            result = tools_screen_agent.screen_task("sign me in")
        self.assertEqual(result, "Signed in.")
        self.assertIn("make that tool call now", fake_llm.calls[1]["messages"][-1]["content"])

    def test_written_call_and_misnamed_argument_still_run(self):
        """A call written as JSON text runs like a real one, and a misnamed single argument reaches the tool."""
        written = say('{"name": "click_text", "arguments": {"text": "Downloads"}}')
        fake_llm = FakeOllama(written, say("Opened Downloads."))
        clicked = []
        with mock.patch("urllib.request.urlopen", fake_llm), \
                mock.patch.object(tools_screen_agent, "_tools", return_value={"click_text": lambda target: clicked.append(target) or "Clicked."}):
            self.assertEqual(tools_screen_agent.screen_task("open downloads"), "Opened Downloads.")
        self.assertEqual(clicked, ["Downloads"])


class KillSwitch(unittest.TestCase):
    """Escape ends a screen job before her next step, whatever the confirm said; her own Escape key never does."""

    run_task = ScreenTask.run_task

    def test_escape_before_a_step_stops_the_job_and_nothing_runs(self):
        """Escape down before the first model turn: the job ends with STOPPED, the model is never asked, nothing clicks."""
        with mock.patch.object(tools_screen_agent, "_escape_down", return_value=True):
            result, fake_llm, log = self.run_task([call("click_text", target="Sign in"), say("Done.")])
        self.assertEqual(result, tools_screen_agent.STOPPED)
        self.assertEqual((fake_llm.calls, log), ([], []))

    def test_escape_during_the_confirm_beats_a_yes(self):
        """The user says yes, then presses Escape before the step runs: Escape wins, the click never happens."""
        pressed = []
        clicked = []

        def confirm(name, args):
            """Say yes, but hold Escape down from this moment on."""
            pressed.append(name)
            return True
        with mock.patch.object(tools_screen_agent, "_escape_down", side_effect=lambda: bool(pressed)):
            result, _, log = self.run_task([call("click_text", target="Sign in"), say("Done.")], confirm=confirm,
                                           click_text=lambda target: clicked.append(target) or "Clicked.")
        self.assertEqual(result, tools_screen_agent.STOPPED)
        self.assertEqual((clicked, log), ([], []))

    def test_her_own_escape_key_never_trips_the_kill_switch(self):
        """press_key("escape") from her plan holds own while it runs, so the Escape it makes cannot stop the job."""
        state = {"down": False}

        def press(key):
            """Her own key press: Escape reads as down only while it runs."""
            state["down"] = True
            self.assertTrue(tools_screen_agent._escape_down())
            state["down"] = False
            return f"Pressed {key}."
        with mock.patch.object(tools_screen_agent, "_escape_down", side_effect=lambda: state["down"]):
            result, _, log = self.run_task([call("press_key", key="escape"), say("Closed the dialog.")], press_key=press)
        self.assertEqual(result, "Closed the dialog.")
        self.assertEqual(log, ["  [press_key(escape)]"])

    def test_escape_reads_false_off_a_mac(self):
        """Headless (tests, evals, Linux CI) never reads the keyboard at all."""
        self.assertFalse(tools_screen_agent._escape_down())


if __name__ == "__main__":
    unittest.main()
