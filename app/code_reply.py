"""Reading her replies: the whole-file edits, READ and RUN lines in what `samantha code` (app/code_cli.py) gets back.

Her own form is a `--- path` line, the whole file, then `---`. A small model often writes markdown instead (a fenced
block with its file named nearby) or puts commands in a shell fence, so those are read too. Pure text in, lists out:
nothing here touches a file or runs anything.
"""
import json
import os
import re


BLOCK = re.compile(r"^---[ \t]*(?:([^\s-][^\n]*)|\n([\w./-]+\.\w{1,6}|Makefile|Dockerfile)[ \t]*)\n(.*?)(?:\n---[ \t]*$|\n*\Z)", re.M | re.S)
# (a reply that ends inside a block, its closing --- never written, still writes the file: Qwen3-4B, 2026-12-09)
# a small model often writes markdown instead: a fenced block, its file named on the line above it ("### cart.py",
# "1. **Create the `todo.py` file:**") or in the fence's info string ("```python todo.py")
FENCE = re.compile(r"^(?P<indent>[ \t]{0,4})```(?P<info>[^\n]*)\n(?P<body>.*?)\n(?P=indent)```[ \t]*$", re.M | re.S)
# (a fence may be indented under a list item, "1. **Create `todo.py`:**" then "   ```python": run 9, 2026-12-09)
NAME = re.compile(r"(?<![\w/.-])([\w/-][\w./-]*\.(?:py|js|mjs|ts|tsx|jsx|json|html|css|md|txt|sh|go|rs|c|h|cpp|java|rb|toml|yml|yaml|swift|sql|csv))(?![\w])")
SHELL = {"bash", "sh", "shell", "console", "zsh", "text", "plaintext", "output", "terminal", "diff"}
FIRST_LINE = re.compile(r"\s*(?://|#|/\*|<!--)[ \t]*(?:file(?:name)?:[ \t]*)?`?([\w./-]+\.\w{1,6})`?(?=[ \t]*(?:$|[:,\u2014\u2013(*-]))", re.M | re.I)  # a comment that starts with a file's name
LANG_EXT = {"python": ".py", "py": ".py", "javascript": ".js", "js": ".js", "typescript": ".ts", "ts": ".ts", "html": ".html",
            "css": ".css", "json": ".json", "go": ".go", "rust": ".rs", "c": ".c", "cpp": ".cpp", "java": ".java", "ruby": ".rb",
            "swift": ".swift", "yaml": ".yml", "toml": ".toml", "sql": ".sql", "markdown": ".md"}


# A model trained for tool calling writes its own tags even with no tools declared: <tool_call><function=RUN>
# <parameter=command>..., or <invoke name="RUN"><parameter name="command">...
TAGGED = re.compile(r"<(tool_call|function_calls?)>(.*?)(?:</\1>|\Z)", re.S)
CALL = re.compile(r'<(?:function=|invoke name=")(\w+)"?>(.*?)(?:</(?:function|invoke)>|\Z)', re.S)
ARG = re.compile(r'<(?:parameter=|parameter name=")(\w+)"?>\n?(.*?)\n?</parameter>', re.S)


def plain(reply):
    """Her reply with each tagged tool call turned into the terminal's own form: a RUN line, a READ line or a --- block.
    On her new base 10 of 33 app bench jobs opened with these tags and nothing ran (2026-12-26). Tags inside a file
    she is writing or a fence are text, and stay. A command of more than one line stays too: cut to its first line,
    a heredoc would empty the file. ponytail: two tag styles; add one when a transcript shows it."""
    reply = re.sub(r"^--- path/to/file[ \t]*\n+(?=--- \S)", "", reply, flags=re.M)  # the prompt's example said back above the real one
    inside = [m.span() for rx in (BLOCK, FENCE) for m in rx.finditer(reply)]

    def line(call):
        """One call in the terminal's form, or as written when it is none of the three."""
        name, args = call.group(1).lower(), dict(ARG.findall(call.group(2)))
        path, command = args.get("path", "").strip(), args.get("command", "").strip()
        if name in ("run", "run_command") and command and "\n" not in command:
            return f"RUN {command}"
        if name in ("read", "read_file") and path:
            return f"READ {path}"
        if name in ("write", "write_file") and path and "content" in args:
            return f"--- {path}\n{args['content']}\n---"
        return call.group(0)

    def swap(m):
        """A tagged block, as lines."""
        if any(a <= m.start() < b for a, b in inside) or not CALL.search(m.group(2)):
            return m.group(0)
        return "\n".join(line(c) for c in CALL.finditer(m.group(2)))

    return TAGGED.sub(swap, reply)


def split_tail(body):
    """(content, [READ/RUN lines]) for a block whose last lines are actions she forgot to put after its closing ---."""
    lines = body.rstrip("\n").split("\n")
    tail = []
    while lines and re.match(r"^[ \t>*-]*(?:READ|RUN):?[ \t]+\S", lines[-1]):
        tail.insert(0, lines.pop())
    while lines and not lines[-1].strip():
        lines.pop()
    return ("\n".join(lines), tail) if tail else (body, [])


def block(m):
    """(path, content, trailing actions) of one --- block. A Dockerfile's RUN lines are its own content."""
    path = tidy_path(m.group(1) or m.group(2))
    body, after = fence_closed(m.group(3), path)
    body = unfence(body)
    if os.path.basename(path).lower().startswith(("dockerfile", "containerfile")):
        return path, body, []
    content, tail = split_tail(body)
    return path, content, tail + after


def fence_closed(body, path=""):
    """(code, [READ/RUN lines after it]) for a block opened inside a fence: "```python", "--- stats.py", the file,
    "```", then prose and no closing ---. The first bare ``` with no ``` opening it in the block ends the file; what
    follows is her prose (fix_median, run 14, wrote "Now, let's fix the file..." into stats.py as line 13).
    A block whose first line is "```python" ends at its bare ``` too, or "Now let me test it" lands in todo.py (app_todo,
    2026-12-31). Markdown keeps its fences."""
    lines = body.split("\n")
    if lines[0].lstrip().startswith("```") and not path.lower().endswith((".md", ".markdown")):
        lines = lines[1:]
    for i, line in enumerate(lines):
        if line.strip().startswith("```") and line.strip() != "```":
            return body, []  # the block opens a fence of its own: unfence() deals with it
        if line.strip() == "```":
            acts = [re.sub(r":\s*exit \d+\s*$", "", x.strip()) for x in lines[i + 1:]
                    if re.match(r"^[ \t>*-]*(?:READ|RUN):?[ \t]+\S", x)]
            return "\n".join(lines[:i]), acts
    return body, []


def tidy_path(raw):
    """A path as the model wrote it, without the backticks, stars, quotes or a/ b/ diff prefixes around it."""
    path = raw.strip().strip("`*'\":").strip()
    return path[2:] if path[:2] in ("a/", "b/") and "/" in path[2:] + "/" else path


def fence_body(m):
    """A FENCE match's code, with the fence's own indent taken off every line that has it."""
    indent = m.group("indent")
    if not indent:
        return m.group("body")
    return "\n".join(line[len(indent):] if line.startswith(indent) else line.lstrip(" \t")
                     for line in m.group("body").split("\n"))


def unfence(body):
    """A block's content without a ```lang ... ``` fence wrapped around it, or half of one: an opening fence line at the
    top or a lone ``` at the bottom is never code (a stray ``` wrote line 26 of sortlines.py, run 11)."""
    lines, cut = body.split("\n"), False
    if lines and lines[0].lstrip().startswith("```"):
        lines, cut = lines[1:], True
    tail = len(lines)
    while tail and not lines[tail - 1].strip():
        tail -= 1
    if tail and lines[tail - 1].strip() == "```":
        lines, cut = lines[:tail - 1], True
    return "\n".join(lines) if cut else body


def fenced_edits(text, hint=None):
    """[(path, content, span)] from markdown fences that name their file: in the fence's info string, or exactly one
    file name on the line just above it. A shell or output fence, or one whose language does not fit the name, is
    never a write. With no named fence at all, the longest code fence is a write to hint, if given."""
    found, code = [], []
    for m in FENCE.finditer(text):
        lang = (m.group("info").split() or [""])[0].lower()
        if lang in SHELL:
            continue
        code.append(m)
        above = text[:m.start()].rstrip("\n").rsplit("\n", 1)[-1]
        names = set(NAME.findall(m.group("info"))) or set(NAME.findall(above))
        if len(names) != 1:
            continue
        path = tidy_path(names.pop())
        if lang in LANG_EXT and not path.endswith(LANG_EXT[lang]) and not (lang == "yaml" and path.endswith(".yaml")):
            continue
        if lang not in LANG_EXT and (ran_above(above, path) or not parses(path, fence_body(m))):
            continue  # "`python3 app.py` now prints:" over a bare fence is its output, never app.py
        found.append((path, fence_body(m), m.span()))
    if not found:  # no name beside the fence, but the code opens with its own: "// draw.js: a red train" (half her demos, 2026-12-31)
        for m in code:
            first = FIRST_LINE.match(fence_body(m))
            lang = (m.group("info").split() or [""])[0].lower()
            if first and NAME.fullmatch(first.group(1)) and first.group(1).endswith(LANG_EXT.get(lang, "")) and parses(first.group(1), fence_body(m)):
                found.append((tidy_path(first.group(1)), fence_body(m), m.span()))
    if not found and hint and code:  # "write todo.py" and a reply of fences with no names: the longest is the program
        big = max(code, key=lambda m: len(m.group("body")))
        if (big.group("info").split() or [""])[0].lower() in LANG_EXT or parses(hint, fence_body(big)):
            found.append((hint, fence_body(big), big.span()))
    return found


def ran_above(line, path):
    """Whether the line above a fence names path as a program run, not a file shown: "`python3 app.py` prints"."""
    return bool(re.search(r"(?:python3?|node|ruby|sh|bash|RUN)\s+(?:-\S+\s+)*" + re.escape(path) + r"\b", line))


def parses(path, body):
    """Whether body can be path's whole content: Python that compiles and JSON that loads. Other kinds pass. A bare
    fence of output ("mean 13.0 spread 7") once replaced app.py (harder_rename, run 14)."""
    try:
        if path.endswith(".py"):
            compile(body, path, "exec")
        elif path.endswith(".json"):
            json.loads(body)
    except (SyntaxError, ValueError):
        return False
    return True


def edits_in(text, hint=None):
    """[(path, content)] from the --- path ... --- blocks of a reply; when it has none, from fences that name a file
    (or, for a reply with one code fence and no name, hint: the one file the request names)."""
    edits = [e for e in (block(m)[:2] for m in BLOCK.finditer(text)) if e[0] != "path/to/file"]  # the prompt's example, said back
    return edits or [(path, body) for path, body, _ in fenced_edits(text, hint)]


def without_edits(text, hint=None):
    """The reply with every edit block (or, when there are none, every fence taken as a write) taken out."""
    if BLOCK.search(text):
        return BLOCK.sub("", text)
    for _, _, (a, b) in reversed(fenced_edits(text, hint)):
        text = text[:a] + text[b:]
    return text


def actions_in(text, hint=None):
    """(reads, runs) asked for on READ and RUN lines, outside any edit block."""
    tails = [line for m in BLOCK.finditer(text) for line in block(m)[2]]
    bare = without_edits(text, hint) + "\n" + "\n".join(tails)
    reads = [tidy_path(r) for r in re.findall(r"^[ \t>*-]*READ:?[ \t]+(\S+)[ \t]*$", bare, re.M)]
    runs = [r.strip().strip("`").strip() for r in re.findall(r"^[ \t>*-]*RUN:?[ \t]+(.+?)[ \t]*$", bare, re.M)]
    # "RUN node test.js: exit 1" is a result line she echoed back: the command is the part before the colon
    runs = [re.sub(r":\s*(?:exit -?\d+|no such program|the user said no|stopped after \d+ seconds|could not read it.*)(?::.*)?$",
                   "", r).strip() for r in runs]
    return reads, list(dict.fromkeys(r for r in runs if r))


HANDS = """

This request is about the files themselves, so do it with commands: RUN mv, cp, rm, mkdir, tar, chmod or git, one command a
line. Writing a file adds or replaces that one file and never moves or deletes another. Afterwards RUN ls or find and check
the result is what was asked."""


ON_FILES = re.compile(r"\b(renam\w*|mov(e|ing)|delet\w*|remov\w*|archiv\w*|(un)?pack|(un)?zip|tidy|sort out|copy|copies|executable|permissions?|git|put|"
                      r"(biggest|largest|smallest|newest|oldest) files?)\b", re.I)
A_FILE = re.compile(r"\b(files?|folders?|director(y|ies)|repository|logs?|pdfs?|photos?|pictures|notes|reports)\b|\b\w+/(\s|[.,?]|$)|(^|\s)\.\w{2,5}\b|\w\.(sh|txt|csv|md|log|json|pdf|jpe?g|png|zip|gz|env|conf|ini|ya?ml)\b", re.I)
ON_CODE = re.compile(r"\b(function|class|method|variable|module|bugs?|fix|crash\w*|refactor\w*|app|program|button|feature|page|form|parser|"
                     r"(write|make|create|build) (me )?(a|an) [\w -]*(script|tool|command|game|api|site))\b|\w\.(py|m?js|ts|tsx|swift|go|rs|rb|c|cpp|html|css)\b", re.I)


def about_files(request):
    """Whether a request is for work on files as they are (move, rename, delete, pack, permissions, git), not on code. "Add a
    delete button" and "write a script that renames photos" are code: told to use mv and rm for those, she would not write them."""
    text = request or ""
    return bool(ON_FILES.search(text) and A_FILE.search(text) and not ON_CODE.search(text))


def try_again(request, failing, messages):
    """What a fresh start is told: the last failure and, for work on files, the commands that already worked. Without them
    she packed two reports and deleted them, forgot both, found no reports and wrote over the archive (2026-12-18)."""
    note = f"\n\nAn earlier try at this still fails:\n{failing[-1500:]}\n"
    if not about_files(request):
        return note + "Read the code above line by line, find the real cause, and write the fixed file."
    worked = [c for m in messages if m["role"] == "user" for c in re.findall(r"^RUN (.+): exit 0$", m["content"], re.M)]
    done = "".join(f"\n{c}" for c in dict.fromkeys(worked[-12:]))
    return note + (f"These commands already ran and worked, so do not repeat or undo them:{done}\n" if done else "") + \
        "The folder is as they left it. RUN ls or find to see it, then do only what is left."


def loses_files(command):
    """Whether a command line can delete, move or overwrite something: rm, mv, find -delete, git reset, a > redirect."""
    bare = re.sub(r"\d?>\s*(/dev/null|&\d)", "", command)
    return bool(re.search(r"\b(rm|rmdir|mv|truncate|dd|shred)\b|-delete\b|\bgit\s+(rm|reset|clean|checkout|restore)\b|(?<![-=>])>(?![>=])", bare))


def in_order(run, commands):
    """One reply's commands run in order, their results. After one fails (or is refused), a later one that deletes, moves or
    overwrites is not run: she packed two reports with a wrong path, and the next line deleted the only copies of them
    (term_archive, 2026-12-18)."""
    out, failed = [], ""
    for command in commands:
        if failed and loses_files(command):
            out.append(f"RUN {command}: not run, because `{failed}` before it did not work. Put that right first.")
            continue
        out.append(run(command))
        failed = failed or ("" if re.search(r": exit [05]\n", out[-1]) else command)
    return out


SHELL_RUN = {"bash", "sh", "shell", "console", "zsh", "terminal", ""}


def shell_runs(text):
    """Commands in a reply's shell fences (```bash / python3 -m unittest```), for a reply with no RUN line. Lines with a
    pipe, redirect or chain are left out: a command runs as a plain argv, never through a shell."""
    runs = []
    for m in FENCE.finditer(text):
        if m.group("info").strip().lower() not in SHELL_RUN:
            continue
        for line in fence_body(m).splitlines():
            line = re.sub(r"^\s*\$\s*", "", line).strip()
            if line and not line.startswith(("#", "cd ")) and not re.search(r"[|<>;&]", line) \
                    and re.match(r"(python3?|node|npm|npx|pytest|go|cargo|make|ruby|swift|sh|bash)\b", line):
                runs.append(line)
    return runs[:4]
