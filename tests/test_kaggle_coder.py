"""Test the pure helpers in training/kaggle/coder/kernel.py with the standard library alone: prompt masking, the slice each
seed reads, the score-line format and its parser, and that the kernel imports with torch and friends unavailable."""
import importlib.util
import json
import os
import sys
import time

HEAVY = ("torch", "transformers", "peft", "datasets", "bitsandbytes", "evalplus", "accelerate", "mlx", "mlx_lm", "llama_cpp")
for name in HEAVY:  # None in sys.modules makes any import of these fail, so the kernel must not import them at load time
    sys.modules[name] = None

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("coder_kernel", os.path.join(ROOT, "training", "kaggle", "coder", "kernel.py"))
k = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k)
assert all(sys.modules[name] is None for name in HEAVY), "the kernel imported a heavy module at load time"


class Tok:
    """A stand-in tokenizer: one id per character; the chat template renders each turn as <|role|>text<|end|>."""
    eos_token = "#"

    def apply_chat_template(self, messages, add_generation_prompt=False, tokenize=False):
        """Render the turns, then open an assistant turn when a generation prompt is asked for."""
        text = "".join(f"<|{m['role']}|>{m['content']}<|end|>" for m in messages)
        return text + ("<|assistant|>" if add_generation_prompt else "")

    def __call__(self, text, add_special_tokens=False):
        """One id per character."""
        return {"input_ids": [ord(c) for c in text]}


class OddTok(Tok):
    """A tokenizer whose full render does not start with its prompt render (a preamble only on full chats)."""

    def apply_chat_template(self, messages, add_generation_prompt=False, tokenize=False):
        """Like Tok, with a preamble whenever no generation prompt is asked for."""
        return ("" if add_generation_prompt else "<|sys|>") + Tok.apply_chat_template(self, messages, add_generation_prompt)


def learned(example):
    """The text of the tokens the loss sees (labels that are not -100)."""
    return "".join(chr(t) for t in example["labels"] if t != -100)


# masking: the prompt is ignored, the answer (and its end-of-turn) is learned
assert k.mask_prompt([1, 2], [1, 2, 3, 4]) == [-100, -100, 3, 4]
try:
    k.mask_prompt([1, 9], [1, 2, 3])
    raise SystemExit("mask_prompt accepted a prompt that is not a prefix")
except ValueError:
    pass
chat = [{"role": "user", "content": "add two numbers"}, {"role": "assistant", "content": "def add(a, b):\n    return a + b"}]
ex = k.encode(Tok(), chat, 1000)
assert learned(ex) == "def add(a, b):\n    return a + b<|end|>", learned(ex)
assert ex["labels"][:len("<|user|>")] == [-100] * len("<|user|>") and len(ex["labels"]) == len(ex["input_ids"])
assert k.encode(Tok(), chat, 20) is None  # over MAXLEN: dropped whole, never cut
assert learned(k.encode(OddTok(), chat, 1000)) == "def add(a, b):\n    return a + b#"  # template fallback: answer + eos
assert k.build_example([1, 2], [1, 2], 10) is None  # no answer tokens
b = k.pad_batch([{"input_ids": [5, 6, 7], "labels": [-100, 6, 7]}, {"input_ids": [8], "labels": [8]}], 0)
assert b == {"input_ids": [[5, 6, 7], [8, 0, 0]], "labels": [[-100, 6, 7], [8, -100, -100]], "attention_mask": [[1, 1, 1], [1, 0, 0]]}

# rows: both dataset shapes, blanks dropped; shares add up to ROWS
assert k.to_messages({"instruction": " Write f ", "output": "def f(): pass"})[1] == {"role": "assistant", "content": "def f(): pass"}
oss = k.to_messages({"instruction": "Sum a list", "response": "sum(xs)", "prompt": "a long few-shot prompt"})
assert oss[0]["content"] == "Sum a list" and oss[1]["content"] == "sum(xs)"
assert k.to_messages({"instruction": "x", "output": "  "}) is None and k.to_messages({"output": "y"}) is None
assert k.split_rows(10, [1, 1, 1]) == [4, 3, 3] and k.split_rows(6000, [0.35, 0.30, 0.35]) == [2100, 1800, 2100]
counts = k.split_rows(k.ROWS, [s[3] for s in k.SOURCES])
assert sum(counts) == k.ROWS

# slices: the same seed reads the same rows, different seeds in a lap read different rows that never overlap
for (name, _, _, _, size), n in zip(k.SOURCES, counts):
    laps = size // n
    seen = [k.slice_for(s, n, size) for s in range(min(laps, 40))]
    assert seen == [k.slice_for(s, n, size) for s in range(min(laps, 40))], name
    assert len(set(seen)) == len(seen) and all(e - s == n and 0 <= s and e <= size for s, e in seen), name
    ordered = sorted(seen)
    assert all(a[1] <= b[0] for a, b in zip(ordered, ordered[1:])), f"{name}: slices overlap"
    assert k.slice_for(laps, n, size) == k.slice_for(0, n, size)  # wraps after the last whole slice
assert k.slice_for(3, 0, 100) == (0, 0) and k.slice_for(5, 40, 100) == (40, 80)

# training order: similar lengths batched, every row once, same seed same order
lengths = [i % 37 for i in range(500)]
batches = k.length_batches(lengths, 4, 7)
assert sorted(i for bt in batches for i in bt) == list(range(500)) and all(len(bt) <= 4 for bt in batches)
assert batches == k.length_batches(lengths, 4, 7) and batches != k.length_batches(lengths, 4, 8)

# decontamination: a 10-word run from a benchmark prompt drops a row
grams = k.ngrams('def has_close_elements(numbers, threshold):\n    """Check if in given list of numbers, are any two numbers closer"""')
assert k.overlaps("Q: check if in given list of numbers are any two numbers closer than t", grams)
assert not k.overlaps("Write a function that reverses a string in place without extra memory please", grams)

# scoring helpers
prompt = k.eval_prompt(Tok().apply_chat_template, 'def f(x):\n    """Double x."""\n')
assert prompt.startswith("<|user|>" + k.INSTRUCTION_PREFIX) and prompt.endswith(k.RESPONSE_PREFIX + "\n```python\n"), prompt
assert '"""Double x."""' in prompt and k.SPLITTER not in prompt
assert k.cut_code("def f():\n    return 1\n```\nThis works because") == "def f():\n    return 1"
assert k.cut_code("def f():\n    return 1\nprint(f())\nif __name__") == "def f():\n    return 1" and k.cut_code("x = 1") == "x = 1"
ids = [f"Mbpp/{i}" for i in (2, 3, 4, 6, 7, 8, 9, 11, 12, 14, 16, 17)]
assert k.pick_ids(list(reversed(ids)), 0) == ids and k.pick_ids(ids, 99) == ids
assert k.pick_ids(list(reversed(ids)), 4) == k.pick_ids(ids, 4) == ["Mbpp/2", "Mbpp/6", "Mbpp/9", "Mbpp/14"]
assert k.pick_ids(["HumanEval/10", "HumanEval/9", "HumanEval/100"], 0) == ["HumanEval/9", "HumanEval/10", "HumanEval/100"]
results = {"eval": {"Mbpp/2": [{"base_status": "pass", "plus_status": "pass"}],
                    "Mbpp/3": [{"base_status": "pass", "plus_status": "fail"}],
                    "Mbpp/4": [{"base_status": "fail", "plus_status": "fail"}], "Mbpp/6": []}}
assert k.passed_ids(results) == {"Mbpp/2"} and k.passed_ids(None) == set() and k.passed_ids({"eval": None}) == set()

# the score line and its parser round-trip, plain and inside a JSON-escaped Kaggle log
line = k.score_line("base", {"humaneval": (41.4634, 164), "mbpp": (52.0, 378)})
assert line == "CODER base humaneval+ 41.5% mbpp+ 52.0% n=164/378", line
assert k.parse_score_line(line) == {"stage": "base", "humaneval": 41.5, "mbpp": 52.0, "n": (164, 378), "of": None}
sub = k.score_line("tuned", {"humaneval": (None, 82), "mbpp": (60.25, 126)}, {"humaneval": 164, "mbpp": 378})
assert sub == "CODER tuned humaneval+ n/a mbpp+ 60.2% n=82/126 subset of 164/378", sub
assert k.parse_score_line(sub) == {"stage": "tuned", "humaneval": None, "mbpp": 60.2, "n": (82, 126), "of": (164, 378)}
assert k.parse_score_line("CODER base humaneval+ soon") is None
assert k.run_line(5873, 4, "microsoft/Phi-4-mini-instruct") == "CODER rows=5873 seed=4 base=microsoft/Phi-4-mini-instruct"
stats = {"rows": 640, "steps": 40, "total": 368, "tokens": 400000, "start": time.time() - 1000}
train = k.train_line(stats, "deadline")
assert train.startswith("CODER train rows=640 steps=40/368 tokens=400000 minutes=16.") and train.endswith(" tok/s=400 stop=deadline"), train
log = json.dumps([{"stream_name": "stdout", "data": x + "\n"} for x in
                  ("downloading", k.run_line(5873, 4, "microsoft/Phi-4-mini-instruct"), line, train, sub.replace("tuned", "base"), sub)])
got = k.parse_log(log)
assert got["run"] == {"rows": 5873, "seed": 4, "base": "microsoft/Phi-4-mini-instruct"}, got
assert got["base"]["n"] == (82, 126) and got["tuned"]["mbpp"] == 60.2  # the last line of each kind wins
assert got["train"]["stop"] == "deadline" and got["train"]["steps"] == 40 and got["train"]["tok_s"] == 400
escaped = k.parse_log(log.replace("/", "\\/"))  # a log writer that escapes slashes
assert escaped == got, escaped
assert k.parse_log("nothing here") == {"run": None, "base": None, "tuned": None, "train": None}

# stops, budget and installs
assert k.bad_loss(float("nan")) and k.bad_loss(float("-inf")) and not k.bad_loss(0.0) and not k.bad_loss(2.3)
assert k.train_deadline(1000.0, 285, 1200) == 1000.0 + 285 * 60 - (1500 + 600)
assert k.missing([("a", "a==1"), ("b", "b==2")], lambda m: m == "a") == ["b==2"]
assert all("==" in spec for _, spec in k.PINS)
k.self_check()
print("ok")
