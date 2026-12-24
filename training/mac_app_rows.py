"""Practice rows for the Mac apps: every Apple app since 2001, by today's name and its old ones, asked for the many ways
people ask, and as many sentences that only mention an app and want nothing. Written to teacher_batches/, which the nightly
Kaggle picker round learns from (training/kaggle/refresh_data.py). No phrasing here is in eval/heldout_macapps.jsonl.

Run: python3 training/mac_app_rows.py"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "app")]
os.environ["SAMANTHA_HEADLESS"] = "1"
from hands_pools import MAC_APPS, MAC_JOBS  # noqa: E402

OPEN = ("open {}", "launch {} please", "start {} up", "can you open {} for me", "bring {} up", "i need {} open", "fire up {}", "hey open {}", "{} open please", "go ahead and launch {}", "lets have {} open", "get {} running")
ABOUT = ("what is the {} app", "whats the {} app for", "what does the {} app do on a mac", "tell me about the {} app", "do i still need the {} app", "what happened to the {} app", "what replaced the {} app",
         "what is this {} app on my mac", "is the {} app any use", "explain the {} app to me", "whats {} on a mac", "can i delete the {} app or is it for something")
JOB = ("which app do i use to {}", "what app can {}", "is there an app to {} on here", "what do i use to {} on this mac", "how do i {} on a mac", "what mac app lets me {}", "i want to {}, what app is that",
       "whats the best built in app to {}", "do i already have an app to {}", "how can i {} with what came on this mac")
IDLE = ("i really like {}", "my dad uses {} every day", "{} looks different in the new version", "someone at work told me {} is great", "i learned {} at school", "{} was my favourite app", "we talked about {} at lunch",
        "the {} icon is nice", "i had {} open all morning", "{} came with my first mac", "who designed {}", "was {} written in objective c")


def rows(seed=2001):
    """Every row, shuffled the same way each time."""
    rng, out = random.Random(seed), {}
    for name in MAC_APPS[0]:
        for t in rng.sample(OPEN, 3):
            out[t.format(name)] = ("open_app", name)
        for t in rng.sample(ABOUT, 3):
            out[t.format(name)] = ("about_app", name)
        for t in rng.sample(IDLE, 2):
            out[t.format(name)] = (None, "")
    for task in MAC_JOBS[0]:
        for t in JOB:
            out[t.format(task)] = ("app_to_use", task)
    items = [{"text": text, "tool": tool, "arg": arg} for text, (tool, arg) in out.items()]
    rng.shuffle(items)
    return items


if __name__ == "__main__":
    path = os.path.join(HERE, "teacher_batches", "b10_macapps.jsonl")
    made = rows()
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(r) + "\n" for r in made)
    print(len(made), "rows in", os.path.relpath(path, os.path.dirname(HERE)))
