"""Does her tool-picker model make function calls the way the Berkeley Function Calling Leaderboard grades them?

Outside benchmark: the BFCL v3 `simple` split, 400 cases, and `multiple`, 200. Each case is one user question with one
function schema (simple) or two to four to pick from (multiple), and always one right call. The model gets the schema, answers with one JSON object
{"name": ..., "arguments": {...}}, and is scored the BFCL "AST" way: the function name must match, every required
argument must be present with a value in the possible-answer set, and no argument outside the answer may appear.
Values compare as BFCL's checker does: numbers by value (a quoted "5" is not a number), strings with case, spaces
and the punctuation , . / - _ * ^ ignored.

The data (under a megabyte) is cached under eval/data/bfcl/ and fetched once from Hugging Face. The tools round on Kaggle
(training/kaggle/agent) carries this file and scores both splits, before and after training (12.0 bar 2).
Model calls go to the oMLX OpenAI-style endpoint on localhost:8000. --dry scores the possible answers themselves,
which must give 100 percent, so the harness can be checked without a model.

Run: python3 eval/bfcl.py [--split simple|multiple] [--model ID] [--limit N] [--dry]
"""
import argparse
import json
import os
import re
import sys
import urllib.request

# a Kaggle script has no __file__: the data then lands in the folder it runs in
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) if "__file__" in globals() else os.getcwd()
DATA_DIR = os.path.join(ROOT, "eval", "data", "bfcl")
HF_BASE = "https://huggingface.co/datasets/gorilla-llm/Berkeley-Function-Calling-Leaderboard/resolve/main/"
SPLITS = ("simple", "multiple")
ENDPOINT = "http://localhost:8000/v1/chat/completions"
DEFAULT_MODEL = "trommatic--samantha-hands-1.5b-mlx"

SYSTEM = (
    "You are a function-calling assistant. You are given functions as JSON schemas. Pick the one function "
    "that answers the user and fill its arguments from the request. Reply with exactly one JSON object and "
    'nothing else, in the form {"name": "<function name>", "arguments": {"<argument>": <value>}}.'
)


def files(split):
    """(questions, answers): the two file names of a split."""
    return f"BFCL_v3_{split}.json", os.path.join("possible_answer", f"BFCL_v3_{split}.json")


def ensure_data(split="simple"):
    """Make sure both files of a split are cached locally, downloading any that are missing."""
    for name in files(split):
        path = os.path.join(DATA_DIR, name)
        if os.path.exists(path):
            continue
        os.makedirs(os.path.dirname(path), exist_ok=True)
        print(f"fetching {name} ...", file=sys.stderr)
        urllib.request.urlretrieve(HF_BASE + name, path)
    return DATA_DIR


def read_jsonl(path):
    """Read a JSON-lines file into a list of dicts, skipping blank lines."""
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def load_cases(split="simple"):
    """Join each BFCL question with its possible answer by id, in file order."""
    ensure_data(split)
    asked, answered = files(split)
    questions = read_jsonl(os.path.join(DATA_DIR, asked))
    answers = {row["id"]: row["ground_truth"] for row in read_jsonl(os.path.join(DATA_DIR, answered))}
    cases = []
    for q in questions:
        cases.append({
            "id": q["id"],
            "question": question_text(q["question"]),
            "functions": q["function"],
            "truth": answers[q["id"]],
        })
    return cases


def load_all():
    """{split: cases} for every split, or {} when they cannot be read: a training round goes on without this score."""
    try:
        return {split: load_cases(split) for split in SPLITS}
    except Exception as err:
        print(f"no BFCL this time: {err}", flush=True)
        return {}


def question_text(turns):
    """Flatten BFCL's nested message list into the user's words, joined in order."""
    messages = [m for turn in turns for m in (turn if isinstance(turn, list) else [turn])]
    return "\n".join(str(m.get("content", "")) for m in messages if m.get("role", "user") == "user")


def build_messages(question, functions):
    """Build the chat messages: the function schemas in the system turn, the user's question in the user turn."""
    schemas = "\n".join(json.dumps(fn, ensure_ascii=False) for fn in functions)
    return [
        {"role": "system", "content": SYSTEM + "\n\nFunctions:\n" + schemas},
        {"role": "user", "content": question},
    ]


def parse_call(text):
    """Pull the first JSON object out of a model reply, tolerating code fences and surrounding prose."""
    text = (text or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        obj = json.loads(text[start:end + 1])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def number(x):
    """Return x as a float when it is a JSON number, else None. Booleans and numeric strings are not numbers, as in BFCL."""
    if isinstance(x, bool) or not isinstance(x, (int, float)):
        return None
    return float(x)


def standardize(text):
    """BFCL's standardize_string: drop spaces and , . / - _ * ^, lowercase, single quotes to double."""
    return re.sub(r"[ ,./\-_*^]", "", text).lower().replace("'", '"')


def loose(got, want):
    """Compare two argument values the way BFCL's AST checker does: numbers by value, strings standardized.

    ponytail: int and float compare by value; BFCL also fails a float where the schema says integer, add the
    schema type here if a model ever leans on that."""
    if isinstance(got, bool) or isinstance(want, bool):
        return got is want
    a, b = number(got), number(want)
    if a is not None and b is not None:
        return a == b
    if isinstance(got, str) and isinstance(want, str):
        return standardize(got) == standardize(want)
    if isinstance(got, list) and isinstance(want, list):
        return len(got) == len(want) and all(loose(g, w) for g, w in zip(got, want))
    if isinstance(got, dict) and isinstance(want, dict):
        return got.keys() == want.keys() and all(loose(got[k], want[k]) for k in got)
    return got == want


def score(call, truth):
    """True when a parsed call matches one of the possible answers the BFCL AST way.

    `truth` is BFCL's ground_truth list. The name must match. A parameter listed with "" among its accepted values
    is optional, so the model may leave it out; every other parameter must be present and match one of its accepted
    values. A parameter the answer never lists is a fail, as BFCL counts it.
    """
    if not isinstance(call, dict):
        return False
    args = call.get("arguments", {})
    if args is None:
        args = {}
    if not isinstance(args, dict):
        return False
    return any(match_one(call.get("name"), args, answer) for answer in truth)


def match_one(name, args, answer):
    """Check one call against one possible answer: {function name: {parameter: accepted values}}."""
    want_name, params = next(iter(answer.items()))
    if name != want_name:
        return False
    for key, accepted in params.items():
        if key not in args:
            if "" in accepted:
                continue
            return False
        if not any(loose(args[key], value) for value in accepted):
            return False
    return all(key in params for key in args)


def right_call(call, truth):
    """True when (name, args), however the model wrote it, is a call the case accepts; (None, None) is no call."""
    name, args = call
    return isinstance(args, dict) and any(match_one(name, args, answer) for answer in truth)


def split_scores(right):
    """One line from {split: [right or wrong, ...]}: all of them together, then each split, then how many."""
    every = [r for got in right.values() for r in got]

    def share(got):
        """A percentage to one decimal."""
        return f"{100 * sum(got) / max(len(got), 1):.1f}%"
    return f"bfcl {share(every)} " + " ".join(f"{k} {share(v)}" for k, v in right.items()) + " n=" + "/".join(str(len(v)) for v in right.values())


def dry_reply(truth):
    """The first possible answer as a model reply: each parameter set to its first non-empty accepted value."""
    name, params = next(iter(truth[0].items()))
    args = {}
    for key, accepted in params.items():
        values = [v for v in accepted if v != ""]
        if values:
            args[key] = values[0]
    return json.dumps({"name": name, "arguments": args})


def call_model(model, messages, url=ENDPOINT, timeout=120):
    """POST the chat to the OpenAI-style endpoint and return the reply text. Greedy decoding, so runs repeat."""
    body = json.dumps({"model": model, "messages": messages, "temperature": 0, "max_tokens": 512}).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read().decode("utf-8"))
    return data["choices"][0]["message"]["content"] or ""


def run(model=DEFAULT_MODEL, limit=None, dry=False, caller=None, out=print, split="simple"):
    """Score the first `limit` cases (all when None) and return (correct, total).

    dry=True answers each case with its own possible answer instead of asking a model. `caller` is the chat function,
    call_model by default, so tests can stand in for the model.
    """
    cases = load_cases(split)
    if limit:
        cases = cases[:limit]
    caller = caller or call_model
    correct = 0
    for case in cases:
        if dry:
            reply = dry_reply(case["truth"])
        else:
            reply = caller(model, build_messages(case["question"], case["functions"]))
        if score(parse_call(reply), case["truth"]):
            correct += 1
        else:
            out(f"[FAIL] {case['id']}: {(reply or '').strip()[:160]!r}")
    total = len(cases)
    return correct, total


def main(argv=None):
    """Parse the flags, run the benchmark, and print correct/total as the last line."""
    parser = argparse.ArgumentParser(description="BFCL v3, AST-scored, against the oMLX endpoint.")
    parser.add_argument("--model", default=DEFAULT_MODEL, help="model id the endpoint serves")
    parser.add_argument("--split", choices=SPLITS, default="simple")
    parser.add_argument("--limit", type=int, default=None, help="run only the first N cases")
    parser.add_argument("--dry", action="store_true", help="score the possible answers themselves, no model call")
    args = parser.parse_args(argv)
    try:
        correct, total = run(model=args.model, limit=args.limit, dry=args.dry, split=args.split)
    except OSError as e:
        print(f"model endpoint not reachable at {ENDPOINT}: {e}", file=sys.stderr)
        return 1
    print(f"\n{correct}/{total} passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
