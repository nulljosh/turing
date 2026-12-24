"""The terminal `samantha code` opens: you type what you want, and watch her read, change and run things in the folder.

It is a plain scrolling terminal, the way Claude Code is. Her words come as she writes them, each thing she does is one
line (Read, Search, Edit, Run), a change is a coloured diff and waits for a key: y yes, n no, a yes to every change this
session. A command waits the same way, and a only covers that same command. Ctrl-C stops her and keeps the session;
Ctrl-D leaves. The engine is app/code_agent.py with a hosted model when ~/.samantha/cloud.json turns one on
(app/code_cloud.py), and otherwise code_cli.Session with her own local coder. The first lines always say which.

    python3 app/code_tui.py [folder] [-p "one request, then leave"] [--yes] [--local]
    python3 app/code_tui.py --check
"""
import itertools
import json
import os
import re
import select
import sys
import threading
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import code_agent  # noqa: E402
import code_cli  # noqa: E402
import code_cloud  # noqa: E402

BLUE, ORANGE, GREEN, RED, DIM, BOLD = "38;5;75", "38;5;208", "38;5;71", "38;5;167", "2", "1"  # the site's blue and orange, bright enough for a dark terminal
SHOW_ROWS = 14  # lines of a program's output shown
DOING = {"list_files": "List", "search": "Search", "read_file": "Read", "edit_file": "Edit", "write_file": "Write", "run": "Run", "again": "Again"}
EFFORTS = ("low", "medium", "high")  # how long the hosted model may think before it writes. Low, because above it
# GLM 5.3 spent a whole answer planning a 60-line program and wrote none of it (measured 2026-12-24)
HELP = """Ask for anything in plain words. She reads, changes and runs things here, and asks before each change or command.
  /undo      put back her last change          /files    the files she can see
  /model     which model answers, or change it (/model quick, /model big, /model local)
  /effort    how hard she thinks: low is quick, high is careful (/effort low, medium or high).
             The word ultrathink in a request is high, just for that one
  /cost      what today has cost               /clear    start the conversation again
  !command   run a program yourself            /exit     leave (or Ctrl-D)
A line ending in \\ goes on to the next. Ctrl-C stops her part way."""
STOPPED = "Stopped. The conversation is kept."


def one_key(got):
    """The answer in what one read of the keyboard gave: the key when exactly one byte came, else nothing, which is a
    no. An arrow key or a paste comes as several bytes at once, and none of them may answer this question or the next."""
    return got.decode("ascii", "replace").lower() if len(got) == 1 else ""


def start_own(show):
    """Start her own server when none is up. ram_guard (inside start_local) decides whether a model may start at all;
    its no is one plain sentence through show, and the session still opens."""
    try:
        import tools_llm
        if not tools_llm.start_local() and tools_llm.REFUSED:
            show(tools_llm.REFUSED[0] + "\n")
    except ImportError:
        pass


class Screen:
    """What she shows and what you answer. out is where it goes; key() reads one answer; color and live (a spinner, single
    keys) are for a real terminal."""

    def __init__(self, out=None, key=None, color=None, yes=False):
        """A screen on out. With yes, every question is answered yes without asking."""
        self.out = out or sys.stdout
        tty = self.out.isatty() and sys.stdin.isatty()
        self.color = tty and not os.environ.get("NO_COLOR") if color is None else color
        self.live, self.key, self.yes = tty and key is None, key or self.read_key, yes
        self.every_write, self.every_run = False, set()
        self.buf, self.code, self.spoke, self.spin = "", False, False, None

    def paint(self, text, *styles):
        """text in these styles, or as it is where colour is off."""
        return f"\033[{';'.join(styles)}m{text}\033[0m" if self.color and styles else text

    def w(self, text):
        """Write, after any spinner has cleared its line."""
        self.rest()
        self.out.write(text)
        self.out.flush()

    def wait(self, label="thinking"):
        """Show that she is working until the next thing is written. Only on a real terminal."""
        self.rest()
        if not self.live:
            return
        stop = threading.Event()

        def turn():
            """Redraw the line a few times a second until told to stop."""
            began = time.time()
            for frame in itertools.cycle("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏"):
                self.out.write(f"\r{self.paint(frame, BLUE)} {self.paint(f'{label} {int(time.time() - began)}s', DIM)}")
                self.out.flush()
                if stop.wait(0.1):
                    break
        thread = threading.Thread(target=turn, daemon=True)
        self.spin = (stop, thread)
        thread.start()

    def rest(self):
        """Stop the spinner and clear its line."""
        if self.spin:
            stop, thread = self.spin
            self.spin = None
            stop.set()
            thread.join()
            self.out.write("\r\033[K")
            self.out.flush()

    def line(self, text):
        """One line of her answer: code in a fence is set apart, **bold** and `code` are drawn, not printed."""
        if text.lstrip().startswith("```"):
            self.code = not self.code
            return
        if not self.spoke and not text.strip():
            return  # no blank lines before her first word
        self.spoke = True
        if self.code:
            return self.w(self.paint("  " + text, BLUE) + "\n")
        text = re.sub(r"^#{1,6} +(.*)$", lambda m: self.paint(m[1], BOLD), text)
        text = re.sub(r"\*\*([^*\n]+)\*\*", lambda m: self.paint(m[1], BOLD), text)
        self.w(re.sub(r"`([^`\n]+)`", lambda m: self.paint(m[1], BLUE), text) + "\n")

    def feed(self, piece):
        """A piece of her answer as it arrives; whole lines are drawn at once."""
        self.buf += piece
        while "\n" in self.buf:
            text, self.buf = self.buf.split("\n", 1)
            self.line(text)

    def done(self):
        """The end of what she was saying: draw what is left."""
        if self.buf:
            self.line(self.buf)
        self.buf, self.code, self.spoke = "", False, False
        self.rest()

    def say(self, text):
        """Something whole to show: a diff in colour, anything else as her words."""
        self.done()
        if text.startswith("--- a/") or text.startswith("--- /dev/null"):
            for row in text.rstrip("\n").split("\n"):
                style = (BOLD,) if row.startswith(("---", "+++")) else (BLUE,) if row.startswith("@@") else (GREEN,) if row.startswith("+") else (RED,) if row.startswith("-") else (DIM,)
                self.w("  " + self.paint(row, *style) + "\n")
        else:
            self.feed(text + "\n")
            self.done()

    def note(self, name, detail):
        """One line for one thing she does."""
        self.done()
        if name == "output":  # what a program printed: its exit code, then the last lines of it
            head, _, body = detail.partition("\n")
            rows = body.rstrip("\n").split("\n") if body.strip() else []
            rows = ([f"({len(rows) - SHOW_ROWS} lines above)"] if len(rows) > SHOW_ROWS else []) + rows[-SHOW_ROWS:]
            return self.w("".join(self.paint("  " + row[:300], DIM) + "\n" for row in rows + [head]))
        self.w(f"{self.paint('●', BLUE)} {self.paint(DOING.get(name, name), BOLD)} {detail}\n")

    def read_key(self):
        """One key from the keyboard, or a whole line where there is no terminal."""
        if not self.live:
            return (sys.stdin.readline() or "n").strip().lower()[:1]
        import termios
        import tty
        fd = sys.stdin.fileno()
        before = termios.tcgetattr(fd)
        try:
            tty.setcbreak(fd)
            return one_key(os.read(fd, 32))  # straight from the terminal: nothing is left in a buffer for the next question
        finally:
            termios.tcflush(fd, termios.TCIFLUSH)   # the rest of a long paste answers nothing either
            termios.tcsetattr(fd, termios.TCSADRAIN, before)

    def confirm(self, question):
        """Her question, answered by a key. a is yes from now on: to every change, or to this one command."""
        self.done()
        run = question[5:-1] if question.startswith("Run: ") else None
        write = question.startswith("Write ")
        if self.yes or (write and self.every_write) or (run in self.every_run):
            return True
        more = "  a yes to every change this session" if write else "  a always for this command" if run else ""
        self.w(f"  {self.paint(question, ORANGE)}  {self.paint('y yes  n no' + more, DIM)} ")
        key = self.key()
        self.w({"y": "yes", "a": "always"}.get(key, "no") + "\n")
        if key == "a" and write:
            self.every_write = True
        elif key == "a" and run:
            self.every_run.add(run)
        return key == "y" or (key == "a" and bool(more))


def local_post(screen):
    """How the local engine reaches her own model: the same request code_cli sends, with the screen showing the wait."""
    def post(body):
        """Send one request and give back her reply."""
        screen.wait()
        try:
            req = urllib.request.Request(code_cli.LLM_URL, body, {"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=600) as r:
                return json.load(r)["choices"][0]["message"]["content"] or ""
        finally:
            screen.rest()
    return post


class Desk:
    """The session behind the screen: which engine answers, and the commands that start with a slash."""

    def __init__(self, root, screen, local=False, where=None, chat=None, start=None):
        """Open root. The hosted model when the cloud is on (where) and local was not asked for; else her own. start
        brings up her own server when /model local asks for it."""
        self.root, self.screen, self.model, self.chat, self.start = root, screen, "big", chat or code_cloud.chat, start or start_own
        self.where, self.effort, self.ultra = None if local else where, EFFORTS[0], False
        self.open()

    def open(self):
        """Start the engine afresh: a new conversation."""
        s = self.screen
        if self.where:
            self.engine = code_agent.Agent(self.root, s.confirm, s.say, self.ask_cloud, s.note)
            self.session = self.engine.session
        else:
            self.engine = self.session = code_cli.Session(self.root, s.confirm, s.say, local_post(s))

    def ask_cloud(self, messages, tools, effort=None):
        """One turn from the hosted model, her words drawn as they come. effort is the engine's own ask, over yours: it
        wants low after a turn that was all thinking. The word ultrathink in a request is high for that request."""
        self.screen.wait("ultrathinking" if self.ultra and not effort else "thinking")
        effort = effort or ("high" if self.ultra else self.effort)
        try:
            return self.chat(self.where, self.model, messages, tools, self.screen.feed, lambda piece: None, effort=effort)
        finally:
            self.screen.done()

    def who(self):
        """Who is answering, in a line that never lets a hosted model pass for hers."""
        if self.where:
            return (f"{code_cloud.NAMES[self.model]} on Cloudflare: a hosted model, not her own. What you type, this folder's path and file names, "
                    "the files she reads and the output of commands she runs go to it.")
        return f"Her own model, on this computer ({code_cli.MODEL}). Nothing leaves it."

    def cost(self):
        """Today's spending as the Worker counts it, and this conversation's tokens."""
        if not self.where:
            return "Her own model costs nothing."
        used = code_cloud.spent(self.where)
        u = self.engine.usage
        return (f"today ${used[0]:.2f} of ${used[1]:.0f}, " if used else "") + f"this conversation {u['prompt_tokens'] / 1000:.1f}k tokens in, {u['completion_tokens'] / 1000:.1f}k out"

    def command(self, line):
        """A line that starts with / or !. Returns "exit" to leave. Ctrl-C part way is a line on the screen, like in ask."""
        try:
            return self.obey(line)
        except KeyboardInterrupt:
            self.screen.done()
            self.screen.w("\n" + self.screen.paint(STOPPED, DIM) + "\n")

    def obey(self, line):
        """Do what the line asks."""
        s, word, _, rest = self.screen, *line.partition(" ")
        if word in ("/exit", "/quit"):
            return "exit"
        if line.startswith("!"):
            s.say(self.session.run(line[1:].strip()))
        elif word == "/help":
            s.w(HELP + "\n")
        elif word == "/undo":
            s.w(self.session.undo_last() + "\n")
        elif word == "/files":
            s.w(("\n".join(code_cli.list_files(self.root)) or "(empty)") + "\n")
        elif word == "/clear":
            self.open()
            s.w("A new conversation.\n")
        elif word == "/cost":
            s.w(self.cost() + "\n")
        elif word == "/effort":
            if not self.where:
                s.w("Her own model always works the same way. /effort is for the hosted ones.\n")
            elif rest.strip() in EFFORTS:
                self.effort = rest.strip()
                s.w(f"Effort: {self.effort}.\n")
            else:
                s.w(f"Effort: {self.effort}. Pick one of {', '.join(EFFORTS)}.\n")
        elif word == "/model":
            cloud = code_cloud.settings()
            if rest.strip() in code_cloud.NAMES and (self.where or cloud):
                fresh, self.where, self.model = not self.where, self.where or cloud, rest.strip()
                if fresh:
                    self.open()
            elif rest.strip() == "local" and self.where:
                self.where = None
                self.start(s.w)
                self.open()
            elif rest.strip():
                s.w("big, quick or local. The hosted ones need ~/.samantha/cloud.json (app/code_cloud.py --setup).\n")
            s.w(self.who() + "\n")
        else:
            s.w("No such command. /help lists them.\n")

    def ask(self, request):
        """One request, start to finish. A stop or a model that does not answer is a line on the screen, never a crash."""
        s, self.ultra = self.screen, bool(re.search(r"\bultrathink\b", request, re.I))
        try:
            s.wait()
            self.engine.ask(request)
            s.done()
            if self.where:
                s.w(self.paint_cost() + "\n")
        except KeyboardInterrupt:
            s.done()
            s.w(s.paint(STOPPED, DIM) + "\n")
        except code_cloud.CloudError as e:
            s.done()
            s.w(s.paint(str(e), ORANGE) + "\n")

    def once(self, request):
        """One request and no more (-p). Who answers is on the screen before anything is sent."""
        self.screen.w(self.who() + "\n")
        self.ask(request)

    def paint_cost(self):
        """The dim line under a finished turn."""
        return self.screen.paint(f"{code_cloud.NAMES[self.model]}, {self.cost()}", DIM)


def read_request(prompt):
    """What was typed, or None at Ctrl-D. A line ending in a backslash goes on, and a pasted block comes as one request."""
    lines = []
    while True:
        try:
            got = input(prompt if not lines else "  ")
        except EOFError:
            return None if not lines else "\n".join(lines)
        more = got.endswith("\\")
        lines.append(got[:-1] if more else got)
        try:
            pasted = bool(select.select([sys.stdin], [], [], 0.03)[0])
        except (OSError, ValueError):
            pasted = False
        if not more and not pasted:
            return "\n".join(lines).strip()


def main(argv=None):
    """Open the terminal in a folder, or answer one request with -p."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if "--check" in argv:
        return check()
    once = argv.pop(argv.index("-p") + 1) if "-p" in argv and argv.index("-p") + 1 < len(argv) else None
    flags = {a for a in argv if a.startswith("-")}
    folder = next((a for a in argv if not a.startswith("-")), ".")
    root, home = os.path.realpath(os.path.expanduser(folder)), os.path.realpath(os.path.expanduser("~"))
    if not os.path.isdir(root) or root == home or not root.startswith(home + os.sep):
        print("Open a project folder inside your home folder (not your home folder itself).")
        return 1
    screen = Screen(yes="--yes" in flags)
    where = None if "--local" in flags else code_cloud.settings()
    if not where:
        start_own(screen.w)
    desk = Desk(root, screen, where=where)
    if once is not None:
        desk.once(once)
        return 0
    try:
        import readline
        history = os.path.join(home, ".samantha", "code_history")
        os.makedirs(os.path.dirname(history), exist_ok=True)
        if os.path.exists(history):
            readline.read_history_file(history)
    except (ImportError, OSError):
        readline = None
    version = ""
    try:
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION")) as f:
            version = " " + f.read().strip()
    except OSError:
        pass
    bar = screen.paint("▌", BLUE)
    screen.w(f"\n{bar} {screen.paint('Samantha code', BOLD)}{screen.paint(version, DIM)}\n{bar} {root.replace(home, '~', 1)}, {len(desk.session.files)} files\n"
             f"{bar} {desk.who()}\n{bar} {screen.paint('/help for commands. Ctrl-C stops her, Ctrl-D leaves.', DIM)}\n")
    prompt = "\n\001\033[38;5;208m\002>\001\033[0m\002 " if screen.color else "\n> "
    while True:
        try:
            line = read_request(prompt)
        except KeyboardInterrupt:
            print()
            continue
        if line is None or (line.startswith(("/", "!")) and desk.command(line) == "exit"):
            break
        if line and not line.startswith(("/", "!")):
            desk.ask(line)
    if readline:
        try:
            readline.write_history_file(history)
        except OSError:
            pass
    print()
    return 0


def check():
    """The screen and the desk with a scripted model and scripted keys: no terminal, no network."""
    import io
    import shutil
    import tempfile
    root, keep = tempfile.mkdtemp(dir=os.path.expanduser("~"), prefix="tui-check-"), code_cloud.spent
    try:
        with open(os.path.join(root, "app.py"), "w") as f:
            f.write("print('hi')\n")
        out, keys = io.StringIO(), iter("yan")
        screen = Screen(out, key=lambda: next(keys), color=False)
        script = iter([{"content": "", "tool_calls": [{"id": "1", "name": "edit_file", "arguments": json.dumps({"path": "app.py", "old": "hi", "new": "hello"})},
                                                    {"id": "2", "name": "run", "arguments": json.dumps({"command": "python3 app.py"})},
                                                    {"id": "3", "name": "run", "arguments": json.dumps({"command": "python3 app.py"})},
                                                    {"id": "4", "name": "run", "arguments": json.dumps({"command": "python3 -V"})}]},
                       {"content": "unused", "usage": {"prompt_tokens": 1200, "completion_tokens": 30}}])

        def chat(where, model, messages, tools, on_text, on_think, effort=None):
            """The scripted model: its last answer arrives in pieces, the way a stream does."""
            reply = next(script)
            if not reply.get("tool_calls"):
                for piece in ("Now it says **hel", "lo**.\n```python\nprint('hello')\n", "```\nRun `app.py`."):
                    on_text(piece)
            return reply
        started = []
        desk = Desk(root, screen, where={"url": "https://x.example", "key": "k"}, chat=chat, start=lambda show: started.append(1) or show("No room for a model.\n"))
        keep, code_cloud.spent = code_cloud.spent, lambda where: (0.25, 3.0)  # for the whole check: nothing here asks the network
        desk.ask("say hello")
        shown = out.getvalue()
        assert "● Edit app.py" in shown and "  -print('hi')" in shown and "  +print('hello')" in shown, shown
        assert "Write app.py?  y yes  n no  a yes to every change this session yes" in shown, shown
        assert shown.count("Run: python3 app.py?") == 1 and "a always for this command always" in shown and "Run: python3 -V?" in shown and shown.count("command no\n") == 1, shown
        assert "  hello\n  exit 0\n" in shown and "Now it says hello.\n  print('hello')\nRun app.py.\n" in shown and "```" not in shown, shown
        assert "GLM 5.3, today $0.25 of $3, this conversation 1.2k tokens in, 0.0k out" in shown, shown
        assert open(os.path.join(root, "app.py")).read() == "print('hello')\n"
        assert desk.command("/undo") is None and open(os.path.join(root, "app.py")).read() == "print('hi')\n"
        assert desk.command("/exit") == "exit" and "not her own" in desk.who() and desk.command("/nope") is None
        asked = []
        desk.chat = lambda where, model, messages, tools, on_text, on_think, effort=None: asked.append(effort) or {"content": "ok"}
        desk.ask("one")
        desk.command("/effort high")
        desk.ask("two")
        desk.command("/effort silly")
        desk.command("/effort low")
        desk.ask("Ultrathink: three")
        desk.ask("four")
        desk.ask_cloud([], [], effort="low")
        assert asked == ["low", "high", "high", "low", "low"] and "Effort: high.\n" in out.getvalue() and "Pick one of low, medium, high." in out.getvalue(), asked
        # an ending the engine says itself (out of room, out of steps) is on the screen, not only returned
        desk.chat = lambda where, model, messages, tools, on_text, on_think, effort=None: {"content": ""}
        desk.ask("nothing comes")
        assert "(She ran out of room before she answered. Ask for a smaller piece first.)\n" in out.getvalue(), out.getvalue()
        # Ctrl-C in a !command, at its question or in /cost is the Stopped line, and the session goes on

        def stop(*a):
            """Ctrl-C."""
            raise KeyboardInterrupt
        screen.key, code_cloud.spent = stop, stop
        assert desk.command("!python3 -V") is None and desk.command("/cost") is None and out.getvalue().count(STOPPED) == 2, out.getvalue()
        assert desk.command("/files") is None and out.getvalue().endswith("app.py\n")
        # one key is one byte: an arrow key or a paste answers nothing, so it is a no and never an always
        assert [one_key(b) for b in (b"Y", b"a", b"\x1b[A", b"yes", b"", b"\xc3")] == ["y", "a", "", "", "", "\ufffd"]
        # the hosted line says everything that leaves the computer
        assert all(w in desk.who() for w in ("What you type", "path and file names", "files she reads", "output of commands she runs"))
        # /model local brings up her own server the way opening without the cloud does, and shows a refusal
        desk.command("/model local")
        assert "Her own model" in desk.who() and isinstance(desk.engine, code_cli.Session) and started == [1] and "No room for a model.\n" in out.getvalue()
        # with -p the line that names the hosted model is on the screen before anything is sent
        out3, before = io.StringIO(), []
        first = Desk(root, Screen(out3, key=lambda: "n", color=False), where={"url": "https://x.example", "key": "k"},
                     chat=lambda where, model, messages, tools, on_text, on_think, effort=None: before.append(out3.getvalue()) or {"content": "ok"})
        code_cloud.spent = lambda where: None
        first.once("hello")
        assert before == [first.who() + "\n"] and "GLM 5.3 on Cloudflare" in before[0], before

        def fails(where, model, messages, tools, on_text, on_think, effort=None):
            """A model that is out for the day."""
            raise code_cloud.CloudError("Today's $3 is spent.")
        out2 = io.StringIO()
        Desk(root, Screen(out2, key=lambda: "n", color=False), where={"url": "https://x.example", "key": "k"}, chat=fails).ask("hello")
        assert out2.getvalue() == "Today's $3 is spent.\n", out2.getvalue()
        loud = Screen(io.StringIO(), key=lambda: "y", color=True)
        loud.say("--- a/x\n+++ b/x\n@@ -1 +1 @@\n-a\n+b\n")
        assert f"\033[{GREEN}m+b\033[0m" in loud.out.getvalue() and f"\033[{RED}m-a\033[0m" in loud.out.getvalue()
        assert Screen(io.StringIO(), key=lambda: "n", yes=True).confirm("Run: rm x?") is True
        assert main([os.path.expanduser("~")]) == 1
    finally:
        code_cloud.spent = keep
        shutil.rmtree(root, ignore_errors=True)
    print("code_tui ok")


if __name__ == "__main__":
    sys.exit(main())
