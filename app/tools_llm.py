"""Samantha asks another LLM: for the questions a 0.5B model cannot think through, she hands them to a bigger model
running on this Mac. Name one ("ask qwen ...", "ask hermes ...", "ask llama ...", "ask gemma ...") and she finds it on oMLX (:8000) or
Ollama (:11434); say "ask claude", "ask gpt" or "ask an llm" and she uses the biggest one, oMLX's Qwen3.5-9B first,
then Ollama's qwen3:8b, then the one Apple puts on the Mac (gui/helpers/mind.swift). Nothing leaves the Mac and no API key is needed. Only by name, and every answer names the model.

SAMANTHA_BIG_MODEL and SAMANTHA_OLLAMA_MODEL pick the default models.
"""
import json
import os
import re
import sys
import urllib.error
import urllib.request

import ram_guard

OMLX = "http://localhost:8000"
OLLAMA = "http://localhost:11434"
OMLX_CHAT = OMLX + "/v1/chat/completions"
OLLAMA_CHAT = OLLAMA + "/api/chat"
MODEL = os.environ.get("SAMANTHA_BIG_MODEL", "Qwen3.5-9B-OptiQ-4bit")
OLLAMA_MODEL = os.environ.get("SAMANTHA_OLLAMA_MODEL", "qwen3:8b")
LIMIT = 20000  # characters; a longer question is refused, never silently cut
OWN = "Samantha's coder"  # her own LoRA, trained on our code (training/coder_data.py), run in this process: app/coder_fetch.py has the files
OWN_MAX = 2048  # tokens of answer, as in eval/coder40.py
WRAP_UP = "\n\nTime is short, so I will give the solution now, based on the thinking so far.\n"  # .github/workflows/code.yml scores her with the same words
_own = {}
SAY = [None]  # app/chat_pipe.py's log, for one line in the chat before an answer that takes minutes
CODING = re.compile(r"\b(?:write|make|build|create|code|give me|show me|fix|debug|finish)\b.*\b(?:program|function|script|code|class|method|algorithm|regex|snippet)s?\b", re.I | re.S)
WONT = "I can't answer that one. The model on this Mac is Apple's, and its safety rules stopped it."
REFUSED = []  # why ram_guard last said no to a model this module was about to start (empty when it did not); never filled by a test or headless run
# names that mean "whichever big model you have": frontier names she cannot reach, so the biggest local one answers
ANY = re.compile(r"^(?:claude|chatgpt|gpt[\w.-]*|gemini|(?:an? |the )?(?:llm|ai|(?:bigger|big) model))$", re.I)
# every name the route takes, shared with the empty-ask route in tools.py and mirrored in web/samantha.js
NAMES = (r"claude|chatgpt|gpt(?:-?\d[\w.]*)?|gemini|(?:an? |the )?(?:llm|(?:bigger|big) model)"
         r"|qwen[\w.:-]*|hermes[\w.:-]*|llama[\w.:-]*|mistral[\w.:-]*|gemma[\w.:-]*|phi[\w.:-]*|deepseek[\w.:-]*")
SYSTEM = ("You are Samantha, an assistant that runs on the user's Mac. Answer from what you know, in plain language and briefly: a few sentences, or short numbered steps when they ask how to do something. "
          "Recipes, how-tos, advice, ideas, history, science, books, films and words are all yours: give the answer itself, never a refusal and never advice to look elsewhere. "
          "If you don't know a fact, or have never heard of a person, place or thing, say so in one sentence instead of guessing. You can't see the user's life, the news or anything live. No markdown headers. "
          "Any code goes in a ``` fence that names the language, with a sentence before it and nothing but the code inside. If the message is not a question or a request at all (random letters, keyboard mashing), reply exactly UNKNOWN. "
          "If they ask who made you or what you are, reply: \"I'm Samantha. Joshua Trommel made me, not Apple or any other company, and I'm free and private.\" "
          "If they ask how you compare with ChatGPT, Claude or any other big model, reply: \"They're stronger than me on hard questions. I'm free, private and run on your Mac.\"")

# what a model remembers is out of date by the time it is asked, and it never says so: "who won the last world cup" got the one before
LIVE = re.compile(r"^(?:who (?:won|is winning|'s winning|leads|is leading)\b.*\b(?:last|latest|current|this year|today|tonight|yesterday|last night|right now|war|election)\b|who(?:'s| is) (?:winning|leading)\b"
                  r"|(?:what(?:'s|s| is| are)|how much(?:'s| is| are)) (?!an? )(?:the )?(?:current |latest )?(?:\S+ ){0,3}(?:price of|share price|stock price|exchange rate)\b|how much is (?:a |one )?(?:bitcoin|ethereum)\b)", re.I)
STALE = "I couldn't look that up just now, and what I remember could be out of date, so I won't guess. Say \"search\" and the question, and I'll open it in your browser."


def _post(url, body):
    """POST JSON to a local server and return the parsed reply. A cold model can take minutes to load."""
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=300) as r:
        return json.load(r)


def _get(url):
    """GET JSON from a local server, or None when it is not running."""
    try:
        with urllib.request.urlopen(url, timeout=5) as r:
            return json.load(r)
    except (urllib.error.URLError, OSError, ValueError):
        return None


APPLE = "Apple's model"  # on a Mac with Apple Intelligence, macOS 26 and later: no server, no download
_apple = {}


def apple_ready():
    """True when Apple's own model is on this Mac and turned on. macOS holds it and its memory, so ram_guard has nothing to
    measure, but its off switches count: a test, a headless run and a no-models file never reach it. Asked once."""
    if sys.platform != "darwin" or os.environ.get("SAMANTHA_NO_LLM") or os.environ.get("SAMANTHA_HEADLESS") or ram_guard.switched_off():
        return False
    if "ready" not in _apple:
        import subprocess
        from mac_helper import mac_helper
        try:
            _apple["ready"] = subprocess.run([*mac_helper("mind"), "--check"], capture_output=True, text=True, timeout=60).stdout.strip() == "yes"
        except (OSError, subprocess.SubprocessError):
            _apple["ready"] = False
    return _apple["ready"]


def ask_apple(messages, model=APPLE):
    """Apple's model: (text, cut). An OSError when it is not here or will not answer, so the next model gets its turn."""
    if not apple_ready():
        raise OSError("Apple's model is not on this Mac")
    import subprocess
    from mac_helper import mac_helper
    ask = {m["role"]: m["content"] for m in messages}
    try:
        got = subprocess.run(mac_helper("mind"), input=json.dumps({"system": ask.get("system", ""), "prompt": ask["user"]}), capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        raise OSError("Apple's model took too long") from None
    if got.returncode:
        raise OSError(got.stderr.strip()[:300])
    return re.sub(r"\s*\u2014\s*", ", ", got.stdout.strip()), False  # she writes no em dashes, and it loves them


def _own_ready():
    """True when her coder and its base are on this Mac (coder_fetch.start() brings the base, never mid-chat) and
    ram_guard says it fits: with no room it is not on the menu, and the reason waits in REFUSED for the chat."""
    import coder_fetch
    return coder_fetch.ready() and ("m" in _own or _room("her coder", ram_guard.file_bytes(coder_fetch.ADAPTER, 0) + coder_fetch.NEED))  # a loaded coder is already paid for


def _ask_own(messages, model=OWN):
    """Her own coder through MLX in this process, no server: (text, cut). Loaded once, on first use."""
    import coder_fetch
    if "m" not in _own:
        ram_guard.require(ram_guard.file_bytes(coder_fetch.ADAPTER, 0) + coder_fetch.NEED, "her coder")  # before mlx_lm is even imported
    from mlx_lm import load, stream_generate
    from mlx_lm.models.cache import make_prompt_cache
    if "m" not in _own:
        _own["m"], _own["t"] = load(coder_fetch.base_path(), adapter_path=coder_fetch.ADAPTER)
    m, t = _own["m"], _own["t"]
    prompt, cache = t.apply_chat_template(messages, add_generation_prompt=True, tokenize=False), make_prompt_cache(m)
    if coder_fetch.THINK:
        if SAY[0]:
            SAY[0]("thinking it through first, up to a few minutes")
        prompt = _reason(m, t, prompt, cache, coder_fetch.THINK)
    text = "".join(r.text for r in stream_generate(m, t, prompt, max_tokens=OWN_MAX, prompt_cache=cache))
    return text, len(t.encode(text)) >= OWN_MAX


def _reason(m, t, prompt, cache, budget):
    """Let a base that reasons first do so, for at most budget tokens. Returns the tokens her answer starts after: the
    cache holds everything before them, and none of her reasoning reaches the chat."""
    from mlx_lm import stream_generate
    end = t.convert_tokens_to_ids("</think>")
    after = lambda text: t.encode(text, add_special_tokens=False)  # noqa: E731
    for r in stream_generate(m, t, prompt, max_tokens=budget, prompt_cache=cache):
        if r.token == end:
            rest = after("</think>\n\n")  # encoded with its mark: some tokenizers put a space before a bare line break
            return rest[rest.index(end) + 1:]
    return after(WRAP_UP + "</think>\n\n")


def _ollama_default():
    """Ollama's model for "the biggest one here": SAMANTHA_OLLAMA_MODEL when it is pulled, else the biggest pulled
    model that is not an embedder, else the configured name, so a 404 still says what to pull."""
    have = [m for m in (_get(OLLAMA + "/api/tags") or {}).get("models") or [] if "embed" not in m.get("name", "embed")]
    names = [m["name"] for m in sorted(have, key=lambda m: -m.get("size", 0))]
    return OLLAMA_MODEL if OLLAMA_MODEL in names or not names else names[0]


def _ask_omlx(messages, model):
    """oMLX's OpenAI-style chat: (text, cut)."""
    reply = _post(OMLX_CHAT, {"model": model, "max_tokens": 2000, "messages": messages,
                              "chat_template_kwargs": {"enable_thinking": False}})
    choice = reply["choices"][0]
    return choice["message"].get("content") or "", choice.get("finish_reason") == "length"


def _ask_ollama(messages, model):
    """Ollama's chat: (text, cut)."""
    reply = _post(OLLAMA_CHAT, {"model": model, "stream": False, "think": False, "messages": messages})
    return reply.get("message", {}).get("content", ""), reply.get("done_reason") == "length"


LOCAL_GGUF = os.environ.get("SAMANTHA_GGUF") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "models", "coder-3b-q4.gguf")


def _room(what, size, **kwargs):
    """True when ram_guard lets a model of `size` bytes load. A no leaves its sentence in REFUSED, except in tests and
    headless runs, where a no is the rule and not news."""
    ok, why = ram_guard.room_for(size, what, **kwargs)
    if not ok and not (os.environ.get("SAMANTHA_HEADLESS") or os.environ.get("SAMANTHA_NO_LLM")):
        REFUSED[:] = [why]
    return ok


def start_local(wait=90):
    """On a Mac with no oMLX (an Intel Mac has no MLX at all), start llama.cpp's own OpenAI-style server on :8000 over
    LOCAL_GGUF, once, in the background, and wait for it. True when a server answers. Never a website, never a download:
    with no GGUF on disk or no llama_cpp installed it does nothing, and when ram_guard says there is no room it starts
    nothing and leaves the reason in REFUSED."""
    if _get(OMLX + "/v1/models") is not None:
        return True
    if not os.path.exists(LOCAL_GGUF):
        return False
    try:
        import importlib.util
        if not importlib.util.find_spec("llama_cpp"):
            return False
    except (ImportError, ValueError):
        return False
    # the one gate before a server starts: headless runs, a Mac under 16 GB, another model up, too little free memory.
    # SAMANTHA_GGUF naming a model on purpose counts as the opt-in for the RAM rule, never for the free-memory one.
    if not _room("her local model", ram_guard.file_bytes(LOCAL_GGUF, ram_guard.EST_3B), opt_in=bool(os.environ.get("SAMANTHA_GGUF"))):
        return False
    import subprocess
    import time
    logs = os.path.expanduser("~/Library/Logs/Samantha")
    os.makedirs(logs, exist_ok=True)
    with open(os.path.join(logs, "server.log"), "ab") as log:
        subprocess.Popen([sys.executable, "-m", "llama_cpp.server", "--model", LOCAL_GGUF, "--host", "127.0.0.1", "--port", "8000",
                          "--n_ctx", "8192", "--model_alias", MODEL], stdout=log, stderr=log, stdin=subprocess.DEVNULL, start_new_session=True)
    for _ in range(wait):
        if _get(OMLX + "/v1/models") is not None:
            return True
        time.sleep(1)
    return False


def with_chat(question, chat):
    """The prompt for a message that leans on the chat: the last turns first, then what was just said. "Shorter" or "in french" is
    about her last reply alone, so it gets only that one."""
    import followup
    import untrusted
    chat = [(q, untrusted.fence(a[:1500]) if a and untrusted.is_untrusted(a) else a[:1500]) for q, a in chat]
    if chat[-1][1] and (followup.about_reply(question, [{"q": chat[-1][0]}]) or followup.about_code(question, [{"q": chat[-1][0], "result": chat[-1][1]}])):
        return (f"The user asked: {chat[-1][0]}\nYou answered:\n{chat[-1][1]}\n\nThe user now says: {question}\n"
                "Do what they say to your answer, or carry on from it, and reply with the new text only.")
    said = "\n".join(f"User: {q}" + (f"\nYou: {a}" if a else "") for q, a in chat)
    return f"The chat so far, for reference:\n{said}\n\nThe user's new message follows on from it: {question}"


def fallback(question, system=SYSTEM, chat=()):
    """(answer, model) from the biggest model on this Mac when her own chain has nothing: code questions, explanations,
    anything a page does not cover. `chat` is the last (question, reply) turns, given only when the message leans on them. A question about her own projects brings its notes and her own rules as `system`. None when no local server is up (one quick probe, no waiting on a dead port),
    when the model fails, or when SAMANTHA_NO_LLM is set (tests and evals, so a decline stays a decline). A model
    that is up but out of memory says so, because "I could not find anything" would be the wrong reason."""
    if os.environ.get("SAMANTHA_NO_LLM"):
        return None
    if LIVE.match(question.strip()):
        return STALE, None
    import util_words
    word = util_words.made_up(question)
    if word:
        return f"I don't know the word {word}. It isn't in any dictionary I can check, so I won't guess.", None
    why = None
    REFUSED.clear()
    if _get(OLLAMA + "/api/tags") is None:
        start_local()  # an Intel Mac: her own llama.cpp server, started on first need
    import tools_about
    system += tools_about.for_prompt()  # "from now on, answer in one sentence": here and not in ask_llm, whose jobs need an exact format
    import coder_fetch
    coding, hers = bool(CODING.search(question) or chat and CODING.search(chat[-1][0])), [(_ask_own, OWN, None)] if _own_ready() else []
    question = with_chat(question, chat) if chat else question
    others = [(_ask_omlx, MODEL, OMLX + "/v1/models"), (_ask_ollama, OLLAMA_MODEL, OLLAMA + "/api/tags"), (ask_apple, APPLE, None)]
    note = coder_fetch.start() if coding and not hers else None  # 11.0 bar 1: returns at once, a chat never waits on the download
    for ask, model, probe in hers + others if coding else others + hers:  # code is what hers is for
        if probe and _get(probe) is None:
            continue
        model = _ollama_default() if ask is _ask_ollama else model
        try:
            text, cut = ask([{"role": "system", "content": system}, {"role": "user", "content": question}], model)
        except urllib.error.HTTPError as e:
            body = e.read()[:300].decode("utf-8", "replace")
            sys.stderr.write(f"local model {model}: HTTP {e.code}: {body}\n")  # the chat shows a short reason, the log the whole one
            if "memory" in body.lower():
                why = (f"The big model on this Mac ({model}) is out of memory right now, so I cannot answer that. "
                       "Close something heavy and ask again.", None)  # no model answered, so no "Answered by" label
            continue
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError, TimeoutError, RuntimeError, MemoryError, ImportError) as e:
            sys.stderr.write(f"local model {model}: {type(e).__name__}: {e}\n")
            why = (WONT, None) if "unsafe content" in str(e) else why  # gui/helpers/mind.swift passes on Apple's own words
            continue
        text = re.sub(r"(?s)<think>.*?</think>", "", text).strip()
        if text.rstrip(".").upper() == "UNKNOWN":  # noise, not a question: her own honest decline, never a "please clarify"
            return None
        if text:
            return text + (" (It hit its length limit, so this is cut short.)" if cut else "") + (f"\n({note})" if note else ""), model
    note = note or (None if hers else coder_fetch.start())  # nothing here could answer, so this is when she needs it
    return why or ((REFUSED[0], None) if REFUSED else (note, None) if note else None)  # no model answered because none was let in: say why, not "I found nothing"


def labelled(llm):
    """The chat line for a fallback result: the answer with its "(Answered by X on this Mac.)" tag, or the bare
    message when no model answered (out of memory), so an error is never signed by a model."""
    text, model = llm
    return f"{text}\n(Answered by {model} on this Mac.)" if model else text


def installed():
    """Every model the local servers offer, as (ask function, model id), oMLX first."""
    omlx = (_get(OMLX + "/v1/models") or {}).get("data") or []
    ollama = (_get(OLLAMA + "/api/tags") or {}).get("models") or []
    return [(_ask_omlx, m["id"]) for m in omlx if "id" in m] + [(_ask_ollama, m["name"]) for m in ollama if "name" in m]


def ask_llm(request):
    """Ask another LLM on this Mac a question too hard for her. Takes 'name<TAB>question' (or just a question) and
    returns the answer marked with the model that gave it. A named model (qwen, llama, gemma...) is found on oMLX or
    Ollama; claude, gpt or "an llm" means the biggest one here. Nothing leaves the Mac."""
    name, _, q = request.partition("\t") if "\t" in request else ("", "", request)
    name, q = name.strip(), q.strip()
    REFUSED.clear()
    if not q:
        return 'Ask what? Say it like "ask qwen why the sky is blue".'
    if len(q) > LIMIT:
        return f"That is too long to send in one go: {len(q):,} characters, and the limit is {LIMIT:,}. Ask about one part at a time."
    if not name or ANY.match(name):
        tries = ([(_ask_own, OWN)] if _own_ready() else []) + [(_ask_omlx, MODEL), (_ask_ollama, None), (ask_apple, APPLE)]  # None: Ollama's model is looked up only if oMLX fails
    else:
        models = installed()
        tries = [(ask, m) for ask, m in models if name.lower() in m.lower()]
        if not tries:
            here = ", ".join(sorted({m for _, m in models if "embed" not in m.lower()}))
            return f"I do not have a {name} model on this Mac." + (f" Running here: {here}." if here else " Start oMLX or Ollama first.")
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": q}]
    why = "I could not reach a local model. Start oMLX or Ollama, then ask again." + (f" ({REFUSED[0]})" if REFUSED else "")
    for ask, model in tries:
        model = model or _ollama_default()
        try:
            text, cut = ask(messages, model)
        except urllib.error.HTTPError as e:
            why = f"The local model could not answer just now (error {e.code}). Try again later."
            if e.code == 404 and ask is _ask_ollama:
                why = f"The model {model} is not on this Mac yet: run ollama pull {model}, then ask again."
            continue
        except TimeoutError:  # a cold model can take minutes to load; the next ask finds it warm
            return "The local model is still loading (the first ask after a while can take minutes). Ask again in a minute."
        except (urllib.error.URLError, OSError, KeyError, IndexError, ValueError, RuntimeError, MemoryError, ImportError):
            continue
        text = re.sub(r"(?s)<think>.*?</think>", "", text).strip()
        if not text:
            return f"{model} sent back no answer."
        return f"{text}{' (It hit its length limit, so this is cut short.)' if cut else ''}\n(Answered by {model} on this Mac, not by me.)"
    return why
