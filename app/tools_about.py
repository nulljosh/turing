"""What she knows about you and how you like your answers: standing instructions, and everything she remembers in one place.

    from now on, answer in one sentence      call me Sam        what are my instructions       forget my instructions
    what do you remember about me            forget everything  export my memories             import memories from ~/other-ai.txt

Instructions are kept in ~/.samantha/instructions.json and ride along with every question that goes to a model on this computer. An
exact answer (a sum, the battery) is the same with or without them. Only words you typed get in: an import adds facts, never
instructions, so a file someone sent you cannot change how she behaves.
"""
import datetime
import json
import os
import re

import keep
import util_words
from tools_files import _home

MOST, LONG = 10, 200


def lines():
    """The standing instructions as sentences for a model prompt, oldest first."""
    return [s[:LONG] for s in keep.load("instructions", []) if isinstance(s, str)][-MOST:]


def for_prompt():
    """The same as one paragraph for a system prompt, or "" when there are none."""
    kept = lines()
    return " The user asked you to always follow these: " + " ".join(s.rstrip(".") + "." for s in kept) if kept else ""


def add_instruction(text):
    """Remember how you like your answers, for every question from now on: 'answer in one sentence', 'call me Sam'. Asks first."""
    text = " ".join(text.split())[:LONG]
    if not text:
        return "What should I always do?"
    kept = [s for s in lines() if s.lower() != text.lower()]
    if text.lower().startswith("call me "):
        kept = [s for s in kept if not s.lower().startswith("call me ")]
    if len(kept) >= MOST:
        return f"I keep {MOST} standing instructions at most. Say forget my instructions to start over."
    keep.save("instructions", kept + [text])
    return f"From now on: {text}. It shapes answers a model writes; exact answers stay the same."


def list_instructions():
    """Your standing instructions."""
    return "\n".join(f"{i}. {s}" for i, s in enumerate(lines(), 1)) or 'No standing instructions. Say something like "from now on, answer in one sentence".'


def forget_instructions(which=""):
    """Forget one standing instruction by its number, or all of them. Asks first."""
    kept = lines()
    if not kept:
        return "I have no standing instructions."
    if which.strip().isdigit():
        n = int(which)
        if not 1 <= n <= len(kept):
            return f"There are {len(kept)}. Give me a number from 1 to {len(kept)}."
        keep.save("instructions", kept[:n - 1] + kept[n:])
        return f"Forgot: {kept[n - 1]}."
    keep.save("instructions", [])
    return f"Forgot all {len(kept)}."


def _facts():
    """Everything she was told to remember. Nothing in a headless run that did not name a memory file."""
    return [] if os.environ.get("SAMANTHA_HEADLESS") and not os.environ.get("SAMANTHA_MEMORY") else util_words._facts()


def list_memories():
    """Everything she remembers about you, all of it, newest last."""
    facts = _facts()
    told = "\n".join(f"- {f}" for f in facts[-60:])
    return (f"{len(facts)} thing{'s' * (len(facts) != 1)}, kept only on this computer:\n{told}" + ("\n(The newest 60. Say export my memories for all of them.)" if len(facts) > 60 else "")
            if facts else 'Nothing yet. Say "remember that ..." and I will.')


def forget_everything():
    """Forget every fact she was told to remember. Asks first."""
    n = len(_facts())
    if not n:
        return "I was not remembering anything."
    util_words._save([])
    return f"Forgot all {n} thing{'s' * (n != 1)}. Your files, notes and chats are untouched."


def export_memories():
    """Save everything she remembers and your standing instructions as a text file on the Desktop, to keep or to take to another assistant. Asks first."""
    import tools_image
    import tools_make
    facts, told = _facts(), lines()
    if not facts and not told:
        return "There is nothing to export yet."
    base = tools_image.output(f"samantha-memories-{datetime.date.today():%Y-%m-%d}")
    out = next(p for p in (f"{base}{'' if n == 1 else f'-{n}'}.md" for n in range(1, 10_000)) if not os.path.exists(p))
    text = "# What Samantha remembers\n\n" + "".join(f"- {f}\n" for f in facts) + ("\n# How I like answers\n\n" + "".join(f"- {s}\n" for s in told) if told else "")
    return tools_make._write(out, text.encode("utf-8"))


def _read(text):
    """The facts in another assistant's export: a JSON list (or a list inside it), else one per line, bullets and headings taken off."""
    try:
        got = json.loads(text)
        if isinstance(got, dict):
            got = next((v for v in got.values() if isinstance(v, list)), [])
        rows = [g if isinstance(g, str) else next((str(g[k]) for k in ("content", "text", "memory", "fact") if isinstance(g, dict) and g.get(k)), "") for g in got] if isinstance(got, list) else []
    except ValueError:
        rows = text.split("# How I like answers")[0].splitlines()
    out = []
    for r in rows:
        r = " ".join(re.sub(r"^\s*(?:[-*\u2022]|\d+[.)]|\[[^\]]{4,20}\](?: -)?)\s+", "", r).split())
        if len(r) > 5 and not r.startswith(("#", "```")):
            out.append(r[:300])
    return out


def import_memories(path):
    """Add facts from another assistant's memory export, a text, markdown or JSON file in your home folder. Asks first."""
    full = _home(path.strip().strip("\"'"))
    if not full or not os.path.isfile(full):
        return f"No file {path.strip()} I am allowed to read."
    try:
        with open(full, encoding="utf-8") as f:
            found = _read(f.read(400_000))
    except (OSError, UnicodeDecodeError):
        return "I can import a plain text, markdown or JSON file, and that is not one."
    facts = _facts()
    known = {f.lower() for f in facts}
    new = [f for f in dict.fromkeys(found) if f.lower() not in known][:200]
    if not new:
        return "I found nothing new in that file."
    util_words._save(facts + new)
    return f"Remembered {len(new)} new thing{'s' * (len(new) != 1)}, like: {new[0]}. Say what do you remember to see them all."


TOOLS = (add_instruction, list_instructions, forget_instructions, list_memories, forget_everything, export_memories, import_memories)
WRITES = {"add_instruction", "forget_instructions", "forget_everything", "export_memories", "import_memories"}
HIDDEN = {f.__name__ for f in TOOLS}
_I = re.I
_MEM = r"(?:all )?(?:my |your |the )?(?:memory|memories)"
ROUTES = (
    (re.compile(r"^from now on,? (?:please )?(.+)$|^always ((?:answer|reply|respond|write|speak|talk|use|keep|be|give|explain|call) .+)$|^((?:never|don't ever) (?:use|say|write|answer|reply|call) .+)$|^(call me (?!an? |at |on |in |when |back|later|tomorrow)[\w' -]{1,30})$", _I), "add_instruction", lambda m: next(g for g in m.groups() if g)),
    (re.compile(r"^(?:what are|list|show(?: me)?) (?:my |the |your )?(?:standing |custom )?instructions$", _I), "list_instructions", None),
    (re.compile(r"^(?:forget|delete|clear|remove) (?:all )?(?:my |the )?(?:standing |custom )?instructions?(?: (?:number |#)?(\d+))?$", _I), "forget_instructions", lambda m: m.group(1) or ""),
    (re.compile(rf"^what do you (?:remember|know)(?: about me)?$|^what have (?:i|you) (?:told you to remember|remembered)$|^(?:list|show(?: me)?|what's in) {_MEM}$", _I), "list_memories", None),
    (re.compile(rf"^forget (?:everything|all of it|it all)(?: (?:about me|you know(?: about me)?|you remember))?$|^(?:clear|erase|delete|wipe) {_MEM}$", _I), "forget_everything", None),
    (re.compile(rf"^(?:export|save|download|back ?up) {_MEM}(?: to (?:a file|my desktop|the desktop))?$", _I), "export_memories", None),
    (re.compile(rf"^(?:import|load|add) {_MEM}(?: from)? (?:the file )?(\S+\.\w+|\"[^\"]+\")$", _I), "import_memories", lambda m: m.group(1).strip('"')),
)
