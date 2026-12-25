#!/usr/bin/env python3
"""A pretend Mac for the Android test: the real app/phone_bridge.py with a scripted Samantha behind it, so signatures,
streaming and the ask-first round trip are the real ones. Prints what each question's confirm came back as."""
import os
import sys
import tempfile

os.environ["SAMANTHA_HOME"] = tempfile.mkdtemp()
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "app"))
import phone_bridge  # noqa: E402


def answer(question, log, confirm, chat=()):
    """Three scripted turns: one that must ask first, one with code, and a plain one with a model's name on it."""
    if "trash" in question:
        log("trash_file(~/Downloads/old.zip)")
        return "Moved old.zip to the Trash." if confirm("trash_file", ("~/Downloads/old.zip",)) else "Left it where it is."
    if "python" in question:
        return "Here it is:\n```python\ndef reverse(text):\n    return text[::-1]\n```\nCall reverse(\"hello\")."
    return "Your Mac heard: " + question + " (Answered by Qwen3.5-9B on this Mac.)"


if __name__ == "__main__":
    with open(phone_bridge.token_path(), "w") as f:
        f.write("a" * 64 + "\n")
    print("the pretend Mac is up", flush=True)
    phone_bridge.make_server("a" * 64, answer, "127.0.0.1", 8128).serve_forever()
