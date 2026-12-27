"""Learning tools: explain a codebase and give a lesson on a topic.

explain_codebase(project): reads a project's README, CLAUDE.md and folder list, then explains it plainly.
"explain this codebase to me", "walk me through turing".

teach_me(topic): a short lesson on a topic from Wikipedia and the library, plus two quiz questions,
using the local model. "teach me X", "give me a lesson on X". A topic in SKILL_HEADS goes to its own trained head
first, when that head is on this Mac.
"""
import os
import re

import ram_guard

SKILL_BASE = "mlx-community/Qwen2.5-1.5B-Instruct-4bit"  # the base her picker was trained from; every head is a LoRA on it
SKILL_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models")
SKILL_MAX = 600  # tokens
# skill -> (the topics it takes, its system prompt). Its MLX adapter goes in models/samantha-skill-<skill>. A new specialist is one row.
SKILL_HEADS = {
    # "equations" needs a math word before it, and modular/cipher words go to crypto: every other subject has its own head
    "math": (re.compile(r"^(?!.*\b(?:history|invented|discovered|chem\w*|molecul\w*|physics|biology|modular|clock|cipher|ciphers|"
                        r"crypto\w*|discrete|diffie.?hellman|pohlig.?hellman|encryption)\b).*\b(?:math|maths|mathematics|arithmetic|"
                        r"algebra|geometry|trigonometry|calculus|fractions?|decimals|percentages|long division|multiplication|"
                        r"(?:solve|solving|linear|quadratic|cubic|polynomial|algebraic|simultaneous|differential|systems? of) equations?)\b", re.I),
             "You are Samantha, tutoring math. Teach the topic in a few short steps with one worked example, then ask one practice question."),
    # cryptography, from Caesar ciphers up to small discrete logs and the parameters that make them weak
    "crypto": (re.compile(r"\b(?:crypto|cryptography|cryptographic|cipher|ciphers|caesar shift|frequency analysis|encryption|"
                          r"modular arithmetic|clock arithmetic|powers mod|mod a prime|discrete log|discrete logs|discrete logarithms?|"
                          r"baby.?step|pohlig.?hellman|diffie.?hellman|safe primes?|weak parameters?)\b", re.I),
               "You are Samantha, tutoring cryptography. Teach the topic in a few short steps with one worked example, then ask one practice "
               "question. Work every number out and check it. Say plainly when a trick only works on small or badly chosen parameters."),
    # music theory. Two ways in: a phrase that can only be music ("key signature", "dominant seventh"), or a loose word that
    # could be anything ("chord", "sharps") standing beside a music word. Alone, the loose ones took vocal chords, sharp knives,
    # a flat tyre and flat earth theory, so they never fire alone.
    "music_theory": (re.compile(r"^(?!.*\b(?:confidence|statistics?|statistical|prediction|predictive|training|workout)\b)"
                                r"(?:(?=.*\b(?:music theory|major scales?|minor scales?|natural minor|triads?|seventh chords?|"
                                r"key signatures?|circle of fifths|relative (?:minors?|majors?|keys?)|dominant seventh|"
                                r"(?:music|musical) (?:chords?|scales?|notes?|intervals?)|chords? in music|how chords are built|"
                                r"(?:major|minor|perfect) (?:second|third|fourth|fifth|sixth|seventh|octave)|"
                                r"(?:major|minor) keys?|semitones?|intervals?)\b)"
                                r"|(?=.*\b(?:chords?|sharps?|flats?)\b)"
                                r"(?=.*\b(?:notes?|scales?|keys?|signature|thirds?|sevenths?|music\w*|written|order|stack\w*|triad)\b))", re.I),
                     "You are Samantha, tutoring music theory. Teach the topic in a few short steps with one worked example, then ask one "
                     "practice question. Spell every note so each letter is used once, and name the semitones you counted."),
    # regular expressions. "greedy" and "lazy" need a matching word beside them, so a greedy algorithm is not this.
    "regex": (re.compile(r"\b(?:regexe?s?|regular expressions?|character class(?:es)?|quantifiers?|word boundar(?:y|ies)|"
                         r"capture groups?|capturing groups?|anchors? in regex|regex anchors|"
                         r"escaping (?:special characters?|in regex|in a regular expression)|special characters? in regex|"
                         r"(?:greedy|lazy) and (?:greedy|lazy)|(?:greedy|lazy)(?: matching| quantifiers?)|greedy against lazy|"
                         r"alternation|pattern matching)\b", re.I),
              "You are Samantha, tutoring regular expressions. Teach the topic in a few short steps with one worked example, then ask "
              "one practice question. Show the pattern in backticks and say exactly what it matches and what it does not."),
    # statistics. "mean" alone is the word everybody uses for "signify", so it needs a statistics word beside it.
    "statistics": (re.compile(r"\b(?:statistics|statistical|standard deviation|variance|correlations?|t-tests?|p-values?|"
                              r"confidence intervals?|probability|percentiles?|z-scores?|normal distribution|"
                              r"standard error|degrees of freedom|sample mean)\b"
                              r"|^(?=.*\bmeans?\b)(?=.*\b(?:median|average|data|numbers|sample|spread|statistics|values)\b)"
                              r"|^(?=.*\bmedians?\b)(?=.*\b(?:mean|average|middle|numbers|data|sample|order|values)\b)", re.I),
                   "You are Samantha, tutoring statistics. Teach the topic in a few short steps with one worked example, then ask one "
                   "practice question. Work every number out and show the step that produced it. Say what the measure does not tell you."),
}
_skill = {}  # the one head in memory: {"name", "m", "t"}


def skill_for(topic):
    """The skill whose trigger words are in this topic and whose trained head is on this Mac, or None."""
    return next((name for name, (words, _) in SKILL_HEADS.items() if words.search(topic)
                 and os.path.isfile(os.path.join(SKILL_DIR, f"samantha-skill-{name}", "adapters.safetensors"))), None)


def skill_messages(name, topic):
    """What a skill's head is asked: its system prompt and the topic. Its training rows (training/math_rows.py) use the same words."""
    return [{"role": "system", "content": SKILL_HEADS[name][1]}, {"role": "user", "content": f"Teach me {topic}."}]


def ask_skill(topic):
    """A lesson from the topic's own head, through MLX in this process, or None when no head takes it, its base is not
    cached (never a download mid-chat), ram_guard says no, or it fails: the caller then teaches the usual way."""
    name = skill_for(topic)
    if not name:
        return None
    try:
        if _skill.get("name") != name:
            _skill.clear()  # one head at a time
            adapter = os.path.join(SKILL_DIR, f"samantha-skill-{name}")
            ram_guard.require(ram_guard.file_bytes(adapter, 0) + ram_guard.EST_SMALL, f"her {name} head")  # before mlx_lm is even imported
            from huggingface_hub import snapshot_download
            base = snapshot_download(SKILL_BASE, local_files_only=True)
            from mlx_lm import load
            m, t = load(base, adapter_path=adapter)  # the folder, not the repo name: a half-cached base fails here instead of downloading
            _skill.update(name=name, m=m, t=t)
        from mlx_lm import generate
        prompt = _skill["t"].apply_chat_template(skill_messages(name, topic), add_generation_prompt=True, tokenize=False)
        return generate(_skill["m"], _skill["t"], prompt=prompt, max_tokens=SKILL_MAX).strip() or None
    except Exception:
        return None


def _repo(name=""):
    """Resolve a repo name to its real path under ~/Documents/Code, matched case-insensitively by folder name.
    Blank is this repo, turing. Returns (path, None) or (None, an honest sentence)."""
    name = (name or "").strip().strip("'\"")
    CODE_DIR = os.path.realpath(os.path.expanduser("~/Documents/Code"))
    _THIS_REPO = os.path.realpath(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if not name:
        return _THIS_REPO, None
    try:
        entries = os.listdir(CODE_DIR)
    except OSError:
        entries = []
    match = next((e for e in entries if e.lower() == name.lower()), None) or \
        next((e for e in entries if name.lower() in e.lower()), None)
    if not match:
        return None, f"No repo called {name!r} under ~/Documents/Code."
    path = os.path.realpath(os.path.join(CODE_DIR, match))
    rel = os.path.relpath(path, CODE_DIR)
    if rel.startswith("..") or os.sep in rel or not os.path.isdir(os.path.join(path, ".git")):
        return None, f"{match} is not a git repo under ~/Documents/Code I can work with."
    return path, None


def explain_codebase(project):
    """Explain a codebase by reading its README, CLAUDE.md and file listing. Read only, local files only."""
    project = (project or "").strip()
    path, err = _repo(project)
    if err:
        return err

    parts = []

    # Read README.md
    readme_path = os.path.join(path, "README.md")
    readme_text = ""
    if os.path.isfile(readme_path):
        try:
            with open(readme_path, "r") as f:
                readme_text = f.read()[:3000]  # cap at 3000 chars
        except (OSError, UnicodeDecodeError):
            pass

    # Read CLAUDE.md
    claude_path = os.path.join(path, "CLAUDE.md")
    claude_text = ""
    if os.path.isfile(claude_path):
        try:
            with open(claude_path, "r") as f:
                claude_text = f.read()[:3000]  # cap at 3000 chars
        except (OSError, UnicodeDecodeError):
            pass

    # Get folder listing (skip dot entries)
    folder_list = []
    try:
        entries = sorted(os.listdir(path))
        folder_list = [e for e in entries if not e.startswith(".") and os.path.isdir(os.path.join(path, e))][:15]
    except OSError:
        pass

    if not readme_text and not claude_text and not folder_list:
        return f"Could not read the structure of {os.path.basename(path)}."

    # Build the context to send to the model
    context = ""
    if readme_text:
        context += f"README.md:\n{readme_text}\n\n"
    if claude_text:
        context += f"CLAUDE.md:\n{claude_text}\n\n"
    if folder_list:
        context += f"Main folders: {', '.join(folder_list)}\n\n"

    # Total length cap before handing to model
    if len(context) > 5000:
        context = context[:5000]

    # Hand to local model with a prompt
    import tools_llm
    prompt = f"Explain this codebase in plain words, a few sentences: what it does, how it is organized, and what the key files are.\n\n{context}"
    reply = tools_llm.ask_llm(prompt)

    # Check if it's a successful reply (contains the marker that ask_llm adds)
    if not reply or "\n(Answered by" not in reply:
        # Model unavailable or failed; give a fallback
        if readme_text:
            return f"**{os.path.basename(path)}**\n\n{readme_text[:400]}...\n\nRun `ask llm explain this codebase` to get a full explanation."
        return f"I could not explain {os.path.basename(path)}: the local model is not ready. Start oMLX or Ollama, then ask again."

    # Strip the model attribution line
    reply = reply.rsplit("\n(Answered by", 1)[0].strip()
    return reply


def teach_me(topic):
    """Teach a lesson on a topic from Wikipedia and the library, then ask two quiz questions. Read only."""
    topic = (topic or "").strip().rstrip("?.!")
    if not topic:
        return 'Teach you about what? Say it like "teach me the history of printing".'

    lesson = ask_skill(topic)
    if lesson:
        return lesson

    # Gather sources (same as research)
    import tools_research
    found = tools_research.sources(topic)
    if not found:
        return f"I could not find sources on {topic}. The web may be unreachable; try again in a minute."

    # Build the lesson prompt
    import tools_llm
    numbered = "\n\n".join(f"[{i}] {name}\n{text}" for i, (name, text) in enumerate(found, 1))
    prompt = (f"Write a short lesson on {topic} (3-4 sentences) using ONLY the sources below. "
              f"After the lesson, write exactly two multiple-choice quiz questions on it, with 4 options each (a, b, c, d) "
              f"and put the correct answer in brackets like [b].\n\n{numbered}")

    reply = tools_llm.ask_llm(prompt)

    if not reply or "\n(Answered by" not in reply:
        # Model unavailable; give a fallback
        if found:
            sample = found[0][1][:300]
            return f"I could not write a lesson (the local model is not ready), but here is a passage:\n\n{sample}...\n\nStart oMLX or Ollama, then ask again."
        return "I could not write a lesson (the local model is not ready). Start oMLX or Ollama, then ask again."

    # Strip the attribution line
    reply = reply.rsplit("\n(Answered by", 1)[0].strip()
    return reply


TOOLS = (explain_codebase, teach_me)

_I = re.I


class _Project:
    """"explain turing", which only counts when you have a project called that. "explain gravity" goes on to the next route."""
    shape = re.compile(r"^explain (?:the |my )?([\w-]+(?: [\w-]+)?)(?: project| app| code)?(?: to me)?$", _I)

    def match(self, q):
        """The match, or None when no folder with that name holds a project."""
        m = self.shape.match(q)
        return m if m and os.path.isdir(os.path.join(os.path.expanduser("~/Documents/Code"), m[1], ".git")) else None


# (pattern, tool name, what to hand it)
ROUTES = (
    (re.compile(r"^(?:explain|walk me through) (?:the |this )?codebase(?: (?:of|for) (.+?))?(?:\s+to me)?$", _I),
     "explain_codebase", lambda m: m.group(1) or ""),
    (re.compile(r"^explain (?:the |my )?([\w-]+(?: [\w-]+)?) (?:codebase|repo)(?: to me)?$", _I), "explain_codebase", lambda m: m.group(1)),
    (_Project(), "explain_codebase", lambda m: m.group(1)),
    (re.compile(r"^(?:teach me|give me a lesson on|teach me about) (.+)$", _I),
     "teach_me", lambda m: m.group(1)),
)
