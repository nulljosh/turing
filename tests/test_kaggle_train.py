"""Test the pure helpers in training/kaggle_train.py (no torch needed): prompt masking, padding, and bad-row handling."""
import json
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "training"))
import kaggle_train as k

assert k.mask_prompt([1, 2], [1, 2, 3, 4]) == [-100, -100, 3, 4]
try:
    k.mask_prompt([1, 9], [1, 2, 3])
    raise SystemExit("mask_prompt accepted a prompt that is not a prefix")
except ValueError:
    pass
b = k.pad_batch([{"input_ids": [5, 6, 7], "labels": [-100, 6, 7]}, {"input_ids": [8], "labels": [8]}], 0)
assert b["input_ids"] == [[5, 6, 7], [8, 0, 0]] and b["labels"] == [[-100, 6, 7], [8, -100, -100]] and b["attention_mask"] == [[1, 1, 1], [1, 0, 0]]


class Tok:
    """A stand-in tokenizer: one token per character, chat template is 'user:...|assistant:'."""
    eos_token = "!"

    def apply_chat_template(self, messages, add_generation_prompt, tokenize, **template_args):
        """Join message contents and end with the assistant marker."""
        return "|".join(m["content"] for m in messages) + "|assistant:"

    def __call__(self, text, add_special_tokens):
        """One id per character."""
        return {"input_ids": [ord(c) for c in text]}


row = k.encode(Tok(), [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}, {"role": "assistant", "content": "{}"}])
assert row["labels"][-3:] == [ord("{"), ord("}"), ord("!")] and row["labels"][0] == -100
assert abs(k.dpo_logit(-1.0, -2.0, -3.0, -3.0, beta=0.1) - 0.1) < 1e-9  # chosen rose 1 nat over the reference, rejected held
assert k.dpo_logit(-2.0, -2.0, -1.0, -3.0, beta=0.5) < 0  # the policy moved toward the rejected call: negative margin

assert k.parse_tool('{"tool": "weather", "arg": "x"}') == "weather" and k.parse_tool("no pick") is None and k.parse_tool("{bad json}") is None
assert k.parse_tool('{"tool": null, "arg": ""}') is None

# two-step picking: the family is written before the tool, and the tool still reads back the same
call = k.family_first('{"tool": "battery", "arg": ""}', {"battery": "mac_status"})
assert call == '{"family": "mac_status", "tool": "battery", "arg": ""}' and k.parse_tool(call) == "battery", call
assert k.family_first('{"tool": "new_one", "arg": ""}', {"battery": "mac_status"}).startswith('{"family": "other", ')
assert k.family_first('{"tool": null, "arg": ""}', {"battery": "mac_status"}) == '{"family": null, "tool": null, "arg": ""}'
assert k.family_first('{"tool": "agent", "arg": ""}', {"battery": "mac_status"}).startswith('{"family": "agent", ')
assert k.family_first('{"tool": "battery", "arg": ""}', {}) == '{"tool": "battery", "arg": ""}' and k.family_first("not a call", {"a": "b"}) == "not a call"

# her ratings and misses keep their mark through encoding, a bad row is not counted, and the batch never sees the mark
with tempfile.TemporaryDirectory() as d:
    chat = [{"role": "user", "content": "u"}, {"role": "assistant", "content": "{}"}]
    with open(os.path.join(d, "train.jsonl"), "w") as f:
        f.writelines(json.dumps(r) + "\n" for r in ({"messages": chat, "from": "rating"}, {"messages": chat, "from": "miss"}, {"messages": chat}, {"from": "miss"}))
    marked = k.load_rows(os.path.join(d, "train.jsonl"), Tok())
assert len(marked) == 3 and k.learned_from(marked) == "learned from: 1 ratings, 1 misses", k.learned_from(marked)
assert set(k.pad_batch(marked, 0)) == {"input_ids", "labels", "attention_mask"}

# recorded behaviour: one row per step, each seeing only the steps before it; an empty demo gives none and the limit holds
demo = {"confirmed_task": "Book a table", "action_reprs": ["[button]  Reserve -> CLICK", "[textbox]  Name -> TYPE: Ada"]}
rows = [r["messages"] for r in k.behaviour_rows([{"confirmed_task": "", "action_reprs": ["x"]}, {"confirmed_task": "y", "action_reprs": None}, demo], 9)]
assert [m[-1]["content"] for m in rows] == ["[button] Reserve -> CLICK", "[textbox] Name -> TYPE: Ada"], rows
assert rows[0][1]["content"] == "Task: Book a table\nSteps so far:\nnone"
assert rows[1][1]["content"] == "Task: Book a table\nSteps so far:\n[button] Reserve -> CLICK"
assert len(k.behaviour_rows([demo, demo], 3)) == 3 and k.load_behaviour(Tok(), 0) == []
print("ok")
