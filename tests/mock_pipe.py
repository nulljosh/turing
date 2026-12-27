"""A stand-in for app/chat_pipe.py: the same JSON lines, scripted answers, no model. For pictures of the Mac app on GitHub.
Anything with a clock in it runs her real tool: a scripted "7 days until December 25" was wrong the next morning."""
import json
import os
import sys
import time

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import tools  # noqa: E402

ANSWERS = [
    ("palindrome", [], 'Here it is.\n```python\ndef is_palindrome(word):\n    """True when a word reads the same both ways."""\n'
     '    word = word.lower()\n    return word == word[::-1]\n```\nTry `is_palindrome("Racecar")`, which gives True.'
     " (Answered by Samantha's coder on this Mac.)"),
    ("tofino", [], "## A weekend in Tofino\nIt will rain, so pack for wet first.\n\n**Wear**\n- A shell jacket and real boots\n- Wool socks, "
     "two pairs\n  - and one dry pair you never touch\n\n**Carry**\n1. Water and a towel\n2. A paper map, the signal drops past Ucluelet\n\n"
     "> Check the tide table before you walk the beach. (Answered by Qwen3.5-9B on this Mac.)"),
    ("tokyo", ["time_in(tokyo)"], lambda: tools.act("time in tokyo")),
    ("christmas", ["days_until(christmas)"], lambda: tools.act("days until christmas")),
    ("find", ["find_file(lease)"], "Two files match:\n- **lease-2026.pdf**, in Documents\n- **lease-draft.pages**, in Desktop"),
]


def say(**line):
    """One protocol line out."""
    print(json.dumps(line), flush=True)


def main():
    """Read asks, play the script. A 'remind' or 'trash' asks first, as the real one does."""
    say(mode={"voice": False, "face": False})
    if os.environ.get("MOCK_SETUP"):  # the picture of a question asked during setup
        say(working="Setting up Samantha: getting her packages (2 of 2). This can take a few minutes")
        time.sleep(60)
    for raw in sys.stdin:
        msg = json.loads(raw)
        if "yes" in msg:
            say(answer="Done, the reminder is in." if msg["yes"] else "Left it alone.")
            continue
        if "pair" in msg:
            on = msg["pair"] != "off"
            say(pair={"on": on, "host": "192.168.1.20", "link": "samantha://pair?host=192.168.1.20&port=8128&token=" + "0" * 64} if on else {"on": False})
            continue
        ask = msg["ask"].lower()
        time.sleep(0.3)
        if "remind" in ask:
            say(confirm={"name": "new_reminder", "args": ["call dad", "5:00 PM"], "note": ""})
            continue
        for word, steps, answer in ANSWERS:
            if word in ask:
                for step in steps:
                    say(working=step)
                say(answer=answer() if callable(answer) else answer)
                break
        else:
            if "slow" in ask:
                time.sleep(60)
            say(answer="I can do that.")


if __name__ == "__main__":
    main()
