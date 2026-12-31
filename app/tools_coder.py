"""Code a feature in a project: "code dark mode in nimble" reads the project, asks the model for a plan,
then for edits to at most 3 files, shows diffs, and writes only on a yes. Phrase-routed only (NOT_FOR_MODELS);
safeguarded against credential leaks, lockfiles and projects outside ~/Documents/Code.
"""
import difflib
import os
import re
import subprocess
import urllib.parse

import tools_undo
from tools_dev import _repo, _shell

_CRED_PATTERN = re.compile(r"^\.(env|key|pem|p8)$|^(secret|password|api_?key|token)", re.I)
_LOCK_PATTERN = re.compile(r"^(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|Cargo\.lock|poetry\.lock|uv\.lock|Gemfile\.lock|go\.sum|Package\.resolved)$", re.I)

SHOW_MAX = 12000  # characters of the project's files shown to the model, whole files only

PROMPT_PLAN = ("Plan this change to the project: {request}\n\nKey context:\n{context}\n\nWrite a concise 2-3 "
               "sentence plan: what files will change and why.")

PROMPT_CODE = ("Code this plan: {plan}\n\nExisting code:\n{context}\n\nReply ONLY with whole-file replacements "
               "in this exact format, nothing else:\n\n--- filename\nfile contents\n---\n\n--- another.py\ncontent\n---")


def _safe_path(proj_path, full):
    """True if full is under proj_path, no dotfile parts, not a cred or lockfile."""
    try:
        proj = os.path.realpath(proj_path)
        real = os.path.realpath(full)
        rel = os.path.relpath(real, proj)
        if rel.startswith("..") or rel.startswith("."):
            return False
        parts = rel.split(os.sep)
        if any(p.startswith(".") for p in parts if p not in (".", "")):
            return False
        base = os.path.basename(real)
        if _CRED_PATTERN.match(base) or _LOCK_PATTERN.match(base):
            return False
        return True
    except (OSError, ValueError):
        return False


def _read_head(path, lines=10):
    """First lines of a file, or empty string."""
    try:
        with open(path, "r", errors="replace") as f:
            return "\n".join(f.read(1000).split("\n")[:lines])
    except (OSError, UnicodeDecodeError):
        return ""


def _gather_context(proj_path, request):
    """README, status, file list (capped)."""
    parts = []

    readme_path = os.path.join(proj_path, "README.md")
    if os.path.isfile(readme_path):
        head = _read_head(readme_path, lines=8)
        if head:
            parts.append(f"README:\n{head}")

    status = _shell(["git", "status", "-sb"], proj_path, timeout=5)
    if status:
        parts.append(f"Status:\n{status[:300]}")

    files = _files(proj_path)
    if files:
        parts.append(f"Files: {', '.join(files[:60])}")

    return "\n\n".join(parts)[:3000]


def _files(proj_path):
    """The project's files she may read and change, subfolders too, as paths relative to it."""
    import code_cli  # the terminal coder's list: git's own, without build folders or secrets
    return [f for f in code_cli.list_files(proj_path) if _safe_path(proj_path, os.path.join(proj_path, f))]


def _whole_files(proj_path, said):
    """{path: whole text} of the project's files that fit in SHOW_MAX characters, the ones named in `said` first."""
    shown, left = {}, SHOW_MAX
    for rel in sorted(_files(proj_path), key=lambda f: (f not in said, os.path.basename(f) not in said)):
        full = os.path.join(proj_path, rel)
        try:
            if os.path.getsize(full) > SHOW_MAX * 4:  # too long to show whole, whatever its encoding
                continue
            with open(full, encoding="utf-8") as f:
                text = f.read()
        except (OSError, UnicodeDecodeError):  # missing, or a picture and not text
            continue
        if text and len(text) <= left:
            shown[rel] = text
            left -= len(text)
    return shown


def _extract_blocks(text):
    """Extract (filename, content) from "--- name\ncontent\n---" blocks."""
    edits = []
    pattern = re.compile(r"^---\s*([^\n]+)\n(.*?)\n^---", re.MULTILINE | re.DOTALL)
    for m in pattern.finditer(text):
        edits.append((m.group(1).strip(), m.group(2).rstrip()))
    return edits


def _plan(proj_path, request):
    """Ask the model for a plan. Returns plan text or None."""
    try:
        import tools_llm
    except ImportError:
        return None

    context = _gather_context(proj_path, request)
    prompt = PROMPT_PLAN.format(request=request, context=context)
    reply = tools_llm.ask_llm(prompt)

    if not reply or "\n(Answered by" not in reply:
        return None

    plan = reply.rsplit("\n(Answered by", 1)[0].strip()
    if plan.startswith(("I could not", "The local model")):
        return None
    return plan


def _edits(proj_path, request, plan):
    """Ask the model for edits. Returns (raw_reply, [(filename, content), ...]) or (None, []). An edit replaces the whole
    file, so one to a file the model was not shown whole is refused: (why, None)."""
    try:
        import tools_llm
    except ImportError:
        return None, []

    shown = _whole_files(proj_path, f"{request}\n{plan}")
    context = "\n\n".join(f"{rel}:\n{text}" for rel, text in shown.items())
    prompt = PROMPT_CODE.format(plan=plan, context=context or "(no files shown)")
    reply = tools_llm.ask_llm(prompt)

    if not reply or "\n(Answered by" not in reply:
        return None, []

    text = reply.rsplit("\n(Answered by", 1)[0].strip()
    if text.startswith(("I could not", "The local model")):
        return None, []

    edits = _extract_blocks(text)
    seen = {os.path.realpath(os.path.join(proj_path, rel)) for rel in shown}
    for fname, _ in edits:
        full = os.path.realpath(os.path.join(proj_path, fname.lstrip("/")))
        if os.path.isfile(full) and os.path.getsize(full) and full not in seen and _safe_path(proj_path, full):
            return f"I have not read all of {fname}, so I will not replace it. Name that file in your request. If you did, it is too long for me.", None
    return text, edits


_LOOP = re.compile(r"^(?:loop|keep looping|keep coding) until (?:the )?tests? pass(?:es)?(?: in (?P<proj>[^\s:,]+))?[:,]?\s*(?P<what>.*)$", re.I)


def loop(query, log=None, confirm=None):
    """"loop until the tests pass in nimble: fix the parser": the terminal coder's own loop (code_cli.Session.ask) on that
    project. It reads the code, proposes whole-file changes, runs the tests and tries again until they pass or it gives
    up. Every write and every run asks through the same confirm, and the request asks once before anything is read.
    The tests run once more at the end: without a pass there, the answer says "Not done" and shows that run.
    None when query is not this phrase."""
    m = _LOOP.match(query.strip())
    if not m:
        return None
    proj, what = m.group("proj"), m.group("what").strip()
    if not proj:
        return 'Loop in which project? Say it like "loop until the tests pass in nimble: fix the parser".'
    if not what:
        return f'Fix what in {proj}? Say it like "loop until the tests pass in {proj}: fix the parser".'
    if confirm is None:
        return "Needs confirmation: I loop on code only with a yes for each change and each run."
    if not confirm("code", (f"loop until the tests pass in {proj}: {what}",)):  # Law 3: a no runs nothing, before any read
        return "Okay, I will not."
    path, err = _repo(proj)
    if err:
        return err
    import code_cli  # the terminal coder, reused as it is: its reads stay in the project, its writes and runs ask
    test = code_cli.test_command(path)
    if not test:
        return f"{proj} has no tests I can run, so there is nothing to loop on until they pass."
    session = code_cli.Session(path, confirm=lambda q: confirm("code", (q,)), say=log or (lambda text: None))
    reply = session.ask(what) or "The loop ended without a reply."
    ran = session.run(test)  # the model's "Done." proves nothing: only a real pass, on the files as they are now, does
    if not ran.startswith(f"RUN {test}: exit 0\n") or "Ran 0 tests" in ran:  # unittest before 3.12 exits 0 on no tests
        return f"Not done: I have not seen the tests pass in {proj}.\n{ran}\n\nThe model's last words, not confirmed: {reply}"
    return reply


_GAME = re.compile(r"^(?:build|make)(?: me)? (?:a |an )?(?:(?!for |of )[\w-]+ ){0,3}?game (?:with|in|using) unreal\b", re.I)


def game(query, confirm=None):
    """"build me a game with Unreal Engine": on a yes, opens Claude Code through its claude-cli:// link with the
    unreal-game skill and the request typed in. Nothing is sent until Return is pressed there.
    None when query is not this phrase."""
    if not _GAME.match(query.strip()):
        return None
    if not os.path.isdir(os.path.expanduser("~/.claude/skills/unreal-game")):
        return "I need the unreal-game skill in ~/.claude/skills to build a game, and I do not see it."
    if confirm is None:
        return "Needs confirmation: I open Claude Code only with a yes."
    if not confirm("code", (query.strip(),)):
        return "Okay, I will not."
    link = "claude-cli://open?q=" + urllib.parse.quote(f"/unreal-game {query.strip()}", safe="")
    try:
        opened = subprocess.run(["open", link], capture_output=True, timeout=10).returncode == 0
    except (subprocess.SubprocessError, OSError):
        opened = False
    if not opened:
        return "I could not open Claude Code. Start it yourself and type /unreal-game with what you want."
    return "I opened Claude Code with your game request typed in. Press Return there to start."


def route(query, log=None, confirm=None):
    """Router for "loop until the tests pass in X", "build me a game with Unreal", "code X in Y" / "add X to Y".
    Phrase-routed only: each asks before it acts."""
    handled = loop(query, log=log, confirm=confirm) or game(query, confirm=confirm)
    if handled:
        return handled
    m = re.match(r"^(?:code|add) (?P<what>.+) (?:in|to) (?P<proj>\S+?)(?: project)?$", query, re.I)  # "code feature in xyz project" names xyz
    if not m:
        return None

    what, proj = m.group("what"), m.group("proj")

    if confirm is not None and not confirm("code", (f"{what} in {proj}",)):  # Law 3: a no runs nothing, so ask before reading anything
        return "Okay, I will not."

    # Resolve project (exact match required)
    path, err = _repo(proj)
    if err:
        return err

    # Step 1: Ask for plan
    plan = _plan(path, what)
    if not plan:
        return "Could not plan: the local model is not ready."

    if log:
        log(f"Plan: {plan}")

    # Step 2: Ask for edits
    reply, edits = _edits(path, what, plan)
    if not reply:
        return "Could not generate edits: the local model is not ready."

    if edits is None:
        return reply

    if not edits:
        return "The model did not return any edits in the expected format."

    # Step 3: Validate edits (safety checks)
    if len(edits) > 3:
        return f"Too many files ({len(edits)}); only 3 allowed."

    full_edits = []
    for fname, content in edits:
        full = os.path.realpath(os.path.join(path, fname.lstrip("/")))

        if not _safe_path(path, full):
            return f"Cannot write {fname}: outside project or protected."

        # Refuse dirty files
        status = _shell(["git", "status", "--porcelain", full], path, timeout=5)
        if status.strip() and not status.strip().startswith("??"):
            return f"{fname} has uncommitted changes."

        full_edits.append((fname, full, content))

    # Step 4: Show diffs
    diffs = []
    for fname, full, content in full_edits:
        old = open(full).read() if os.path.exists(full) else ""
        diff = "\n".join(difflib.unified_diff(
            old.splitlines(), content.splitlines(),
            fromfile=fname, tofile=fname, lineterm=""
        ))
        if diff:
            diffs.append(diff)
            if log:
                log(diff)

    if not diffs:
        return "No changes to make."

    # Step 5: Ask for confirmation (gate, same as write_code). No way to ask means no write, headless or not:
    # calling a missing confirm used to crash here instead.
    if confirm is None:
        return f"Plan:\n{plan}\n\nChanges:\n{diffs[0][:200]}...\n\n(Needs confirmation)"

    if not confirm("code", (diffs[0][:100] + "...",)):
        return "Okay, I will not."

    # Step 6: Write the files
    changed = []
    for fname, full, content in full_edits:
        fresh, old = not os.path.exists(full), None
        try:
            if not fresh:
                with open(full) as f:
                    old = f.read()
        except UnicodeDecodeError:
            pass  # not text: it cannot be put back word for word, so undo never offers to
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "w") as f:
            f.write(content)
        if fresh or old is not None:
            tools_undo.note("made" if fresh else "edited", full, old)
        changed.append(full)

    # Step 7: Run tests (optional, best-effort)
    test_ok = True
    test_out = ""
    if os.path.isdir(os.path.join(path, "tests")) or os.path.isfile(os.path.join(path, "package.json")):
        for argv in (["python3", "-m", "pytest", "-q"], ["npm", "test"]):
            try:
                out = _shell(argv, path, timeout=120)
                test_out = out
                test_ok = out.find("fail") < 0 and out.find("FAIL") < 0
                break
            except (subprocess.TimeoutExpired, subprocess.SubprocessError, OSError):
                pass

    if not test_ok:
        undo = f"Wrote: {', '.join(changed)}\nUndo: git checkout -- " + " ".join(changed)
        return f"Tests failed:\n{test_out}\n\n{undo}"

    return f"Wrote {len(changed)} file(s)." + (f" {test_out}" if test_out else "")


def code(query, log=None, confirm=None):
    """The "code" tool: phrase-routed only ("code X in Y"), so it is registered for the harness's write gate and never picked by a model."""
    return route(query, log=log, confirm=confirm) or 'Say it like "code a retry in turing".'
