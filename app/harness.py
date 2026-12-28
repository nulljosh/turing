#!/usr/bin/env python3
"""Samantha's harness: one conversation around her hands.

Three jobs the bare tools cannot do. It remembers: every turn's command, tool calls and
result are kept, so "what did you just do" is answered from the record and a multi-step
ask starts with what already happened. It shows its work: every tool call prints as it is
found, before anything runs. And it asks first: anything in tools.WRITES (a note, a
reminder, a file on the Desktop, a Shortcut, the clipboard) waits for a yes.

Subagents: "spawn agents: check the weather; what's on my calendar" hands each task to its own fresh harness
process with no history. They look things up and read, never write (every confirm is a no), up to three at once,
and the answers come back in the order asked.

Run: python3 app/harness.py        (a chat in the terminal: commands through her hands, questions through chat.py)
"""
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor

import about_her
import feedback
import followup
import langs

import tools
import tools_more
import tools_util
import untrusted
import urgent

_RECALL = re.compile(r"^(?:what did you (?:just )?do|what have you done|show (?:me )?(?:the )?(?:tool )?(?:log|history)|history)$", re.I)

# "read it", "what does that page say", "open it": the page she last opened or searched
_READ_IT = re.compile(r"^(?:read|summari[sz]e|what does|what's on|what is on) (?:it|that|this|that page|this page|the page|that site|that link)(?: say| for me| to me)?$", re.I)
_OPEN_IT = re.compile(r"^(?:open|show|pull up|go to|go back to) (?:it|that|that page|that site|that link|there)(?: again)?$|^go there$", re.I)
# "spawn agents: A; B", "fan out subagents to A; B", "in parallel: A; B"
_SPAWN = re.compile(r"^(?:(?:spawn|send out|fan out|split into)(?: \w+)? (?:sub)?agents?(?: to)?|in parallel)[:,]?\s+(.+)$", re.I | re.S)
_PAGE_CALL = re.compile(r"^\[(open_url|web_search|read_page)\((.+)\)\]$")


class Session:
    """One conversation. confirm(name, args) -> bool decides writes; log(line) shows the tool log."""

    def __init__(self, confirm=None, log=print):
        """A conversation. confirm decides writes (no by default), log shows the tool log."""
        self.confirm, self.log, self.history = confirm or (lambda name, args: False), log, []

    def ask(self, query, or_none=False):
        """Answer one command. Returns the reply and records the turn. With or_none, a sentence that is not a command
        returns None and is not recorded, so a chat can hand it to the question chain."""
        q = query.strip()
        if not q:
            return None if or_none else "Say something, or tell me what to do."
        said = urgent.reply(q)  # someone may be in danger: before any rating, rule or tool sees the words
        if said:
            self.record(q, said)
            return said
        said = about_her.reply(q)  # "can you see my screen all the time" is about her, not a job for her hands
        if said:
            self.record(q, said)
            return said
        spoken = None if tools.plan(q) else langs.english(q)  # Spanish, French, German, Portuguese, Italian: the same command, the same road
        if spoken:
            result = self.ask(spoken[0], or_none)
            return result and langs.reply(result, spoken[1])
        bare = tools._bare(q)
        # a rating verdict is caught here, before anything below ever sees the sentence, so "good" or "wrong"
        # never route to a tool, and answering a real command never eats the last one's rating
        if feedback.is_summary(bare):
            return feedback.feedback_summary()
        verdict = feedback.match(bare)
        if verdict:
            return self.rate(*verdict)
        if _RECALL.match(bare):
            return self.recall()
        done = tools_more.before(self, bare)
        if done is not None:
            return done
        spawned = _SPAWN.match(q)
        if spawned:
            tasks = [t.strip() for t in re.split(r";|\n", spawned.group(1)) if t.strip()]
            result = spawn(tasks, log=self.log)
            self.history.append({"q": q, "calls": [f"[subagent({t})]" for t in tasks], "result": result})
            return result
        if followup.is_again(bare) and not self.history:
            return "Nothing to do again yet."
        pointer = self.point_back(bare)
        if pointer:
            q = pointer
        else:
            # a general follow-up ("do that again", "again for X", "open it"): rewritten into the explicit
            # thing it means, then routed exactly like anything typed outright, so a write still waits for a
            # yes. Only ever built from her own past queries and calls, never from a result she read (followup.py).
            resolved = followup.resolve(bare, self.history)
            if resolved:
                q = resolved
        calls = []

        def log(line):
            """Record a tool call in this turn and show it."""
            calls.append(line.strip())
            self.log(line)

        # a multi-step ask starts knowing what was just done. Past results can carry text from something she
        # read, not the user, so they ride along fenced as data, never as new instructions to act on.
        earlier = "".join(f"Earlier: {h['q']} -> {h['result'][:120]}\n" for h in self.history[-3:])
        context = untrusted.fence(earlier) if earlier else ""
        # what she was told to remember about this ask rides along with a multi-step task, never over MCP
        context += "".join(f"Remembered: {f}\n" for f in tools_util.recall_lines(q))
        try:
            result = tools.do((context + q) if context and tools._MULTISTEP.search(tools._bare(q)) and not tools_more.WHOLE.match(tools._bare(q)) else q, log=log, confirm=self.confirm)
        except Exception as e:
            # one tool breaking (a missing command, a hung app) is a reply, never the end of the conversation
            result = failed(calls, e)
            feedback.note_miss(q, f"broke: {type(e).__name__}: {e}")
        if result is None and or_none:
            # every real chat (app pipe, terminal, voice) asks with or_none, so a command she took for one and could
            # not do comes back here as None, not "". Note it before chat answers, or the misses file stays empty.
            # ponytail: is_action's verb list is the ceiling; "set my wallpaper" still slips through as a question.
            if tools.is_action(q):
                feedback.note_miss(q, "unknown")
            return None
        if not result:
            feedback.note_miss(q, "unknown")
        else:
            tools_more.after(q, result)
        result = result or "That is not a command I know. Ask me a question, or tell me to do something."
        self.history.append({"q": q, "calls": calls, "result": result})
        return result

    def rate(self, rating, correction):
        """Log a rating for the last turn, whatever kind it was: a tool call or a generated answer (chat.py's
        record() below fills that half in). Nothing to rate yet is an honest answer, not a crash."""
        if not self.history:
            return "Nothing to rate yet."
        last = self.history[-1]
        tool, args = feedback.parse_calls(last["calls"])
        return feedback.record(last["q"], tool, args, last["result"], rating, correction)

    def record(self, q, result):
        """Note a turn that happened outside tools.do (a generated answer from chat.py's own head), so a rating
        right after it still has something to rate."""
        self.history.append({"q": q, "calls": [], "result": result})

    def last_page(self):
        """The address of the page she last opened, searched or read in this conversation, or None."""
        for h in reversed(self.history):
            for call in reversed(h["calls"]):
                m = _PAGE_CALL.match(call)
                if m and m.group(1) == "web_search":
                    return tools.search_url(m.group(2))
                if m and tools._url(m.group(2)):
                    return tools._url(m.group(2))
        return None

    def point_back(self, bare):
        """ "read it" or "open that" as the command it points at, or None when it points at nothing."""
        page = (_READ_IT.match(bare) or _OPEN_IT.match(bare)) and self.last_page()
        if not page:
            return None
        return f"read {page}" if _READ_IT.match(bare) else f"go to {page}"

    def recall(self):
        """What was done so far, from the record, no model involved."""
        if not self.history:
            return "Nothing yet."
        return "\n".join(f"{h['q']}: " + (", ".join(h["calls"]) or "answered directly") for h in self.history[-5:])


def failed(calls, e):
    """Say plainly which tool broke and why, instead of claiming it worked or crashing."""
    what = calls[-1].strip("[] ") if calls else "that"
    if isinstance(e, FileNotFoundError):
        why = f"{e.filename or 'a command it needs'} is not on this machine"
    elif isinstance(e, subprocess.TimeoutExpired):
        why = f"it took longer than {e.timeout:g} seconds"
    else:
        why = str(e) or type(e).__name__
    return f"I tried {what}, but it did not work: {why}."


def spawn(tasks, log=print, run=None):
    """Each task to its own subagent and the answers back in order. A subagent is a fresh process (python3 app/harness.py
    --sub), so no history, no shared state and a crash stays its own. run(task) -> answer replaces the process in tests."""
    def one(task):
        """One subagent, start to finish."""
        log(f"  [subagent({task})]")
        if run:
            return run(task)
        try:
            r = subprocess.run([sys.executable, __file__, "--sub"], input=task, capture_output=True, text=True, timeout=600)
        except subprocess.TimeoutExpired:
            return "It took longer than ten minutes, so I stopped it."
        return r.stdout.strip() or f"It broke: {r.stderr.strip()[-300:] or 'no answer'}"
    # ponytail: three at once, each loads her models on its own; a shared worker pool if startup cost starts to hurt
    with ThreadPoolExecutor(3) as pool:
        return "\n\n".join(f"{t}:\n{a}" for t, a in zip(tasks, pool.map(one, tasks)))


def _sub():
    """Subagent mode: one task on stdin, the answer on stdout, the tool log on stderr. It never writes."""
    import chat_pipe
    print(chat_pipe._real_ask(sys.stdin.read().strip(), lambda line: print(line, file=sys.stderr), lambda n, a: False))


def confirm_note(name):
    """What a confirm must say besides the call itself: the price of a paid render (restyle, keep_look), what an undo would
    put back, else ""."""
    import tools_character
    import tools_undo
    if name == "undo_last":
        return tools_undo.about()
    return tools_character.CONFIRM_NOTES.get(name, "")


def confirm_line(name, args):
    """The question every confirm asks: the call, plus its price when it costs money."""
    note = confirm_note(name)
    return f"Run {name}({', '.join(args)})?" + (f" {note}" if note else "")


def _ask_yes(name, args):
    """Ask on the terminal whether to run a tool that writes or sends."""
    return input(f"  {confirm_line(name, args)} [y/N] ").strip().lower() in ("y", "yes")


def main():
    """A chat in the terminal: chat.py's loop, which runs commands through this harness and answers the rest."""
    import chat
    chat.chat()


if __name__ == "__main__":
    import desktop
    desktop.install()
    try:
        _sub() if "--sub" in sys.argv else main()
    except (EOFError, KeyboardInterrupt):
        print()
