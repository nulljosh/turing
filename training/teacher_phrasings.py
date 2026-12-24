"""Teacher and student for the picker: the local 8B writes varied ways of asking for each tool, each row labelled with
that tool, and the rows go into training/teacher_batches/ beside the frontier batches. Nothing here is copied from a
test set: extra_to_data.keep still drops repeats, anything an eval owns, sentences that say a tool's name, and
arguments the guard would not run.

A row keeps its arg only when the arg is empty or copied word for word out of its sentence, the same rule the
templates follow: the arg is always words copied from the command, never computed. Replies that are not a JSON list
of such objects are dropped, never guessed at.

Runs on purpose on a Mac with room for the 8B (ram_guard decides; this 8 GB Mac refuses). Writes a new file and never
overwrites one. refresh_data.py picks the file up on the next Kaggle round.

    python3 training/teacher_phrasings.py --out training/teacher_batches/t8b_1.jsonl --per 10 --rounds 30
    python3 training/teacher_phrasings.py --check     # no model, no network: canned replies
"""
import json
import os
import re
import sys
import tempfile

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
os.environ.setdefault("SAMANTHA_HEADLESS", "1")  # like extra_to_data.py: the tools import is side-effect free
TEACHER_BYTES = int(5.2 * 1024 ** 3)  # qwen3:8b at 4-bit, about 5.2 GB as Ollama stores it


def prompt(tool, doc, n):
    """The chat that asks the teacher for n phrasings of one tool."""
    return [{"role": "user", "content": (
        f"Tool: {tool}. What it does: {doc}\n"
        f"Write {n} different things a person might say to a Mac assistant to ask for this. Each one short, in plain "
        "words. Vary them: questions, polite asks, quick commands, a little slang, no two alike. Never use the tool's "
        "name. If the sentence names a thing the tool needs (an app, a site, a file, a number), put that word or number "
        'exactly as written in the sentence into "arg"; otherwise "arg" is an empty string. Reply with only a JSON list '
        'of objects with the keys "text" and "arg", and nothing else.')}]


def rows_from(reply, tool):
    """The labelled rows in one reply. Each kept row has a short one-line text, and an arg that is empty or appears in
    its text. Anything else in the reply is dropped."""
    match = re.search(r"\[.*\]", reply, re.S)
    try:
        items = json.loads(match.group(0)) if match else []
    except ValueError:
        return []
    out = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            continue
        text, arg = str(item.get("text") or "").strip(), str(item.get("arg") or "").strip()
        if not text or len(text) > 160 or "\n" in text:
            continue
        if arg and arg.lower() not in text.lower():
            continue
        out.append({"text": text, "tool": tool, "arg": arg})
    return out


def write(ask, docs, per, rounds, out_path, log=print):
    """Asks the teacher `rounds` times for each (tool, doc) and appends the new rows to out_path as they come, so a long
    run keeps what it has. A phrasing already written, after lowercasing and dropping punctuation, is not written twice.
    Returns the number of rows written."""
    seen, total = set(), 0
    with open(out_path, "x") as f:  # "x": refuses to overwrite a batch that is already there
        for tool, doc in docs:
            for _ in range(rounds):
                fresh = []
                for row in rows_from(ask(prompt(tool, doc, per)), tool):
                    key = re.sub(r"\W+", " ", row["text"].lower()).strip()
                    if key not in seen:
                        seen.add(key)
                        fresh.append(row)
                f.writelines(json.dumps(r) + "\n" for r in fresh)
                f.flush()
                total += len(fresh)
            log(f"{tool}: {total} rows so far")
    log(f"{total} rows to {out_path}")
    return total


def check():
    """No network, no model: canned replies for two tools."""
    good = 'Sure: [{"text": "open safari", "arg": "safari"}, {"text": "could you fire up notes", "arg": "notes"}, {"text": "what time is it", "arg": ""}]'
    rows = rows_from(good, "open_app")
    assert [r["arg"] for r in rows] == ["safari", "notes", ""], rows
    assert rows_from('[{"text": "open it", "arg": "chrome"}]', "open_app") == []  # arg not in the sentence
    assert rows_from('[{"text": "a\\nb", "arg": ""}, "text only", {"text": "", "arg": ""}]', "x") == []
    assert rows_from("no list here", "x") == [] and rows_from("[not json]", "x") == []
    replies = {"open_app": good, "screenshot": '[{"text": "take a screenshot", "arg": ""}, {"text": "take a screenshot", "arg": ""}]'}
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "t.jsonl")
        n = write(lambda messages: replies[messages[0]["content"].split(".")[0].split(": ")[1]],
                  [("open_app", "Opens an app."), ("screenshot", "Takes a screenshot.")], 3, 1, out, log=lambda _: None)
        assert n == 4, n  # three from open_app, and one from screenshot: its second copy is a repeat
        assert [json.loads(l)["tool"] for l in open(out)] == ["open_app"] * 3 + ["screenshot"]
        try:
            write(lambda messages: good, [("open_app", "x")], 3, 1, out, log=lambda _: None)
            raise AssertionError("an existing batch was overwritten")
        except FileExistsError:
            pass
    print("teacher_phrasings ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        import ram_guard
        import tools
        import tools_llm

        def flag(name, default):
            """The value after a command-line flag, or a default."""
            return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default

        out = flag("--out", None)
        if not out:
            sys.exit(__doc__)
        ram_guard.require(TEACHER_BYTES, "the 8B teacher", headless_ok=True)  # a person runs this on purpose, so headless is fine
        docs = [(name, (f.__doc__ or name).strip().splitlines()[0]) for name, f in sorted(tools.model_tools().items())]
        ask = lambda messages: tools_llm._ask_ollama(messages, tools_llm.OLLAMA_MODEL)[0]  # noqa: E731
        write(ask, docs, int(flag("--per", "10")), int(flag("--rounds", "30")), out)
