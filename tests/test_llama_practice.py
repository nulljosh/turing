"""The practice kernel's llama.cpp round as Kaggle runs it, bundle and all, with stand-in servers: each may die at its
first question and lose what it was writing, every task still gets an answer and its tests, and a clock that has run out
asks nothing more."""
import os
import sys
import tempfile
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.environ.update(GGUF="base.gguf", THINK="64", TRIES="2", SEQS="2", PRACTICE_MIN="5", SEED="3")
sys.path.insert(0, os.path.join(ROOT, "training", "kaggle"))
import track  # noqa: E402

k = {"__name__": "practice kernel", "__file__": __file__}
exec(compile(track.bundle("practice", 3), "practice kernel", "exec"), k)  # our own files, joined as track.py pushes them
k["tested"] = lambda task, reply, ended: ended and k["said"](reply) == task["want"]  # no model-written code runs here

with tempfile.TemporaryDirectory() as d:
    os.environ["SERVER_LOGS"] = d
    tasks = [{"id": w, "kind": "python", "ask": [{"role": "user", "content": w}], "want": "DOG" if w == "cat" else w.upper()} for w in ("ant", "bee", "cat", "dog", "eel")]
    try:
        at = k["start_cards"](k["fake_llama"](d), "base.gguf", 2, 2, 64)
        tried = k["answer_llama"](tasks, at)
        k["PRACTICE_MIN"] = -1
        assert k["answer_llama"](tasks, at) == [], "the clock had run out"
    finally:
        k["stop_cards"]()

assert [t["id"] for t, _ in tried] == ["ant", "bee", "cat", "dog", "eel"], tried
assert sum(len(a) for _, a in tried) >= 6 and tried[-1][1][-1] == ("hm\n</think>\n\nEEL", True, True), tried
assert {t["id"]: all(ok for *_, ok in a) for t, a in tried} == {"ant": True, "bee": True, "cat": False, "dog": True, "eel": True}, tried
assert k["TEST_UNTIL"][0] > time.time() - 60
line = k["out_of_time"]([({}, [(f"hm\n\n{k['WRAP_UP']}\n</think>\n\nx", True, True), ("hm\n</think>\n\nx", True, True)])])
assert line.endswith("1 of 2 answers, 1 of them right"), line
print("ok")
