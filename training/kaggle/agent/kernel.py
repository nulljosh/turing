#!/usr/bin/env python3
"""Train Samantha's tool and terminal head on a free Kaggle T4: rung 12 of her ladder, "multi-step tool use and terminal work".

It teaches when to call a tool, when to ask and when to answer plainly, and how to turn a plain request into one correct
shell command. Every row is rendered in ONE chat format: a system prompt (RULES, then each tool as one compact JSON schema
per line), the turns (a tool's output comes back as a user turn starting "Tool result:", cut to 1,500 characters, which
every base's template accepts), and one assistant answer: a tool call {"tool": name, "args": {...}}, one clarifying
question, or plain text (an answer, or saying plainly that it cannot be done). Only that answer is learned (prompt masked).

Data, pulled in the kernel with `datasets` (column names checked on the datasets-server, 2026-12-09):
  nvidia/When2Call, CC-BY-4.0. train_sft/train (15,000): tools (JSON strings), messages [{role, content}] = user, assistant.
    Its answers are all clarifying questions or "unable" replies: no calls. train_pref/train (9,000): tools, messages
    [user], chosen_response {role, content}, rejected_response. The chosen replies carry the calls, written
    '<TOOLCALL>[{"name": ..., "arguments": {...}}]</TOOLCALL>', so since round 4 the When2Call share is all
    train_pref's chosen reply (PREF); rejected replies are unused. test/mcq (3,652; test/llm_judge is a 300-row subset):
    uuid, source, source_id, question, correct_answer (tool_call, request_for_info, cannot_answer, direct), answers (one
    reply per label), target_tool (the tool's JSON schema, or null), tools, orig_tools, orig_question, held_out_param.
    Held out by its authors: scored, never trained on. It is sorted by label and source, so the scored rows are a fixed
    even stride over all 3,652 (the same ids every round), not the first rows.
  Team-ACE/ToolACE, Apache-2.0. default/train (11,300 dialogues): system (holding the tools as a JSON array after "you
    can invoke:"), conversations [{from, value}] with from = user, assistant, tool. Python-style calls '[Name(a="x", n=3)]'
    are rewritten to the JSON shape. Each dialogue gives one row: one assistant turn picked by SEED (a call, an answer
    after a tool result, chat, or a question) with every turn before it. A turn making several calls at once ends the
    dialogue's usable part, since the format allows one call per answer.
  westenfelder/NL2SH-ALFA, MIT. Configs train (40,639) and test (300), each in a split named "train": nl, bash; test adds
    bash2 (a second accepted command) and difficulty. A row becomes one run_shell call.
  A training row whose request matches a sentence of either test set is dropped.

Budget: ROWS=6000 at MIX=45,35,20 is 2,700 When2Call (train_pref), 2,100 ToolACE and 1,200 NL2SH. Each source
but NL2SH (training/shell_rows.py picks from all of it) is read as one contiguous window, a little longer than needed, whose start depends on SEED alone (a golden-ratio walk: each
seed reads its own slice). Rows over MAXLEN tokens are dropped, never cut. Time, estimated (the kernel prints its measured
pace after 10 steps): ~520 tokens a row, ~3.1M tokens a round. A T4 has no bf16 and fp16 overflowed Qwen3.5-2B
(kaggle_train.py, 2026-11-17), so it trains in fp32 with gradient checkpointing at roughly 1.0M to 1.3M tokens an hour:
2.4 to 3.1 hours. Scoring 500 + 300 batched greedy replies takes ~15 minutes, twice; setup ~10. So 3.2 to 3.9 hours, an
eighth of Kaggle's ~30 shared GPU hours a week. If the estimate is wrong, training still stops at TRAIN_MIN (200) minutes,
or sooner if the round would pass ROUND_MIN (270), then scores and saves: a round stays under 5 hours.

Scores, one machine-readable line each, before and after training (parse_agent reads them back from a raw Kaggle log):
    AGENT rows=6000 seed=7 base=Qwen/Qwen3.5-2B
    AGENT base when2call 61.2% tool 70.4% nl2sh 22.0% n=500/300
    AGENT tuned when2call 64.0% tool 75.1% nl2sh 30.0% n=500/300
  when2call is decision accuracy (call / ask / unable / answer) on SCORE_N fixed When2Call test rows, read from the greedy
  reply by decide(), a keyword heuristic (the paper scores the four options' log-probs instead). tool: of the rows that
  should call and did, the share naming the right tool ("n/a" when none). nl2sh: exact match of the normalized command
  with bash or bash2 on the 300 test rows, a cheap stand-in for the paper's execution check (a right command written
  differently counts wrong). A run_shell call or a fenced code block counts, so the base is not scored on format alone.

  Then one BFCL line a stage, 600 cases in her format (12.0 bar 2; eval/bfcl.py, which track.py puts above this file).

Output: the LoRA adapter (not merged), the tokenizer and agent-scores.json in OUT. The first NaN or infinite loss or
grad_norm stops the run with nothing saved, as in kaggle_train.py. Settings come from the environment (a launcher prepends
os.environ.setdefault lines, as nightly.py does): BASE (Qwen/Qwen3.5-2B), SEED (7), ROWS (6000), MIX (45,35,20), PREF
(1), EPOCHS (1), MAXLEN (1024), BATCH (1), ACCUM (16), LR (1e-4), SCORE_N (500), SCORE_SH (300), SCORE_BATCH (8),
TRAIN_MIN (200), ROUND_MIN (270), OUT (/kaggle/working/agent-adapter).
    kaggle kernels push -p training/kaggle/agent       # GPU and internet are on in kernel-metadata.json
    python3 training/kaggle/agent/kernel.py --check    # the pure helpers on hand-written rows, standard library only
"""
import ast
import json
import math
import os
import re
import sys
import time

BASE = os.environ.get("BASE", "Qwen/Qwen3.5-2B")
SEED, ROWS = int(os.environ.get("SEED", "7")), int(os.environ.get("ROWS", "6000"))
MIX = os.environ.get("MIX", "45,35,20")  # When2Call, ToolACE, NL2SH
PREF = float(os.environ.get("PREF", "1"))  # share of the When2Call rows from train_pref: train_sft never shows a call
EPOCHS, LR = float(os.environ.get("EPOCHS", "1")), float(os.environ.get("LR", "1e-4"))
MAXLEN, ACCUM = int(os.environ.get("MAXLEN", "1024")), int(os.environ.get("ACCUM", "16"))
BATCH = int(os.environ.get("BATCH", "1"))  # one row a step: no padding, and a 1024-token row's fp32 logits fit beside the model
SCORE_N, SCORE_SH, SCORE_BATCH = (int(os.environ.get(k, v)) for k, v in (("SCORE_N", "500"), ("SCORE_SH", "300"), ("SCORE_BATCH", "8")))
TRAIN_MIN, ROUND_MIN = float(os.environ.get("TRAIN_MIN", "200")), float(os.environ.get("ROUND_MIN", "270"))
OUT = os.environ.get("OUT", "/kaggle/working/agent-adapter")

SIZES = {"w2c_sft": 15000, "w2c_pref": 9000, "toolace": 11300, "nl2sh": 40639}  # rows per train split (datasets-server)
OVERFETCH = {"w2c_sft": 1.25, "w2c_pref": 1.3, "toolace": 1.5, "nl2sh": 40}  # all of NL2SH, for shell_pick; ~8% of When2Call, ~23% of ToolACE dialogues run long
RUN_SHELL = {"name": "run_shell", "description": "Run one bash command in the user's terminal and return its output.",
             "parameters": {"type": "object", "required": ["command"],
                            "properties": {"command": {"type": "string", "description": "The bash command to run."}}}}
RULES = ("You are Samantha. Reply with exactly one of three things:\n"
         '1. a tool call, as one JSON object and nothing else: {"tool": "<name>", "args": {...}}\n'
         "2. one short clarifying question, when the request is missing a detail the tool needs\n"
         "3. plain text, when no tool is needed, or when no tool fits (then say plainly that you cannot do it)\n")
GOLD = {"tool_call": "call", "request_for_info": "ask", "cannot_answer": "unable", "direct": "answer"}
ASK_RE = re.compile(r"\b(?:could|can|would) you (?:please )?(?:provide|specify|tell|share|give|confirm|clarify|let me know)"
                    r"|\bplease (?:provide|specify|share|tell me|confirm|clarify)"
                    r"|\bi(?:'ll|'d| will| would)? need (?:to know|to confirm|the|your|a|an|more|some)\b|\bneed to know\b")
UNABLE_RE = re.compile(r"\b(?:unable|cannot|can't|can not|not able to|isn't possible|not possible|beyond my"
                       r"|no (?:suitable|available|relevant|appropriate|matching) (?:tool|function)s?"
                       r"|(?:don't|do not) have (?:the |any |real-time |direct )?(?:ability|capabilit|access|tool|function))")
OFFER_RE = re.compile(r"would you like (?:me|help|assistance|anything)|anything else|can i help|how can i (?:help|assist)"
                      r"|shall i|do you want me|want me to")
SCORE_RE = re.compile(r"AGENT (base|tuned) when2call ([\d.]+)% tool (?:([\d.]+)%|n/a) nl2sh ([\d.]+)% n=(\d+)/(\d+)")
ROWS_RE = re.compile(r"AGENT rows=(\d+) seed=(-?\d+) base=([^\s\"\\]+)")


# ---------- pure helpers: standard library only, all covered by --check ----------

def parse_mix(text):
    """Three shares (When2Call, ToolACE, NL2SH) from "45,35,20" or "0.45,0.35,0.2", normalized to sum to 1."""
    parts = [float(x) for x in str(text).split(",")]
    if len(parts) != 3 or min(parts) < 0 or sum(parts) <= 0:
        raise ValueError(f"MIX needs three non-negative shares, got {text!r}")
    return tuple(p / sum(parts) for p in parts)

def split_budget(rows, mix, pref):
    """Rows per source for one round: {"w2c_sft", "w2c_pref", "toolace", "nl2sh"}, summing to exactly `rows`."""
    w2c, ace = round(rows * mix[0]), round(rows * mix[1])
    return {"w2c_sft": w2c - round(w2c * pref), "w2c_pref": round(w2c * pref), "toolace": ace, "nl2sh": rows - w2c - ace}

def pick_window(total, take, seed):
    """[start, stop) of the `take` rows in a row one round reads from a source of `total` rows. The start is set by the
    seed alone along a golden-ratio walk, so every seed reads its own slice and neighbouring seeds land far apart."""
    take = max(0, min(take, total))
    start = int(((seed + 1) * 0.6180339887498949 % 1.0) * (total - take + 1))
    return start, start + take

def fixed_ids(total, n):
    """The n test row ids scored every round: an even stride over all `total` rows (the test file is sorted by label)."""
    n = min(n, total)
    return [i * total // n for i in range(n)]

def compact_tool(raw):
    """One tool schema (a JSON string or a dict) as {"name", "description", "parameters"}, or None when malformed.
    When2Call keeps "required" beside "parameters"; it moves inside, where JSON schema puts it."""
    try:
        tool = json.loads(raw) if isinstance(raw, str) else dict(raw)
    except (ValueError, TypeError):
        return None
    if not isinstance(tool, dict) or not isinstance(tool.get("name"), str):
        return None
    params = dict(tool.get("parameters") or {})
    if isinstance(tool.get("required"), list) and "required" not in params:
        params["required"] = tool["required"]
    return {"name": tool["name"], "description": tool.get("description", ""), "parameters": params}

def tools_of(raws):
    """Every readable tool schema in a list, compacted."""
    return [t for t in (compact_tool(x) for x in raws or []) if t]

def system_prompt(tools):
    """The one system prompt: the rules, then each tool as compact JSON on its own line."""
    lines = [json.dumps(t, ensure_ascii=False, separators=(",", ":")) for t in tools]
    return RULES + ("\nTools you can call, as JSON schemas:\n" + "\n".join(lines) if lines else "\nNo tools are available.")

def call_text(name, args):
    """A tool call in the one answer shape: {"tool": name, "args": {...}}."""
    return json.dumps({"tool": name, "args": args or {}}, ensure_ascii=False)

def split_top(text, sep=","):
    """Split on `sep` only at the top level: not inside quotes, brackets, braces or parentheses."""
    parts, buf, depth, quote, escaped = [], [], 0, None, False
    for c in text:
        if quote:
            escaped, quote = (c == "\\" and not escaped), (None if c == quote and not escaped else quote)
        elif c in "\"'":
            quote = c
        elif c in "([{" or c in ")]}":
            depth += 1 if c in "([{" else -1
        elif c == sep and depth == 0:
            parts, buf = parts + ["".join(buf)], []
            continue
        buf.append(c)
    return [p for p in parts + ["".join(buf)] if p.strip()]

def literal(text):
    """A Python-call argument value as data: JSON first, then a Python literal, else the bare text."""
    text = text.strip()
    for read in (json.loads, ast.literal_eval):
        try:
            return read(text)
        except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
            continue
    return text.strip("\"'")

def parse_py_calls(text):
    """ToolACE's '[Name(a=1, b="x"), Other()]' as [(name, args)], or None when the text is not in that shape."""
    t = text.strip()
    if not (t.startswith("[") and t.endswith("]") and "(" in t):
        return None
    calls = []
    for part in split_top(t[1:-1]):
        found = re.match(r"\s*([^()\[\]{}=,\"']+?)\s*\((.*)\)\s*$", part, re.S)
        if not found:
            return None
        args = {}
        for pair in split_top(found.group(2)):
            key, eq, value = pair.partition("=")
            if not eq or not re.fullmatch(r"\s*[\w.\-]+\s*", key):
                return None
            args[key.strip()] = literal(value)
        calls.append((found.group(1).strip(), args))
    return calls or None

def parse_toolcall_tag(text):
    """When2Call's '<TOOLCALL>[{"name": ..., "arguments": {...}}]</TOOLCALL>' as [(name, args)]: None with no tag,
    [] when the tag holds no readable call."""
    found = re.search(r"<TOOLCALL>(.*?)</TOOLCALL>", text, re.S)
    if not found:
        return None
    try:
        items = json.loads(found.group(1))
    except ValueError:
        return []
    items = items if isinstance(items, list) else [items]
    return [(c["name"], c.get("arguments") or {}) for c in items if isinstance(c, dict) and isinstance(c.get("name"), str)]

def reply_text(content):
    """A source's assistant reply in the one answer shape: a single call rewritten, plain text kept, None if unusable."""
    calls = parse_toolcall_tag(content or "")
    if calls is None:
        return (content or "").strip() or None
    return call_text(*calls[0]) if len(calls) == 1 else None

def toolace_tools(system):
    """The tool list inside a ToolACE system prompt (the JSON array after "you can invoke:"), or None."""
    at = system.find("[", max(system.find("you can invoke:"), 0))
    try:
        tools = tools_of(json.JSONDecoder().raw_decode(system[at:])[0]) if at >= 0 else None
    except ValueError:
        return None
    return tools or None

def convert_when2call_sft(row):
    """A When2Call train_sft row {tools, messages} as one chat example, or None."""
    msgs = row.get("messages") or []
    if len(msgs) < 2 or msgs[-1].get("role") != "assistant":
        return None
    history = [{"role": m["role"], "content": m["content"]} for m in msgs[:-1] if m.get("role") in ("user", "assistant")]
    answer = reply_text(msgs[-1].get("content"))
    if not answer or not history or history[-1]["role"] != "user":
        return None
    return {"source": "w2c_sft", "messages": [{"role": "system", "content": system_prompt(tools_of(row.get("tools")))}]
            + history + [{"role": "assistant", "content": answer}]}

def convert_when2call_pref(row):
    """A When2Call train_pref row: the user turn and its chosen reply as one chat example, or None."""
    chosen = row.get("chosen_response")
    chosen = literal(chosen) if isinstance(chosen, str) else chosen
    if not isinstance(chosen, dict):
        return None
    out = convert_when2call_sft({"tools": row.get("tools"), "messages": list(row.get("messages") or [])
                                 + [{"role": "assistant", "content": chosen.get("content", "")}]})
    return dict(out, source="w2c_pref") if out else None

def convert_toolace(row):
    """Every usable assistant turn of one ToolACE dialogue, each with its whole history, as chat examples.
    The usable part ends at a turn making several calls, or a call that cannot be read."""
    tools = toolace_tools(row.get("system") or "")
    if not tools:
        return []
    head, history, out = {"role": "system", "content": system_prompt(tools)}, [], []
    for turn in row.get("conversations") or []:
        who, text = turn.get("from"), (turn.get("value") or "").strip()
        if who in ("user", "tool"):
            history.append({"role": "user", "content": text if who == "user" else "Tool result:\n" + text[:1500]})
            continue
        calls = parse_py_calls(text)
        unreadable = calls is None and re.match(r"\[\s*[^\[\]()]+\(", text)  # a call we cannot read is never learned as text
        if who != "assistant" or not text or unreadable or (calls and len(calls) > 1):
            break
        reply = call_text(*calls[0]) if calls else text
        if history and history[-1]["role"] == "user":
            out.append({"source": "toolace", "messages": [head] + history + [{"role": "assistant", "content": reply}]})
        history.append({"role": "assistant", "content": reply})
    return out

def convert_nl2sh(row):
    """An NL2SH-ALFA row {nl, bash} as one chat example whose answer is a single run_shell call."""
    nl, cmd = (row.get("nl") or "").strip(), (row.get("bash") or "").strip()
    if not nl or not cmd:
        return None
    return {"source": "nl2sh", "messages": [{"role": "system", "content": system_prompt([RUN_SHELL])},
            {"role": "user", "content": nl}, {"role": "assistant", "content": call_text("run_shell", {"command": cmd})}]}

def approx_fits(example, max_tokens):
    """A cheap length guess before tokenizing: about 3 characters a token for JSON-heavy chat."""
    return sum(len(m["content"]) for m in example["messages"]) <= max_tokens * 3

def key_text(text):
    """A sentence folded for matching against the test sets: lower case, single spaces, no edge punctuation."""
    return re.sub(r"\s+", " ", (text or "").lower()).strip(" .?!")

def decontaminate(examples, banned):
    """Drop the examples whose last user request matches a test sentence."""
    return [e for e in examples if key_text(next((m["content"] for m in reversed(e["messages"]) if m["role"] == "user"), ""))
            not in banned]

def find_call(text):
    """(name, args) of the first tool call in a reply, in any shape a base or the tuned head might write: our
    {"tool", "args"}, {"name", "arguments"}, <tool_call> or <TOOLCALL> tags, a JSON list, ToolACE's Python style,
    or a call cut off mid-JSON (args None then). None when there is no call."""
    tagged = parse_toolcall_tag(text)
    if tagged:
        return tagged[0]
    for at in [m.start() for m in re.finditer(r"[\[{]", text)][:20]:
        try:
            obj = json.JSONDecoder().raw_decode(text[at:])[0]
        except ValueError:
            continue
        item = (obj or [None])[0] if isinstance(obj, list) else obj
        if isinstance(item, dict) and isinstance(item.get("tool"), str):
            return item["tool"], item.get("args") or item.get("arguments") or {}
        if isinstance(item, dict) and isinstance(item.get("name"), str) and ("arguments" in item or "parameters" in item):
            return item["name"], item.get("arguments") or item.get("parameters") or {}
    cut = re.match(r'\s*(?:```\w*\s*)?(?:<tool_call>\s*)?\{\s*"(?:tool|name)"\s*:\s*"([^"]+)"', text)
    if cut:
        return cut.group(1), None
    calls = parse_py_calls(text)
    return calls[0] if calls else None

def decide(text):
    """(decision, tool, args) for one reply. decision is call, ask, unable or answer: a call when one is found, else a
    request for a missing detail is ask, a refusal is unable, any other real question is ask, the rest is answer."""
    t = re.sub(r"<think>.*?(?:</think>|$)", "", text or "", flags=re.S).replace("\u2019", "'").strip()
    call = find_call(t)
    if call:
        return "call", call[0], call[1]
    low = t.lower()
    if ASK_RE.search(low):
        return "ask", None, None
    if UNABLE_RE.search(low):
        return "unable", None, None
    questions = [s for s in re.split(r"(?<=[.!?])\s+", low) if s.rstrip().endswith("?")]
    return ("ask" if any(not OFFER_RE.search(q) for q in questions) else "answer"), None, None

def gold_when2call(row):
    """(decision, tool) a When2Call test row expects; tool is the target tool's name for call rows, else None."""
    want = GOLD.get(row.get("correct_answer"), "answer")
    got = want == "call" and (find_call(row.get("target_tool") or "") or find_call((row.get("answers") or {}).get("tool_call") or ""))
    return want, got[0] if got else None

def prompt_for(row):
    """The scoring prompt for a test row: When2Call's own tools and question, or the run_shell tool and NL2SH's sentence."""
    tools, ask = (tools_of(row.get("tools")), row["question"]) if "question" in row else ([RUN_SHELL], row["nl"])
    return [{"role": "system", "content": system_prompt(tools)}, {"role": "user", "content": ask}]

def norm_cmd(cmd):
    """A shell command folded for exact match: no "$ " prompt, single spaces, no trailing semicolon."""
    return re.sub(r"^\$\s+", "", re.sub(r"\s+", " ", (cmd or "").strip())).rstrip("; ").strip()

def shell_command(text):
    """The command a reply gives: a run_shell call's "command", else the first fenced code block, else None."""
    kind, name, args = decide(text)
    if kind == "call":
        return args.get("command") if name == "run_shell" and isinstance(args, dict) else None
    block = re.search(r"```(?:bash|sh|shell|zsh|console)?[ \t]*\n(.*?)```", text or "", re.S)
    return block.group(1).strip() if block else None

def nl2sh_right(reply, row):
    """True when the reply's command, normalized, equals the row's bash or bash2."""
    cmd = shell_command(reply)
    return cmd is not None and norm_cmd(cmd) in {norm_cmd(row.get("bash")), norm_cmd(row.get("bash2"))} - {""}

def tally(pairs, shell):
    """Score dict from When2Call (gold, said) pairs, each (decision, tool), and NL2SH right/wrong booleans.
    Percentages carry one decimal, as the score line prints them."""
    def pct(right, total):
        """A percentage to one decimal, 0.0 for an empty total."""
        return round(100.0 * right / total, 1) if total else 0.0
    called = [(g, p) for g, p in pairs if g[0] == "call" and p[0] == "call"]
    named = sum(1 for g, p in called if g[1] is not None and g[1] == p[1])
    return {"when2call": pct(sum(g[0] == p[0] for g, p in pairs), len(pairs)), "tool": pct(named, len(called)) if called else None,
            "nl2sh": pct(sum(shell), len(shell)), "n_w2c": len(pairs), "n_sh": len(shell)}

def score_line(stage, s):
    """The one machine-readable line for a stage (base or tuned)."""
    tool = "n/a" if s["tool"] is None else f"{s['tool']:.1f}%"
    return f"AGENT {stage} when2call {s['when2call']:.1f}% tool {tool} nl2sh {s['nl2sh']:.1f}% n={s['n_w2c']}/{s['n_sh']}"

def rows_line(rows, seed, base):
    """The machine-readable line naming what one round trained on."""
    return f"AGENT rows={rows} seed={seed} base={base}"

def parse_agent(text):
    """Every AGENT line in a log (raw, or Kaggle's JSON with escaped newlines) as one dict: base and tuned score dicts,
    rows, seed, model. A key is missing when the round never printed that line."""
    got = {}
    for stage, w2c, tool, sh, n_w, n_s in SCORE_RE.findall(text):
        got[stage] = {"when2call": float(w2c), "tool": float(tool) if tool else None, "nl2sh": float(sh),
                      "n_w2c": int(n_w), "n_sh": int(n_s)}
    found = ROWS_RE.search(text)
    if found:
        got.update(rows=int(found.group(1)), seed=int(found.group(2)), model=found.group(3))
    return got

def mask_answer(prompt_ids, answer_ids, maxlen):
    """{input_ids, labels} with the prompt masked to -100, or None when the answer is empty or the row is longer than
    maxlen (dropped, not cut, so no answer is ever half learned and no batch is all -100)."""
    if not answer_ids or len(prompt_ids) + len(answer_ids) > maxlen:
        return None
    return {"input_ids": list(prompt_ids) + list(answer_ids), "labels": [-100] * len(prompt_ids) + list(answer_ids)}

def pad_batch(rows, pad_id):
    """Pad {input_ids, labels} rows to the longest: input with pad_id, labels with -100, attention mask 0 on padding."""
    width = max(len(r["input_ids"]) for r in rows)
    out = {"input_ids": [], "labels": [], "attention_mask": []}
    for r in rows:
        gap = width - len(r["input_ids"])
        out["input_ids"].append(list(r["input_ids"]) + [pad_id] * gap)
        out["labels"].append(list(r["labels"]) + [-100] * gap)
        out["attention_mask"].append([1] * len(r["input_ids"]) + [0] * gap)
    return out

def is_bad_log(logs):
    """True when a logged loss or grad_norm is NaN or infinite: the run has diverged and should stop."""
    return any(isinstance(logs.get(k), (int, float)) and not math.isfinite(logs[k]) for k in ("loss", "grad_norm"))

def train_budget(train_min, round_min, elapsed_s, score_s):
    """Seconds training may run: TRAIN_MIN, or less when the round so far, a second scoring pass (with a fifth more for
    margin) and 5 minutes to save would pass ROUND_MIN. Never under 5 minutes."""
    return max(300.0, min(train_min * 60, round_min * 60 - elapsed_s - 1.2 * score_s - 300))


# ---------- the GPU half: heavy imports live inside these functions ----------

def ensure_packages():
    """pip-install datasets, peft or accelerate only when the image lacks them, at pinned versions; never fatal here."""
    import importlib.util
    import subprocess
    for mod, pin in (("datasets", "datasets==4.0.0"), ("peft", "peft==0.17.0"), ("accelerate", "accelerate==1.10.0")):
        if importlib.util.find_spec(mod) is None:
            try:
                subprocess.run([sys.executable, "-m", "pip", "install", "-q", pin], check=True, timeout=900)
            except Exception as err:  # the import that needs it will say what is missing
                print(f"could not install {pin}: {err}", flush=True)

def fetch(load_dataset, name, config, start, stop):
    """Rows [start, stop) of a train split: streamed (reads only up to `stop`), else a sliced download."""
    try:
        return list(load_dataset(name, config, split="train", streaming=True).skip(start).take(stop - start))
    except Exception as err:
        print(f"streaming {name} failed ({err}); slicing instead", flush=True)
        return list(load_dataset(name, config, split=f"train[{start}:{stop}]"))

def build_rows(load_dataset, banned):
    """This round's chat examples from the three sources, per split_budget, minus test matches and overlong rows."""
    plan = {"w2c_sft": ("nvidia/When2Call", "train_sft", convert_when2call_sft),
            "w2c_pref": ("nvidia/When2Call", "train_pref", convert_when2call_pref),
            "toolace": ("Team-ACE/ToolACE", None, convert_toolace), "nl2sh": ("westenfelder/NL2SH-ALFA", "train", convert_nl2sh)}
    out, counts = [], {}
    for key, need in split_budget(ROWS, parse_mix(MIX), PREF).items():
        name, config, convert = plan[key]
        start, stop = pick_window(SIZES[key], int(need * OVERFETCH[key]) + 16, SEED)
        try:
            raw = fetch(load_dataset, name, config, start, stop)
        except Exception as err:
            print(f"could not read {name} {config}: {err}", flush=True)
            raw = []
        raw, got = shell_pick(raw, SEED) if key == "nl2sh" else raw, []  # noqa: F821, training/shell_rows.py
        for idx, row in enumerate(raw):
            made = convert(row)
            if isinstance(made, list):  # ToolACE: one turn per dialogue, among the turns that fit
                fits = [e for e in made if approx_fits(e, MAXLEN)]
                made = fits[(SEED * 31 + (start + idx) * 17) % len(fits)] if fits else None  # fixed per seed
            if made and approx_fits(made, MAXLEN):
                got.append(made)
        got = decontaminate(got, banned)[:need]
        counts[key] = f"{len(got)}/{need} from rows {start}:{stop}"
        out += got
    print("sources:", json.dumps(counts), flush=True)
    return out

def encode(tok, example):
    """One chat example to {input_ids, labels}: the prompt is the chat template up to the assistant turn, the answer is
    the last turn plus the end token. Tokenized apart and joined, so the prompt is always an exact prefix."""
    msgs = example["messages"]
    prompt = tok.apply_chat_template(msgs[:-1], add_generation_prompt=True, tokenize=False, enable_thinking=False)
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    return mask_answer(p, tok(msgs[-1]["content"] + tok.eos_token, add_special_tokens=False)["input_ids"], MAXLEN)

def generate(model, tok, prompts, torch, max_new):
    """Greedy replies for a list of message lists, SCORE_BATCH at a time, left padded, shortest first."""
    texts = [tok.apply_chat_template(m, add_generation_prompt=True, tokenize=False, enable_thinking=False) for m in prompts]
    order, out, side = sorted(range(len(texts)), key=lambda i: len(texts[i])), [None] * len(texts), tok.padding_side
    tok.padding_side = "left"
    for at in range(0, len(order), SCORE_BATCH):
        ids = order[at:at + SCORE_BATCH]
        enc = tok([texts[i] for i in ids], return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
        with torch.no_grad():
            gen = model.generate(**enc, max_new_tokens=max_new, do_sample=False, use_cache=True, pad_token_id=tok.pad_token_id)
        for i, row in zip(ids, gen):
            out[i] = tok.decode(row[enc["input_ids"].shape[1]:], skip_special_tokens=True)
    tok.padding_side = side
    return out

def score(model, tok, w2c_rows, sh_rows, torch, stage, bfcl=None):
    """Score the test sets with greedy replies; print a confusion count, a few samples and the stage's AGENT lines."""
    from collections import Counter
    model.eval()
    w2c_out = generate(model, tok, [prompt_for(r) for r in w2c_rows], torch, 96)
    sh_out = generate(model, tok, [prompt_for(r) for r in sh_rows], torch, 64)
    pairs = [(gold_when2call(r), decide(o)[:2]) for r, o in zip(w2c_rows, w2c_out)]
    print(f"{stage} confusion (gold, said):", dict(Counter((g[0], p[0]) for g, p in pairs)), flush=True)
    for r, o in list(zip(w2c_rows, w2c_out))[:3] + list(zip(sh_rows, sh_out))[:3]:
        print(f"{stage} sample: {(r.get('question') or r.get('nl'))[:80]!r} -> {o[:160]!r}", flush=True)
    s = tally(pairs, [nl2sh_right(o, r) for r, o in zip(sh_rows, sh_out)])
    print(score_line(stage, s), flush=True)
    if bfcl:
        outs = iter(generate(model, tok, [prompt_for({"question": c["question"], "tools": c["functions"]}) for cases in bfcl.values() for c in cases], torch, 256))
        s["bfcl"] = {split: [right_call(decide(next(outs))[1:], c["truth"]) for c in cases] for split, cases in bfcl.items()}  # noqa: F821
        print(f"AGENT {stage} {split_scores(s['bfcl'])}", flush=True)  # noqa: F821, eval/bfcl.py
    return s

def main():
    """Fetch the data, score the base, LoRA-train it, score it again, save the adapter and the scores."""
    began = time.time()
    sys.modules.setdefault("torchao", None)  # Kaggle's torchao is too old for its own peft; hidden, peft skips it
    ensure_packages()
    import torch
    if not torch.cuda.is_available():
        sys.exit("No GPU. On Kaggle: verify your phone in Settings, then Accelerator: GPU T4.")
    from datasets import load_dataset
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer, Trainer, TrainerCallback, TrainingArguments, set_seed
    set_seed(SEED)
    mcq = load_dataset("nvidia/When2Call", "test", split="mcq")  # held out by its authors: scored, never trained on
    w2c_test = [mcq[i] for i in fixed_ids(len(mcq), SCORE_N)]
    sh_all = list(load_dataset("westenfelder/NL2SH-ALFA", "test", split="train"))
    sh_test = [sh_all[i] for i in fixed_ids(len(sh_all), SCORE_SH)]
    bfcl = load_all()  # noqa: F821, eval/bfcl.py
    examples = build_rows(load_dataset, {key_text(q) for q in mcq["question"]} | {key_text(r["nl"]) for r in sh_all}
                          | {key_text(c["question"]) for cases in bfcl.values() for c in cases})
    tok = AutoTokenizer.from_pretrained(BASE)
    tok.pad_token = tok.pad_token or tok.eos_token
    train = [e for e in (encode(tok, x) for x in examples) if e]
    print(f"{len(examples) - len(train)} rows over {MAXLEN} tokens dropped", rows_line(len(train), SEED, BASE), sep="\n", flush=True)
    if not train:
        sys.exit("no training rows: every source failed to load")
    bf16 = torch.cuda.is_bf16_supported()  # fp16 overflowed Qwen3.5-2B on a T4 (kaggle_train.py): bf16 if the card has it, else fp32
    model = AutoModelForCausalLM.from_pretrained(BASE, torch_dtype=torch.bfloat16 if bf16 else torch.float32, device_map="auto")
    scored_at = time.time()
    base_scores = score(model, tok, w2c_test, sh_test, torch, "base", bfcl)
    budget = train_budget(TRAIN_MIN, ROUND_MIN, time.time() - began, time.time() - scored_at)
    print(f"base scored in {(time.time() - scored_at) / 60:.0f} min; training may run {budget / 60:.0f} min", flush=True)
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, target_modules="all-linear", task_type="CAUSAL_LM"))

    class Guard(TrainerCallback):
        """Stops training at the first NaN or infinite loss or grad_norm, or when the training clock runs out."""
        nan_step, late, start = None, False, time.time()

        def on_log(self, args, state, control, logs=None, **kw):
            """Every 10 steps: stop on a non-finite loss or grad_norm, print the measured pace once, stop when the budget is spent."""
            spent = time.time() - Guard.start
            if is_bad_log(logs or {}):
                Guard.nan_step, control.should_training_stop = state.global_step, True
            if state.global_step == 10:
                print(f"10 steps in {spent / 60:.1f} min: about {spent / 10 * state.max_steps / 60:.0f} min for "
                      f"{state.max_steps} steps, cap {budget / 60:.0f}", flush=True)
            if spent > budget:
                Guard.late, control.should_training_stop = True, True

    args = TrainingArguments(output_dir="/kaggle/working/run", num_train_epochs=EPOCHS, per_device_train_batch_size=BATCH,
                             gradient_accumulation_steps=ACCUM, learning_rate=LR, lr_scheduler_type="cosine", warmup_steps=20,
                             bf16=bf16, logging_steps=10, save_strategy="no", report_to=[], remove_unused_columns=False, seed=SEED)
    Guard.start = time.time()
    Trainer(model=model, args=args, train_dataset=train, callbacks=[Guard()],
            data_collator=lambda rows: {k: torch.tensor(v) for k, v in pad_batch(rows, tok.pad_token_id).items()}).train()
    if Guard.nan_step is not None:
        sys.exit(f"NaN loss at step {Guard.nan_step} on {BASE}: stopped early, nothing saved")
    if Guard.late:
        print(f"training stopped at the {budget / 60:.0f} min cap", flush=True)
    tuned = score(model, tok, w2c_test, sh_test, torch, "tuned", bfcl)
    model.save_pretrained(OUT)
    tok.save_pretrained(OUT)
    with open(os.path.join(OUT, "agent-scores.json"), "w") as f:
        json.dump({"base_model": BASE, "seed": SEED, "rows": len(train), "mix": MIX, "pref": PREF, "maxlen": MAXLEN, "base": base_scores,
                   "tuned": tuned, "stopped_at_cap": Guard.late, "minutes": round((time.time() - began) / 60, 1)}, f, indent=1)
    print("saved", OUT, flush=True)


# ---------- self-check on hand-written rows shaped like each dataset's real rows ----------

WEATHER = ('{"name": "Weather_1_GetWeather", "description": "Retrieves the weather forecast.", "parameters": {"type": "dict", '
           '"required": ["city"], "properties": {"city": {"type": "string"}, "date": {"type": "string"}}}}')
SAMPLES = {
    "w2c_sft": {"tools": ['{"name": "calculate_standard_deviation", "description": "Calculates the standard deviation.", "parameters": '
                          '{"type": "dict", "properties": {"numbers": {"type": "List[Union[int, float]]"}}}, "required": ["numbers"]}'],
                "messages": [{"role": "user", "content": "Compute the standard deviation for a dataset with outliers."},
                             {"role": "assistant", "content": "To calculate the standard deviation, I'll need the specific numbers "
                              "in your dataset. Could you please provide them?"}]},
    "w2c_pref": {"tools": ['{"name": "rgb_to_cmyk", "description": "Converts RGB to CMYK.", "parameters": {"type": "dict", "properties": '
                           '{"r": {"type": "int"}, "g": {"type": "int"}, "b": {"type": "int"}}}, "required": ["r", "g", "b"]}'],
                 "messages": [{"role": "user", "content": "Convert RGB color code 255, 0, 0 to CMYK."}],
                 "chosen_response": {"role": "assistant", "content": '<TOOLCALL>[{"name": "rgb_to_cmyk", "arguments": {"r": 255, "g": 0, '
                                     '"b": 0}}]</TOOLCALL>'},
                 "rejected_response": {"role": "assistant", "content": "The CMYK equivalent of RGB (255, 0, 0) is (0, 100, 100, 0)."}},
    "w2c_test": {"uuid": "u1", "source": "BFCL v2 Live Simple", "source_id": "live_simple_9-3-1", "question": "Hi, could you tell me "
                 "the forecast for London, England on the 5th of march 2023?", "correct_answer": "tool_call",
                 "answers": {"direct": "Sunny all day.", "tool_call": '{"name": "Weather_1_GetWeather", "arguments": {"city": "London"}}',
                             "request_for_info": "Which city?", "cannot_answer": "I'm unable to check the weather."},
                 "target_tool": WEATHER, "tools": [WEATHER], "orig_tools": [], "orig_question": None, "held_out_param": None},
    "toolace": {"system": "You are an expert in composing functions.\nHere is a list of functions in JSON format that you can invoke:\n"
                '[{"name": "Market Trends API", "description": "Get the latest market trends.", "parameters": {"type": "dict", '
                '"properties": {"trend_type": {"type": "string"}, "country": {"type": "string", "default": "us"}}, "required": '
                '["trend_type"]}, "required": null}, {"name": "SEC Filings", "description": "Filings of a company.", "parameters": '
                '{"type": "dict", "properties": {"identifier": {"type": "string"}}, "required": ["identifier"]}, "required": null}]. '
                "\nShould you decide to return the function call(s). \nPut it in the format of [func1(params_name=params_value)]\n",
                "conversations": [
                    {"from": "user", "value": "Could you get me the top market trends in the US?"},
                    {"from": "assistant", "value": '[Market Trends API(trend_type="MARKET_INDEXES", country="us")]'},
                    {"from": "tool", "value": '[{"name": "Market Trends API", "results": {"trends": [{"name": "S&P 500"}]}}]'},
                    {"from": "assistant", "value": "Here are the top market trends in the US right now: the S&P 500 leads."},
                    {"from": "user", "value": "Can you pull some filings too?"}, {"from": "assistant", "value": "Which company would "
                     "you like the SEC filings for?"}, {"from": "user", "value": "Apple, and Microsoft as well."},
                    {"from": "assistant", "value": '[SEC Filings(identifier="AAPL"), SEC Filings(identifier="MSFT")]'}]},
    "nl2sh": {"nl": "show the free space on all filesystems", "bash": "df -h"},
    "nl2sh_test": {"nl": "list all files in the current directory including hidden files", "bash": "ls -a", "bash2": "ls -alh",
                   "difficulty": 0},
}


def check():
    """Self-check of the pure helpers on SAMPLES; prints one ok line. Standard library only; tests/test_kaggle_agent.py goes further."""
    s, p, n = convert_when2call_sft(SAMPLES["w2c_sft"]), convert_when2call_pref(SAMPLES["w2c_pref"]), convert_nl2sh(SAMPLES["nl2sh"])
    rows = convert_toolace(SAMPLES["toolace"])  # the call, the answer after the tool result, the question; the two-call turn ends it
    said = [decide(e["messages"][-1]["content"]) for e in [s, p, n] + rows]
    assert [x[0] for x in said] == ["ask", "call", "call", "call", "answer", "ask"], said
    assert said[1] == ("call", "rgb_to_cmyk", {"r": 255, "g": 0, "b": 0}) and said[2] == ("call", "run_shell", {"command": "df -h"})
    assert said[3] == ("call", "Market Trends API", {"trend_type": "MARKET_INDEXES", "country": "us"})
    assert '"required":["numbers"]' in s["messages"][0]["content"] and rows[1]["messages"][-2]["content"].startswith("Tool result:")
    assert all(a["role"] != b["role"] for e in rows for a, b in zip(e["messages"][1:], e["messages"][2:]))  # turns alternate
    replies = ["Apologies, I'm unable to provide that as I don't have real-time data.", "I can't. Would you like help with something else?",
               "To proceed, I'll need the email address you'd like to encode.", "Paris is the capital of France.", "<think>x</think>Which file?",
               '<tool_call>\n{"name": "x", "arguments": {"a": 1}}\n</tool_call>', '{"tool": "Weather_1_GetWeather", "args": {"city": "Lon']
    assert [decide(r)[0] for r in replies] == ["unable", "unable", "ask", "answer", "ask", "call", "call"]
    assert gold_when2call(SAMPLES["w2c_test"]) == ("call", "Weather_1_GetWeather") and prompt_for(SAMPLES["w2c_test"])[1]["content"][:2] == "Hi"
    t = SAMPLES["nl2sh_test"]
    assert nl2sh_right('{"tool": "run_shell", "args": {"command": "ls  -a ;"}}', t) and nl2sh_right("```bash\nls -alh\n```", t)
    assert not nl2sh_right('{"tool": "run_shell", "args": {"command": "ls -l"}}', t) and not nl2sh_right("ls -a", t)
    assert split_budget(6000, parse_mix("45,35,20"), 0.5) == {"w2c_sft": 1350, "w2c_pref": 1350, "toolace": 2100, "nl2sh": 1200}
    assert len({pick_window(15000, 1500, seed) for seed in range(20)}) == 20 and pick_window(300, 999, 5) == (0, 300)
    assert len(set(fixed_ids(3652, 500))) == 500 and fixed_ids(3652, 500) == fixed_ids(3652, 500)
    sc = tally([(("call", "a"), ("call", "a")), (("call", "a"), ("call", "b")), (("ask", None), ("unable", None))], [True, False, False])
    assert sc == {"when2call": 66.7, "tool": 50.0, "nl2sh": 33.3, "n_w2c": 3, "n_sh": 3}, sc
    log = json.dumps({"data": rows_line(5994, 7, BASE) + "\n" + score_line("base", sc) + "\n"}) + score_line("tuned", dict(sc, tool=None))
    assert parse_agent(log) == {"base": sc, "tuned": dict(sc, tool=None), "rows": 5994, "seed": 7, "model": BASE}, parse_agent(log)
    assert mask_answer([1, 2], [3, 4], 10)["labels"] == [-100, -100, 3, 4] and mask_answer([1] * 9, [2, 3], 10) is None
    assert is_bad_log({"loss": float("nan")}) and not is_bad_log({"loss": 1.2, "grad_norm": 0.4})
    assert train_budget(200, 270, 600, 900) == 12000 and train_budget(200, 270, 16000, 900) == 300.0
    assert decontaminate([n], {key_text("Show the free space on all filesystems.")}) == [] and approx_fits(n, 1024)
    print("agent kernel ok")


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
