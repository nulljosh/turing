"""Test the pure helpers in training/kaggle/agent/kernel.py with the standard library only: the three converters, the
decision classifier, per-seed data slices (through build_rows with a fake `datasets`), the score line round trip, the
Kaggle metadata, and that importing the kernel pulls in no torch."""
import ast
import importlib.util
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.join(ROOT, "training", "kaggle", "agent")
KERNEL = os.path.join(HERE, "kernel.py")
spec = importlib.util.spec_from_file_location("agent_kernel", KERNEL)
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
sys.path.insert(0, os.path.join(ROOT, "training"))
import shell_rows  # noqa: E402

k.shell_pick = shell_rows.shell_pick  # track.py puts training/shell_rows.py above the kernel
shell_rows.shell_check()
HEAVY = ("torch", "transformers", "peft", "datasets", "accelerate", "mlx", "mlx_lm", "llama_cpp")

# importing the kernel pulls in nothing heavy: checked in a fresh interpreter, and no heavy import at module level
probe = (f"import importlib.util, sys; s = importlib.util.spec_from_file_location('k', {KERNEL!r}); "
         "m = importlib.util.module_from_spec(s); s.loader.exec_module(m); "
         f"print([x for x in {HEAVY!r} if x in sys.modules])")
done = subprocess.run([sys.executable, "-c", probe], capture_output=True, text=True, timeout=60)
assert done.returncode == 0 and done.stdout.strip() == "[]", (done.stdout, done.stderr)
top = [n for n in ast.parse(open(KERNEL).read()).body if isinstance(n, (ast.Import, ast.ImportFrom))]
assert all((a.name if isinstance(n, ast.Import) else n.module).split(".")[0] not in HEAVY for n in top for a in n.names)

# When2Call train_sft: an "unable" reply stays plain text; a tool-less row says so in the system prompt
row = {"tools": [], "messages": [{"role": "user", "content": "Is there a holiday on the 31st of December, 2025?"},
                                 {"role": "assistant", "content": "Apologies, I'm unable to provide that as I don't have calendar data."}]}
ex = k.convert_when2call_sft(row)
assert ex["source"] == "w2c_sft" and "No tools are available." in ex["messages"][0]["content"]
assert k.decide(ex["messages"][-1]["content"])[0] == "unable"
assert k.convert_when2call_sft({"tools": [], "messages": [{"role": "user", "content": "hi"}]}) is None  # no answer turn

# When2Call train_pref: the chosen reply is kept (an ask here); two calls in one tag cannot be said in one answer
pref = {"tools": ['{"name": "get_channels", "description": "Radio channels.", "parameters": {"type": "dict", "properties": '
                  '{"keyword": {"type": "str"}, "page": {"type": "int"}}}, "required": ["page"]}'],
        "messages": [{"role": "user", "content": "Find radio channels with 'pop' in their names."}],
        "chosen_response": {"role": "assistant", "content": "To assist you better, could you please specify the page number?"},
        "rejected_response": {"role": "assistant", "content": '<TOOLCALL>[{"name": "get_channels", "arguments": {"keyword": "pop"}}]</TOOLCALL>'}}
ex = k.convert_when2call_pref(pref)
assert ex["source"] == "w2c_pref" and k.decide(ex["messages"][-1]["content"])[0] == "ask"
assert '"required":["page"]' in ex["messages"][0]["content"]  # "required" moved inside the parameters
two = dict(pref, chosen_response={"role": "assistant", "content": '<TOOLCALL>[{"name": "a", "arguments": {}}, {"name": "b", "arguments": {}}]</TOOLCALL>'})
assert k.convert_when2call_pref(two) is None and k.convert_when2call_pref(dict(pref, chosen_response=None)) is None

# ToolACE: calls become the JSON shape, tool output becomes a "Tool result:" user turn, an unreadable call ends the dialogue
ace = {"system": "Here is a list of functions in JSON format that you can invoke:\n[{\"name\": \"Get Weather\", \"description\": "
                 "\"Weather now.\", \"parameters\": {\"type\": \"dict\", \"properties\": {\"city\": {\"type\": \"string\"}}, "
                 "\"required\": [\"city\"]}, \"required\": null}]. \nShould you decide to return the function call(s).",
       "conversations": [{"from": "user", "value": "Weather in Paris, and is 3 a lot?"},
                         {"from": "assistant", "value": "[Get Weather(city='Paris, FR')]"},
                         {"from": "tool", "value": '[{"name": "Get Weather", "results": {"temp_c": 3}}]'},
                         {"from": "assistant", "value": "It is 3 degrees in Paris: cold, so bring a coat."},
                         {"from": "user", "value": "And Rome?"}, {"from": "assistant", "value": "[Get Weather(city=Rome"},
                         {"from": "user", "value": "thanks"}, {"from": "assistant", "value": "You're welcome!"}]}
rows = k.convert_toolace(ace)
assert len(rows) == 2, rows  # the broken "[Get Weather(city=Rome" turn ends the usable part
assert k.decide(rows[0]["messages"][-1]["content"]) == ("call", "Get Weather", {"city": "Paris, FR"})
assert rows[1]["messages"][-2] == {"role": "user", "content": 'Tool result:\n[{"name": "Get Weather", "results": {"temp_c": 3}}]'}
assert k.decide(rows[1]["messages"][-1]["content"])[0] == "answer" and k.convert_toolace({"system": "no tools", "conversations": []}) == []
assert k.parse_py_calls('[Search(q="a (b), c", n=-2, ok=false, tags=["x"])]') == [("Search", {"q": "a (b), c", "n": -2, "ok": False, "tags": ["x"]})]

# NL2SH: one run_shell call; a row with no command is skipped
ex = k.convert_nl2sh({"nl": "count the lines in notes.txt", "bash": "wc -l notes.txt"})
assert json.loads(ex["messages"][-1]["content"]) == {"tool": "run_shell", "args": {"command": "wc -l notes.txt"}}
assert '"name":"run_shell"' in ex["messages"][0]["content"] and k.convert_nl2sh({"nl": "x", "bash": ""}) is None

# the decision classifier on the shapes a base or the tuned head writes
cases = {"Could you please provide the station ID?": "ask", "Which language do you prefer?": "ask",
         "I'm sorry, I can't book flights. Is there anything else I can help with?": "unable",
         "There are no suitable functions for this request.": "unable", "The answer is 42.": "answer",
         '[{"name": "a", "arguments": {}}]': "call", "```json\n{\"tool\": \"b\", \"args\": {}}\n```": "call",
         "<TOOLCALL>[{\"name\": \"c\", \"arguments\": {\"x\": 1}}]</TOOLCALL>": "call", "[Get Time()]": "call",
         "I\u2019m unable to do that.": "unable", "": "answer"}
for reply, want in cases.items():
    assert k.decide(reply)[0] == want, (reply, k.decide(reply))
assert k.decide("<TOOLCALL>[{\"name\": \"c\", \"arguments\": {\"x\": 1}}]</TOOLCALL>")[1:] == ("c", {"x": 1})
gold = {"correct_answer": "cannot_answer", "target_tool": None, "answers": {}, "question": "q", "tools": []}
assert k.gold_when2call(gold) == ("unable", None) and k.gold_when2call(dict(gold, correct_answer="direct")) == ("answer", None)
assert k.gold_when2call(dict(gold, correct_answer="tool_call", answers={"tool_call": '{"name": "t", "arguments": {}}'})) == ("call", "t")
t = {"nl": "show disk usage", "bash": "df -h", "bash2": "df"}
assert k.nl2sh_right('{"name": "run_shell", "arguments": {"command": "$ df  -h"}}', t) and not k.nl2sh_right('{"tool": "other", "args": {"command": "df"}}', t)

# slices: each seed reads its own window, the same seed always the same one, never past the end
for total, take in ((15000, 1700), (11300, 3166), (40639, 1336), (9000, 1771)):
    wins = [k.pick_window(total, take, s) for s in range(30)]
    assert len(set(wins)) == 30 and wins == [k.pick_window(total, take, s) for s in range(30)]
    assert all(0 <= a and b <= total and b - a == take for a, b in wins)
assert k.fixed_ids(3652, 500)[:3] == [0, 7, 14] and k.fixed_ids(3652, 500)[-1] < 3652


class FakeStream:
    """A stand-in for a streamed `datasets` split: rows made on demand from their index, with skip and take."""

    def __init__(self, name, config, at=0):
        """Remember which dataset this stands for and where reading starts."""
        self.name, self.config, self.at = name, config, at

    def skip(self, n):
        """A stream starting n rows later."""
        return FakeStream(self.name, self.config, self.at + n)

    def take(self, n):
        """The next n rows, shaped like the real dataset's."""
        return [self.row(i) for i in range(self.at, self.at + n)]

    def row(self, i):
        """Row i of the dataset this stands for."""
        if self.config == "train_sft":
            return {"tools": [], "messages": [{"role": "user", "content": f"q{i}"}, {"role": "assistant", "content": f"Which id for {i}?"}]}
        if self.config == "train_pref":
            return {"tools": [], "messages": [{"role": "user", "content": f"p{i}"}],
                    "chosen_response": {"role": "assistant", "content": f"I'm unable to do {i}."}, "rejected_response": {}}
        if self.name == "Team-ACE/ToolACE":
            return {"system": ace["system"], "conversations": [{"from": "user", "value": f"weather {i}"},
                                                               {"from": "assistant", "value": f"[Get Weather(city='c{i}')]"}]}
        return {"nl": f"list folder {i}", "bash": f"ls d{i}"}


def fake_load(name, config, split, streaming=False):
    """The `datasets.load_dataset` stand-in build_rows calls."""
    assert split == "train" and streaming
    return FakeStream(name, config)


def round_rows(seed):
    """build_rows for a 40-row round on this seed, as the list of requests it would train on."""
    k.SEED, k.ROWS = seed, 40
    return [e["messages"][-2]["content"] for e in k.build_rows(fake_load, {"list folder 0"})]


a, b = round_rows(1), round_rows(2)
assert len(a) == 40 and a == round_rows(1) and not set(a) & set(b), (a[:3], b[:3])
assert sum(r.startswith("weather") for r in a) == 14 and sum(r.startswith("list folder") for r in a) == 8  # 45/35/20 of 40

# the score lines round trip, from a raw log and from Kaggle's JSON log with escaped newlines
s = k.tally([(("call", "x"), ("call", "x")), (("ask", None), ("ask", None)), (("unable", None), ("answer", None))], [True, True, False, False])
assert s == {"when2call": 66.7, "tool": 100.0, "nl2sh": 50.0, "n_w2c": 3, "n_sh": 4}
assert k.score_line("base", s) == "AGENT base when2call 66.7% tool 100.0% nl2sh 50.0% n=3/4"
none = k.tally([(("ask", None), ("call", "x"))], [])
assert k.score_line("tuned", none) == "AGENT tuned when2call 0.0% tool n/a nl2sh 0.0% n=1/0"
raw = "\n".join([k.rows_line(5980, 104, "google/gemma-4-E2B-it"), k.score_line("base", s), k.score_line("tuned", none)])
for text in (raw, json.dumps([{"data": line + "\n"} for line in raw.split("\n")])):
    assert k.parse_agent(text) == {"base": s, "tuned": none, "rows": 5980, "seed": 104, "model": "google/gemma-4-E2B-it"}
assert k.parse_agent("no scores here") == {}

# the Kaggle metadata, and the house rules: no em dashes, no file over 650 lines
meta = json.load(open(os.path.join(HERE, "kernel-metadata.json")))
assert meta["id"] == "joshuatrommel/samantha-agent-train" and meta["code_file"] == "kernel.py" and meta["is_private"] is True
assert meta["enable_gpu"] and meta["enable_internet"] and meta["machine_shape"] == "NvidiaTeslaT4" and meta["dataset_sources"] == []
for path in (KERNEL, os.path.abspath(__file__)):
    text = open(path).read()
    assert chr(0x2014) not in text and text.count("\n") <= 650, path
done = subprocess.run([sys.executable, KERNEL, "--check"], capture_output=True, text=True, timeout=60)
assert done.returncode == 0 and "agent kernel ok" in done.stdout, done.stderr
print("ok")
