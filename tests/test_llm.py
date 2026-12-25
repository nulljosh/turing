"""ask_llm: hands a hard question to another LLM on this Mac. A fake urlopen stands in, so no test needs oMLX or Ollama.

Run: python3 tests/test_llm.py
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import unittest
from unittest import mock

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import harness
import tools
import tools_learn
import tools_llm

tools_llm._own_ready = lambda: False  # these tests drive the local servers; her own coder has its own test below

OMLX_MODELS = {"data": [{"id": "Qwen3.5-9B-OptiQ-4bit"}, {"id": "mlx-community--Llama-3.2-1B-Instruct-4bit"}]}
OLLAMA_MODELS = {"models": [{"name": "qwen3:8b"}, {"name": "llama3.1:8b"}, {"name": "nomic-embed-text:latest"}]}


class FakeServers:
    """Stands in for urlopen: each local server answers or fails as told, and every request is recorded."""

    def __init__(self, omlx=None, ollama=None, omlx_models=OMLX_MODELS, ollama_models=OLLAMA_MODELS):
        """What each chat answers with (a dict) or raises (an exception), and what each server lists. None means not running."""
        self.by_url = {tools_llm.OMLX_CHAT: omlx, tools_llm.OLLAMA_CHAT: ollama,
                       tools_llm.OMLX + "/v1/models": omlx_models, tools_llm.OLLAMA + "/api/tags": ollama_models}
        self.calls = []

    def __call__(self, req, timeout=None):
        """One request: record the address and body, then fail or answer."""
        url = req if isinstance(req, str) else req.full_url
        self.calls.append((url, None if isinstance(req, str) else json.loads(req.data)))
        got = self.by_url[url]
        if got is None:
            raise urllib.error.URLError("refused")
        if isinstance(got, Exception):
            raise got
        return io.BytesIO(json.dumps(got).encode())

    def chats(self):
        """The chat requests only, as (address, model)."""
        return [(u, b["model"]) for u, b in self.calls if b]


def omlx(text, finish="stop"):
    """A reply shaped like oMLX's OpenAI-style chat."""
    return {"choices": [{"message": {"role": "assistant", "content": text}, "finish_reason": finish}]}


def ollama(text, done="stop"):
    """A reply shaped like Ollama's /api/chat."""
    return {"message": {"role": "assistant", "content": text}, "done_reason": done}


def http(code):
    """An HTTP error from a local server."""
    return urllib.error.HTTPError("http://localhost", code, "", {}, None)


class AskLLM(unittest.TestCase):
    """What she says back, for every model named and every way the call can go."""

    def ask(self, request, **servers):
        """Ask through fake local servers; returns the reply and the fake, to read what was sent."""
        f = FakeServers(**servers)
        with mock.patch("urllib.request.urlopen", f):
            return tools_llm.ask_llm(request), f

    def test_any_big_model_goes_to_the_biggest(self):
        """claude, gpt, an llm or no name: oMLX's default first, named in the answer, and the request stays on this Mac."""
        for name in ("claude\t", "gpt-4o\t", "an llm\t", ""):
            reply, f = self.ask(name + "why is the sky blue", omlx=omlx("<think>hmm</think>Rayleigh scattering."), ollama=ollama("never"))
            self.assertEqual(reply, f"Rayleigh scattering.\n(Answered by {tools_llm.MODEL} on this Mac, not by me.)")
            self.assertEqual(f.chats(), [(tools_llm.OMLX_CHAT, tools_llm.MODEL)])
        self.assertTrue(all(u.startswith("http://localhost:") for u in (tools_llm.OMLX, tools_llm.OLLAMA)))

    def test_a_named_model_is_found_on_either_server(self):
        """qwen finds oMLX's Qwen first, llama3.1 finds Ollama's, a full id finds exactly that one."""
        reply, f = self.ask("qwen\tq", omlx=omlx("A."), ollama=ollama("B."))
        self.assertEqual(f.chats(), [(tools_llm.OMLX_CHAT, "Qwen3.5-9B-OptiQ-4bit")])
        reply, f = self.ask("llama3.1\tq", omlx=omlx("A."), ollama=ollama("B."))
        self.assertEqual((reply, f.chats()), ("B.\n(Answered by llama3.1:8b on this Mac, not by me.)", [(tools_llm.OLLAMA_CHAT, "llama3.1:8b")]))
        _, f = self.ask("qwen3:8b\tq", omlx=omlx("A."), ollama=ollama("B."))
        self.assertEqual(f.chats(), [(tools_llm.OLLAMA_CHAT, "qwen3:8b")])

    def test_a_named_model_falls_through_to_its_next_copy(self):
        """oMLX's llama erroring: Ollama's llama answers."""
        reply, _ = self.ask("llama\tq", omlx=http(500), ollama=ollama("B."))
        self.assertEqual(reply, "B.\n(Answered by llama3.1:8b on this Mac, not by me.)")

    def test_a_model_that_is_not_here_lists_what_is(self):
        """No gemma: she says so and names what is running, never the embedding model, and asks nothing."""
        reply, f = self.ask("gemma\tq", omlx=omlx("A."), ollama=ollama("B."))
        self.assertIn("I do not have a gemma model on this Mac.", reply)
        self.assertIn("qwen3:8b", reply)
        self.assertNotIn("embed", reply)
        self.assertEqual(f.chats(), [])
        reply, _ = self.ask("gemma\tq", omlx_models=None, ollama_models=None)
        self.assertIn("Start oMLX or Ollama first", reply)

    def test_apples_model_is_last_and_can_be_switched_off(self):
        """No server up: the one macOS brings answers and is named. Never in a test, a headless run or where models are off."""
        done = subprocess.CompletedProcess([], 0, stdout="Rayleigh scattering.\n", stderr="")
        with mock.patch.object(tools_llm, "apple_ready", return_value=True), mock.patch("subprocess.run", return_value=done) as run:
            reply, _ = self.ask("an llm\twhy is the sky blue", omlx_models=None, ollama_models=None)
            self.assertEqual(reply, "Rayleigh scattering.\n(Answered by Apple's model on this Mac, not by me.)")
            self.assertEqual(json.loads(run.call_args.kwargs["input"])["prompt"], "why is the sky blue")
            run.return_value = subprocess.CompletedProcess([], 3, stdout="", stderr="guardrail")
            self.assertRaises(OSError, tools_llm.ask_apple, [{"role": "user", "content": "q"}])
        with mock.patch.dict(os.environ, {"SAMANTHA_NO_LLM": "1"}), mock.patch("subprocess.run", side_effect=AssertionError("asked")):
            self.assertFalse(tools_llm.apple_ready())
        with mock.patch.object(tools_llm.ram_guard, "switched_off", return_value=True), mock.patch("subprocess.run", side_effect=AssertionError("asked")):
            self.assertFalse(tools_llm.apple_ready())

    def test_ollama_when_omlx_is_down(self):
        """No oMLX, or oMLX erroring: Ollama's default answers and is named."""
        for down in (None, http(500)):
            reply, f = self.ask("claude\tq", omlx=down, ollama=ollama("Because."))
            self.assertEqual(reply, f"Because.\n(Answered by {tools_llm.OLLAMA_MODEL} on this Mac, not by me.)")

    def test_the_default_that_is_not_pulled_falls_to_the_biggest_that_is(self):
        """No qwen3:8b pulled: the biggest model Ollama has answers (never the embedder), not a 404."""
        pulled = {"models": [{"name": "qwen3:1.7b", "size": 1}, {"name": "qwen3.5:4b", "size": 3}, {"name": "nomic-embed-text:latest", "size": 9}]}
        reply, f = self.ask("claude\tq", omlx=None, ollama=ollama("Because."), ollama_models=pulled)
        self.assertEqual((reply, f.chats()[-1]), ("Because.\n(Answered by qwen3.5:4b on this Mac, not by me.)", (tools_llm.OLLAMA_CHAT, "qwen3.5:4b")))

    def test_her_own_coder_answers_first(self):
        """With her coder trained here, she answers herself, in process, and no local server is called."""
        with mock.patch("tools_llm._own_ready", return_value=True), mock.patch("tools_llm._ask_own", return_value=("fn main() {}", False)):
            reply, f = self.ask("claude\tq", omlx=omlx("never"), ollama=ollama("never"))
            self.assertEqual((reply, f.chats()), ("fn main() {}\n(Answered by Samantha's coder on this Mac, not by me.)", []))
            self.assertEqual(tools_llm.fallback("write a function that adds"), ("fn main() {}", tools_llm.OWN))
            self.assertEqual(tools_llm.fallback("q"), ("fn main() {}", tools_llm.OWN))  # nothing else here to ask

    def test_code_goes_to_her_coder_and_the_rest_to_the_others_first(self):
        """Her coder thinks in code: a plain question gets the quicker model when there is one, and the first coding question starts the download."""
        import coder_fetch
        with mock.patch("tools_llm._own_ready", return_value=True), mock.patch("tools_llm._ask_own", return_value=("hers", False)), \
                mock.patch("tools_llm._get", return_value={}), mock.patch("tools_llm._ask_omlx", return_value=("theirs", False)):
            self.assertEqual([tools_llm.fallback(q)[0] for q in ("write a function that adds", "why is the sky blue?")], ["hers", "theirs"])
        with mock.patch("tools_llm._own_ready", return_value=False), mock.patch.object(coder_fetch, "start", return_value="Downloading.") as start, \
                mock.patch("tools_llm._get", return_value={}), mock.patch("tools_llm._ask_omlx", return_value=("theirs", False)):
            self.assertEqual(tools_llm.fallback("why is the sky blue?")[0], "theirs")
            start.assert_not_called()
            self.assertEqual(tools_llm.fallback("write a function that adds")[0], "theirs\n(Downloading.)")

    def test_cut_and_empty(self):
        """A cut answer says so, an empty one is not passed off as an answer."""
        self.assertIn("cut short", self.ask("q", omlx=omlx("partial", finish="length"))[0])
        self.assertIn("cut short", self.ask("q", ollama=ollama("partial", done="length"))[0])
        self.assertEqual(self.ask("q", omlx=omlx("   "))[0], f"{tools_llm.MODEL} sent back no answer.")

    def test_noise_is_a_decline_not_an_answer(self):
        """The big model calling a message noise (UNKNOWN) gives no fallback, so serve.py says UNKNOWN to Nimble."""
        f = FakeServers(omlx=omlx("UNKNOWN."))
        with mock.patch("urllib.request.urlopen", f), mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SAMANTHA_NO_LLM", None)
            self.assertIsNone(tools_llm.fallback("asdkjfhaskdjfh"))
            self.assertIn("reply exactly UNKNOWN", f.calls[-1][1]["messages"][0]["content"])
        f = FakeServers(omlx=omlx("Rayleigh scattering."))
        with mock.patch("urllib.request.urlopen", f), mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("SAMANTHA_NO_LLM", None)
            self.assertEqual(tools_llm.fallback("why is the sky blue"), ("Rayleigh scattering.", tools_llm.MODEL))

    def test_every_error_is_a_sentence(self):
        """Nothing running, model missing, server error, still loading, a garbled reply: each gets an honest reply."""
        self.assertIn("could not reach a local model", self.ask("q")[0])
        self.assertIn("ollama pull", self.ask("q", ollama=http(404))[0])
        self.assertIn("error 500", self.ask("q", omlx=http(500), ollama=http(500))[0])
        self.assertIn("still loading", self.ask("q", omlx=TimeoutError())[0])
        self.assertIn("could not reach a local model", self.ask("q", omlx={"weird": 1})[0])

    def test_empty_and_huge(self):
        """Nothing asked, and a question over the limit: neither reaches a model."""
        for empty in ("   ", "qwen\t  "):
            self.assertEqual(tools_llm.ask_llm(empty), 'Ask what? Say it like "ask qwen why the sky is blue".')
        reply, f = self.ask("qwen\t" + "x" * (tools_llm.LIMIT + 1), omlx=omlx("never"))
        self.assertIn("too long", reply)
        self.assertEqual(f.calls, [])


class SkillHeads(unittest.TestCase):
    """tools_learn's specialists: a topic reaches its own head only on its trigger words and only when the head is here."""

    def setUp(self):
        """An empty models folder, and MLX and the hub stood in, so nothing real loads."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(tools_learn._skill.clear)
        self.dir = tmp.name
        self.mlx = mock.Mock()
        self.mlx.load.return_value = (mock.Mock(), mock.Mock())
        self.mlx.generate.return_value = "Halves first."
        self.hub = mock.Mock()
        self.hub.snapshot_download.return_value = os.path.join(self.dir, "base")
        for p in (mock.patch.object(tools_learn, "SKILL_DIR", self.dir), mock.patch.dict(sys.modules, {"mlx_lm": self.mlx, "huggingface_hub": self.hub})):
            p.start()
            self.addCleanup(p.stop)

    def install(self, name="math"):
        """Put a skill's head in the models folder; returns its path."""
        head = os.path.join(self.dir, f"samantha-skill-{name}")
        os.makedirs(head)
        with open(os.path.join(head, "adapters.safetensors"), "w") as f:
            f.write("x")
        return head

    def test_only_its_own_topics_and_only_when_installed(self):
        """No head: nothing changes. With it, math topics go there and the rest do not."""
        self.assertIsNone(tools_learn.skill_for("fractions"))
        self.install()
        for topic in ("fractions", "about long division", "how to solve equations", "quadratic equations"):
            self.assertEqual(tools_learn.skill_for(topic), "math", topic)
        for topic in ("the history of algebra", "the history of printing", "quantum mechanics", "division of labour",
                      "chemical equations", "how to balance equations", "solving equations in chemistry", "molecular geometry"):
            self.assertIsNone(tools_learn.skill_for(topic), topic)

    def test_the_head_teaches_and_loads_once(self):
        """teach_me answers from the head with no web lookup, and the second lesson reuses the loaded one."""
        head = self.install()
        with mock.patch("ram_guard.require"), mock.patch("tools_research.sources", side_effect=AssertionError("looked it up")):
            self.assertEqual([tools_learn.teach_me("fractions"), tools_learn.teach_me("algebra")], ["Halves first."] * 2)
        self.hub.snapshot_download.assert_called_once_with(tools_learn.SKILL_BASE, local_files_only=True)
        self.mlx.load.assert_called_once_with(os.path.join(self.dir, "base"), adapter_path=head)  # never the repo name, which can download

    def test_a_new_specialist_is_one_row(self):
        """A second row in SKILL_HEADS gets its own topics, adapter and prompt, and takes the first head's place in memory."""
        math, chess = self.install(), self.install("chess")
        row = (re.compile(r"\bchess\b", re.I), "You are Samantha, tutoring chess.")
        with mock.patch.dict(tools_learn.SKILL_HEADS, {"chess": row}), mock.patch("ram_guard.require"):
            for topic, name in (("fractions", "math"), ("chess openings", "chess")):
                self.assertEqual(tools_learn.teach_me(topic), "Halves first.")
                self.assertEqual(tools_learn._skill["name"], name)
        self.assertEqual([c.kwargs["adapter_path"] for c in self.mlx.load.call_args_list], [math, chess])
        messages = self.mlx.load.return_value[1].apply_chat_template.call_args.args[0]
        self.assertEqual([m["content"] for m in messages], [row[1], "Teach me chess openings."])

    def test_a_half_cached_base_teaches_the_usual_way(self):
        """A base folder with files missing fails to load from disk, and the ordinary lesson path runs."""
        self.install()
        self.mlx.load.side_effect = FileNotFoundError("no safetensors")
        with mock.patch("ram_guard.require"), mock.patch("tools_research.sources", return_value=[]) as sources:
            self.assertIn("could not find sources", tools_learn.teach_me("fractions"))
        sources.assert_called_once()
        self.mlx.load.assert_called_once_with(os.path.join(self.dir, "base"), adapter_path=mock.ANY)

    def test_no_room_teaches_the_usual_way(self):
        """ram_guard refuses every headless run: the head is never loaded and the ordinary lesson path runs."""
        self.install()
        with mock.patch("tools_research.sources", return_value=[]) as sources:
            self.assertIn("could not find sources", tools_learn.teach_me("fractions"))
        sources.assert_called_once()
        self.mlx.load.assert_not_called()


class OnlyWithAYes(unittest.TestCase):
    """The harness asks before handing it over, and no model or MCP client can reach the tool."""

    def test_asks_first_and_a_no_sends_nothing(self):
        """A no sends nothing; a yes sends the question once."""
        m = FakeServers(omlx=omlx("Because."))
        asked = []
        with mock.patch("urllib.request.urlopen", m):
            no = harness.Session(confirm=lambda n, a: asked.append((n, a)) or False, log=lambda l: None).ask("ask claude why is the sky blue")
            self.assertEqual((no, m.calls), ("Okay, I will not.", []))
            yes = harness.Session(confirm=lambda n, a: True, log=lambda l: None).ask("claude, why is the sky blue")
        self.assertEqual(asked, [("ask_llm", ("claude\twhy is the sky blue",))])
        self.assertTrue(yes.startswith("Because.") and len(m.calls) == 1)

    def test_hidden_from_models_and_mcp(self):
        """Only by name: never on a model's menu, never served over MCP, always a write."""
        import mcp_server
        self.assertIn("ask_llm", tools.WRITES & tools.NOT_FOR_MODELS)
        self.assertNotIn("ask_llm", tools.model_tools())
        self.assertNotIn("ask_llm", {t["name"] for t in mcp_server._tools()})

    def test_routes(self):
        """The ways people name a model, and the sentences that only mention one."""
        self.assertEqual(tools.plan("ask claude why is the sky blue"), [("ask_llm", ("claude\twhy is the sky blue",))])
        self.assertEqual(tools.plan("have llama write a haiku"), [("ask_llm", ("llama\twrite a haiku",))])
        self.assertEqual(tools.plan("qwen: what is a monad"), [("ask_llm", ("qwen\twhat is a monad",))])
        self.assertEqual(tools.plan("ask the llm what is a monad"), [("ask_llm", ("the llm\twhat is a monad",))])
        for bare in ("ask claude", "ask qwen", "hey llama", "gemma,"):
            self.assertEqual(tools.plan(bare), [])  # nothing to ask, so nothing is sent
        self.assertEqual(tools.do("ask qwen"), 'Ask what? Say it like "ask qwen why the sky is blue".')
        for mention in ("claude shannon invented information theory", "llamas live in the andes", "ask me a question"):
            self.assertEqual(tools.plan(mention), [])


class OutOfDate(unittest.TestCase):
    """What changes is never answered from a model's memory."""

    def test_live_questions(self):
        """The last winner and a price are declined; history and how-to are not."""
        for q in ("who won the last world cup?", "who is winning the war in ukraine", "what's the price of bitcoin?", "how much is a bitcoin"):
            self.assertTrue(tools_llm.LIVE.match(q), q)
        for q in ("who won the 1966 world cup?", "what is a stock price index", "who won ww2", "how much is 5 plus 5", "what's the last letter of zebra"):
            self.assertFalse(tools_llm.LIVE.match(q), q)


if __name__ == "__main__":
    unittest.main()
