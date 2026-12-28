"""A line-delimited JSON front door onto her real answer chain, for a native GUI (or any other host process) to
drive instead of a terminal. Same shape as serve.py and mcp_server.py: a different door, the exact same
harness.Session and chat.safe_turn underneath, so a native window app needs zero copy of her logic.

Protocol, one JSON object per line, unbuffered stdin/stdout:
    host -> her:  {"ask": "what you typed"}             "before": your last few questions in the chat on screen, and "said": her
                  reply to each, both optional: a follow-up then works in a chat that was reopened or stopped, and a new chat
                  starts with nothing remembered
    her -> host:  {"working": "tool_name(args)"}      zero or more, as each tool call is found
    her -> host:  {"confirm": {"name": "...", "args": [...], "note": "..."}}   only before a write; blocks for a
                  reply. "note" only appears when the step costs money (restyle, keep_look) and names the price
    host -> her:  {"yes": true}                        or {"yes": false}
    her -> host:  {"mode": {"voice": bool, "face": bool}}   only after a switch: {"ask": "/voice"} or {"ask": "/face"}
                  (any line chat.toggle() knows). Voice on here means she says every reply out loud; face on opens
                  her face window. Neither ever reaches the harness
    her -> host:  {"answer": "the final reply"}         exactly one per turn, always last
    host -> her:  {"pair": "on"}                       open the iPhone's door (phone_bridge.Door); "off" closes it, "new"
                  changes its secret, and "at": "192.168.1.20" with "on" opens it only if this Mac still has that address
    her -> host:  {"pair": {"on": bool, "host": "...", "link": "samantha://pair?...", "why": "..."}}   not a turn: no answer

    python3 app/chat_pipe.py            # runs the protocol over real stdin/stdout
    python3 app/chat_pipe.py --check    # a fake terminal drives one full turn and one confirm, no model needed
"""
import json
import re
import sys

import feedback
import followup
import tools_chats
import untrusted
import urgent

HISTORY_TURNS = 10  # how many past turns a follow-up ("again", "again for X", "open it") can see
SWITCHES = {"/voice": "voice", "voice": "voice", "voice on": "voice", "voice off": "voice", "voice mode": "voice", "talk": "voice",
            "/face": "face", "/video": "face", "face": "face", "video": "face", "face on": "face", "face off": "face",
            "video on": "face", "video off": "face"}  # chat.toggle()'s words, plus "voice off" since here voice stays a mode


def switch(which, modes):
    """Flip voice or face for this session and say what changed. modes is {"voice": bool, "face": server or None}.
    The face window prints nothing to stdout here: that would break the protocol."""
    if which == "voice":
        modes["voice"] = not modes["voice"]
        return "Voice on: I'll say my replies out loud." if modes["voice"] else "Voice off."
    import face
    if modes["face"]:
        modes["face"].shutdown()
        modes["face"] = None
        return "Face off."
    if not face.available():
        return f"No face yet: make one with the character-creator skill into {face.CHARACTER}."
    modes["face"] = face.start()
    return "Face on." if modes["face"] else "Her face is already open in another window."


HUSH = re.compile(r"^(?:stop|stop talking|shh+|hush|quiet|be quiet|enough)[.!]?$", re.I)


def _say_aloud(text):
    """Speak one reply in the background so the pipe never waits on the audio."""
    import threading
    import voice
    threading.Thread(target=voice.speak, args=(text,), daemon=True).start()


class OneAtATime:
    """ask_fn on one thread of its own, one turn at a time: the Mac's window and a paired iPhone share one loaded model,
    and MLX wants the thread that loaded it."""

    def __init__(self, ask_fn):
        """Start the thread; it ends with the process."""
        import queue
        import threading
        self.ask_fn, self.jobs = ask_fn, queue.Queue()
        threading.Thread(target=self._work, daemon=True).start()

    def _work(self):
        """Answer the turns in the order they came."""
        while True:
            done, question, log, confirm, more = self.jobs.get()
            if done.set_running_or_notify_cancel():
                try:
                    done.set_result(self.ask_fn(question, log=log, confirm=confirm, **more))
                except BaseException as e:  # the asker's to handle, and the next turn still runs
                    done.set_exception(e)

    def __call__(self, question, log, confirm, wait=None, **more):
        """One turn's answer. With wait, a turn that has not started in that many seconds is given up."""
        from concurrent.futures import Future, TimeoutError as TooLong
        done = Future()
        self.jobs.put((done, question, log, confirm, more))
        try:
            return done.result(wait)
        except TooLong:
            return "I'm busy on the Mac. Try again in a minute." if done.cancel() else done.result()


def run(read_line, write, ask_fn, phone=None):
    """The protocol loop: one {"ask": ...} in, {"working"}*, an optional {"confirm"}/{"yes"} round trip, then
    exactly one {"answer": ...}. read_line() returns the next input line or None at EOF; write(obj) sends one
    reply. ask_fn(question, log, confirm) answers one turn, same signature as harness.Session.ask. A message that leans on the
    chat and can't be made whole ("shorter", "which is bigger?") brings it along as chat=history, and only then.

    A fresh harness.Session is made per turn (see _real_ask), so there is no Session history to rate against.
    `last` tracks the one turn this process just answered instead, updated after every real turn, so "good"/
    "wrong" here is caught the same way as harness.Session.ask: before ask_fn, before any tool runs.

    `history` is this process's own per-turn record, the same shape as harness.Session.history ({"q", "calls",
    "result"}), kept to the last HISTORY_TURNS so a follow-up ("again", "again for X", "open it") works here
    exactly like it does through harness.Session, even though a fresh Session is made every turn.

    `phone` answers {"pair": ...} lines. Only the Mac's own window has one: a paired iPhone can't open or close doors."""
    last = {"q": None, "tool": "answer", "args": (), "reply": None}
    history = []
    modes = {"voice": False, "face": None}
    waiting = []  # asks that arrived while she was waiting on a yes
    while True:
        line = waiting.pop(0) if waiting else read_line()
        if line is None:
            return
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
            if phone and isinstance(msg, dict) and "pair" in msg:
                write({"pair": phone(msg)})
                continue
            question = msg["ask"]
            if not isinstance(question, str):
                raise TypeError("an ask is words")
            before, said = msg.get("before"), msg.get("said")
        except (ValueError, KeyError, TypeError):
            write({"answer": "That did not look like a question."})
            continue
        if isinstance(before, list) and not {h["typed"] for h in history} & set(map(str, before)):  # another chat than the one she remembers
            said = said if isinstance(said, list) and len(said) == len(before) else [""] * len(before)
            history[:] = [{"q": str(b), "typed": str(b), "calls": [], "result": str(a), "read": True} for b, a in zip(before, said)][-HISTORY_TURNS:]  # which tool gave a reply is not known here, so each counts as read

        bare = question.strip()
        if not bare:
            write({"answer": "That did not look like a question."})
            continue
        if modes["voice"]:
            import voice
            voice.hush()  # anything new from you cuts her off mid-sentence
            if HUSH.match(bare):
                write({"answer": "Okay."})
                continue
        which = SWITCHES.get(bare.lower())
        if which:
            said = switch(which, modes)
            write({"mode": {"voice": modes["voice"], "face": bool(modes["face"])}})
            write({"answer": said})
            continue
        if feedback.is_summary(bare):
            write({"answer": feedback.feedback_summary()})
            continue
        verdict = feedback.match(bare)
        if verdict:
            if last["q"] is None:
                write({"answer": "Nothing to rate yet."})
            else:
                write({"answer": feedback.record(last["q"], last["tool"], last["args"], last["reply"], *verdict)})
            continue

        if followup.is_again(bare) and not history:
            write({"answer": "Nothing to do again yet."})
            continue
        import tools  # the same stripped sentence the harness hands the resolver ("photo.jpg please" is "photo.jpg")
        low = urgent.told(followup.turns(history))  # she just gave you a number to call: now she stays with you, and nothing is rewritten or looked up
        resolved = followup.resolve(tools._bare(bare), history) or (None if low else followup.whole(bare, history))
        if resolved:
            question = resolved
        leaning = {"chat": list(history)} if history and not resolved and (low or followup.leans(tools._bare(bare)) or followup.about_code(tools._bare(bare), history)) else {}

        calls = []

        def log(text):
            """Every tool call, as it is found."""
            calls.append(text.strip())
            write({"working": text.strip()})

        def confirm(name, args):
            """Ask the host, block for exactly one reply line."""
            import harness
            ask = {"name": name, "args": list(args)}
            if harness.confirm_note(name):
                ask["note"] = harness.confirm_note(name)
            write({"confirm": ask})
            reply = read_line()
            try:
                said = json.loads(reply or "{}")
                if "ask" in said:  # something else was typed: that is a no to this, and its own turn comes next
                    waiting.append(reply)
                return bool(said.get("yes"))
            except ValueError:
                return False

        try:
            answer = ask_fn(question, log=log, confirm=confirm, **leaning)
        except Exception as e:  # a broken tool is a reply, never the end of the session
            answer = f"Something broke while I was doing that ({type(e).__name__}). Ask me again, or another way."
        tool, args = feedback.parse_calls(calls)
        last.update(q=question, tool=tool, args=args, reply=answer or "")
        read = any(untrusted.is_untrusted(said) for _, said in followup.turns(leaning.get("chat")))  # a reply made from a page she read is still the page's
        history.append({"q": question, "typed": bare, "calls": list(calls), "result": answer or "", "read": read})
        del history[:-HISTORY_TURNS]
        tools_chats.add(question, answer or "")
        write({"answer": answer if answer is not None else "That is not a command I know."})
        if modes["voice"] and answer:
            _say_aloud(answer)


def _stdio():
    """read_line/write bound to the real, unbuffered process stdio."""
    sys.stdin.reconfigure(errors="replace")  # bytes that are not UTF-8 are a bad question, not the end of the session
    def read_line():
        """One line from real stdin, or None at EOF."""
        line = sys.stdin.readline()
        return line if line else None

    def write(obj):
        """One JSON object to real stdout, flushed at once."""
        sys.stdout.write(json.dumps(obj) + "\n")
        sys.stdout.flush()
    return read_line, write


def _local_coder_here():
    """True when this Mac can answer a coding question itself: there is room for her coder, and her own coder is ready or a
    model server or model file is already here (app/tools_llm.py). Having the RAM alone is not enough: a Mac with no coder never answers."""
    import os
    import ram_guard
    import tools_llm
    if not ram_guard.room_for(ram_guard.EST_3B, "her coder")[0]:
        return False
    return bool(tools_llm._own_ready() or os.path.exists(tools_llm.LOCAL_GGUF)
                or tools_llm._get(tools_llm.OMLX + "/v1/models") is not None or tools_llm._get(tools_llm.OLLAMA + "/api/tags") is not None)


def _hosted_code(question, log, where=None, chat=None, here=_local_coder_here):
    """Code from the hosted model `samantha code` uses, for a Mac that can't run her own coder. None when this is not a coding
    request or this Mac can run hers. Only the question is sent, only when ~/.samantha/cloud.json is there, and the reply names the model."""
    import tools_llm
    if not tools_llm.CODING.search(question):
        return None
    import code_cloud
    if here():
        return None
    where = where or code_cloud.settings()
    if not where and tools_llm.apple_ready():
        return None  # tools_llm.fallback gets it: a small model that says its name beats a no
    if not where:
        return "This Mac can't run my coding model. A model in the cloud can write this instead, once it is set up on this Mac: in the app, open the File menu and choose Welcome."
    name = code_cloud.NAMES["quick"]
    log(f"  [{name} on Cloudflare]")
    ask = [{"role": "system", "content": "You write code inside a chat window. Give one short sentence, then the code in one fenced block with its language named. No preamble, no emojis."},
           {"role": "user", "content": question}]
    try:
        got = (chat or code_cloud.chat)(where, "quick", ask, effort="low")
    except code_cloud.CloudError as e:
        return str(e)
    return (got["content"].strip() or "The model sent nothing back. Ask again.") + f"\n\nWritten by {name} on Cloudflare, not on this Mac."


def _or_cloud(question, answer, log, where=None, chat=None):
    """The answer, unless it is the "couldn't find anything" decline on a coding question: then the hosted model answers,
    as on a Mac with no coder. A Mac can count its coder as here and still never get an answer from it (no model could load)."""
    from ask_web import OUT_OF_SCOPE
    if answer != OUT_OF_SCOPE:
        return answer
    hosted = _hosted_code(question, log, where, chat, here=lambda: False)
    return answer if hosted is None else hosted


def _real_ask(question, log, confirm, chat=()):
    """The real answer chain: commands through the harness, questions through chat.safe_turn. `chat` is the turns before this
    one, when the message leans on them."""
    import harness
    import tools
    import tools_llm
    import tools_schedule
    from chat import safe_turn
    turns, answer = followup.turns(chat), None
    tools_llm.SAY[0] = log
    bare = tools._bare(question)
    if not urgent.told(turns) and (followup.about_reply(bare, chat) or followup.about_code(bare, chat) and not tools.plan(question)):
        said = tools_llm.fallback(question.strip(), chat=turns)  # as typed: `bare` has no line breaks, and pasted code needs them
        answer = said and tools_llm.labelled(said)
    if answer is None:
        answer = harness.Session(confirm=confirm, log=log).ask(question, or_none=True)
    if answer is None:
        answer = _hosted_code(question, log)
    if answer is None:
        answer, _, _ = safe_turn(question, turns, False, None)
        answer = _or_cloud(question, answer, log)
    late = tools_schedule.late(log)  # what came due while she was closed, after the answer you asked for
    return f"{answer}\n\n{late}" if late else answer


def _check():
    """No model, no harness: a fake host drives one answered turn and one confirmed-then-refused turn."""
    import os
    os.environ["SAMANTHA_HEADLESS"] = "1"  # on a Mac with Apple's own model the "no coder here" case below would not be one
    sent = iter([json.dumps({"ask": "hello"}), json.dumps({"ask": "delete everything"}), json.dumps({"yes": False})])
    got = []

    def read_line():
        """The next scripted input line, or None once they run out."""
        return next(sent, None)

    def write(obj):
        """Record what would have been sent."""
        got.append(obj)

    def fake_ask(question, log, confirm, chat=()):
        """Stand in for the real answer chain: one plain answer, one that needs a confirm."""
        if "delete" in question:
            log("delete_everything()")
            return "Okay, I will not." if not confirm("delete_everything", ()) else "Deleted."
        return "hi yourself"
    run(read_line, write, fake_ask)
    assert got == [{"answer": "hi yourself"}, {"working": "delete_everything()"},
                   {"confirm": {"name": "delete_everything", "args": []}}, {"answer": "Okay, I will not."}], got
    said = []
    got = _hosted_code("write a program in rust that adds", said.append, {"url": "x", "key": "k"}, lambda *a, **k: {"content": "Here.\n```rust\n```"}, here=lambda: False)
    assert got.startswith("Here.") and "not on this Mac" in got and said, got
    assert _hosted_code("write a program in rust", said.append, here=lambda: True) is None, "her own coder answers"
    import code_cloud
    keep, code_cloud.settings = code_cloud.settings, lambda: None  # no cloud file here: the check never reads one or sends anything
    try:
        got = _hosted_code("write a program in rust", said.append, here=lambda: False)
    finally:
        code_cloud.settings = keep
    assert "can't run my coding model" in got and "in the cloud" in got, got
    assert _hosted_code("what is five plus five", said.append) is None
    from ask_web import OUT_OF_SCOPE

    def hosted(*args, **kwargs):
        """A hosted model that answers with a fenced block."""
        return {"content": "Here.\n```rust\n```"}
    where = {"url": "x", "key": "k"}
    got = _or_cloud("write a program in rust", OUT_OF_SCOPE, said.append, where, hosted)
    assert got.startswith("Here.") and "not on this Mac" in got, got
    assert _or_cloud("write a program in rust", "Hello.", said.append, where, hosted) == "Hello."
    assert _or_cloud("what is five plus five", OUT_OF_SCOPE, said.append, where, hosted) == OUT_OF_SCOPE
    print("chat_pipe ok")


def _warm():
    """Load what the first message would otherwise wait for, while the person is still typing it (about 0.3 s on the Intel
    iMac). No model is loaded, and anything that fails here fails again, with its reason, at the first message."""
    try:
        import ask_web
        import chat, harness, tools_llm, tools_schedule  # noqa: E401, F401
        ask_web._cache_load()
    except Exception:
        pass


if __name__ == "__main__":
    if "--check" in sys.argv:
        _check()
    else:
        import desktop
        import phone_bridge
        desktop.install()
        ask = OneAtATime(_real_ask)
        read_line, write = _stdio()
        _warm()
        run(read_line, write, ask, phone_bridge.Door(ask))
