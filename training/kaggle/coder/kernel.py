#!/usr/bin/env python3
"""Train Samantha's coder on a free Kaggle T4: one QLoRA round on Qwen3-4B, scored on HumanEval+ and MBPP+ before and after.

Rung 11 of her ladder is "a real coder that passes tests". The 8 GB Mac froze twice loading models, so coder training runs
here, on Kaggle's free GPU (T4 16 GB, internet on, about 30 GPU hours a week shared with the other tracks). One round must
finish in under 5 hours; Kaggle kills a session at 9. Push it with `kaggle kernels push -p training/kaggle/coder`.

What one round does, in order:
1. pip-installs only what the Kaggle image lacks (bitsandbytes, evalplus and evalplus's light runtime modules), pinned,
   quietly and with --no-deps, so nothing replaces the image's torch or transformers. A pin that fails is retried unpinned.
2. Loads HumanEval+ (164 tasks) and MBPP+ (378) through evalplus and builds a 10-word overlap filter from their prompts
   (docs/TRAINING-DATA.md asks for a decontamination pass before every round).
3. Since round 6, no generic rows (ROWS=0): she learns her own answers that pass their tests. Since round 7 they come from
   the practice round (training/practice.py, training/kaggle/practice); without one she samples here as round 6 did
   (training/self_rows.py, SELF_MIN minutes). With ROWS set, streams this round's rows from Hugging Face with `datasets` (streaming=True, then skip and take: nothing is stored,
   no source is read past the end of this round's slice):
       OpenCoder-LLM/opc-sft-stage2, educational_instruct   MIT      118,278 rows   35 percent of ROWS
       OpenCoder-LLM/opc-sft-stage2, package_instruct       MIT      170,943 rows   30 percent
       bigcode/self-oss-instruct-sc2-exec-filter-50k        ODC-By    50,661 rows   35 percent
   Each source is cut into slices of its share, laid end to end. SEED k reads slice k (wrapping after the last whole
   slice), so different seeds see different, non-overlapping rows and the same seed always sees the same ones. At
   ROWS=3000 self-oss (1,050 a round) wraps after 48 seeds, educational after 112, package after 189. A stream still
   reads the rows before its slice, so a late seed reads more of a source, never more than the whole of it.
   evol_instruct is left out: it is the split most likely to hold MBPP-like prompts.
   Rows overlapping a benchmark prompt are dropped, then rows over MAXLEN tokens (dropped whole, never cut).
   Then FIX_ROWS rows in her own `samantha code` format: a function from the far end of educational_instruct broken by
   one token its asserts catch, her system prompt with the files, and the whole fixed file in a --- block; every 4th
   is a build row instead (only the tests in the folder, the task, her reply writing the whole module).
4. Loads BASE in 4-bit (bitsandbytes NF4, double quant, fp16 compute: a T4 has no bf16) on the first GPU.
5. Scores the base and prints its CODER line (see Scoring).
6. Trains a LoRA (r=RANK, alpha 2*RANK, dropout 0.05, every linear layer) for one pass: AdamW at LR, cosine with a
   short warmup, micro-batches of MICRO similar-length rows, ACCUM micro-batches a step, fp16 autocast with a loss
   scaler, gradient checkpointing. The prompt is masked: only the assistant's answer is learned. The first NaN loss
   stops the round, says so, saves nothing and exits non-zero, as kaggle_train.py does. Training also stops at a
   deadline that keeps the tuned score and the save inside BUDGET_MIN.
7. Scores the tuned model the same way, then saves the LoRA adapter (not a merged model) and scores.json to OUT
   (/kaggle/working/coder-adapter), so the best round can be fetched from its Kaggle version later.

Scoring: evalplus (Apache-2.0), greedy, one sample a task, pass@1 on base plus extra tests (the "+" score). The prompt is
the one evalplus builds for chat models (its instruction prefix, then the reply opened with its response prefix and
```python); generation stops at evalplus's stop strings and the code goes through evalplus's sanitizer. evalplus's own
evaluator runs the code in a child process: a sandboxed process per task, per-test time limits of max(1 s, 4x the
reference solution's time), a 60 s cap a task and a 4 GB memory limit (its defaults; EVALPLUS_TIMEOUT_PER_TASK is not
set because evalplus 0.3.1 compares it unparsed). The default is the full sets. EVAL_N=k scores a fixed subset instead:
ids sorted by task number, every (total/k)-th one, the same ids every round, and the line says "subset of 164/378".

Printed lines, one of each (numbers made up; parse_log reads them, raw or JSON-escaped as in a Kaggle log):
    CODER rows=5873 seed=0 base=Qwen/Qwen3-4B-Instruct-2507
    CODER base humaneval+ 61.0% mbpp+ 55.3% n=164/378
    CODER train rows=5873 steps=368/368 tokens=3712345 minutes=152.4 tok/s=406 stop=done
    CODER tuned humaneval+ 62.2% mbpp+ 56.1% n=164/378
rows= counts rows kept after the filters, the train line's rows= those trained before any stop. n/a marks a dataset
evalplus could not score. stop= is done, deadline or nan; a NaN round prints "CODER stopped: ..." and no tuned line.

Time: round 1 (2026-12-09) trained 5,265 rows in 65.6 min at 477 tok/s, the whole round about 3 hours. FIX_ROWS
fix-a-bug rows (training/fix_rows.py, put above this file by track.py) add a few minutes of test runs and their tokens.
Deadline guard: training stops by start + BUDGET_MIN (285) - 1.25 x the base scoring time - 10 min, so a slow round
trains fewer rows instead of passing 5 hours. SCORE_BASE=0 skips the base pass (constant for a fixed base) and keeps
45 min back for the tuned pass instead.

Settings come from the environment. A script kernel has none of its own, so a launcher prepends os.environ.setdefault
lines, as training/kaggle/nightly.py does for the picker:
    BASE (Qwen/Qwen3-4B-Instruct-2507, Apache-2.0)   REVISION (the newest)   SEED (0)    ROWS (0)    MAXLEN (1536)   LR (2e-5)   RANK (16)
    THINK (0; reasoning tokens, for a base that reasons first)   MICRO (2)   ACCUM (8)   EVAL_N (0 = full)   GEN_BATCH (16)   GEN_MAX (512)   BUDGET_MIN (285)   SCORE_BASE (1)
    COMPUTE (fp16; fp32 if fp16 goes NaN)   OUT (/kaggle/working/coder-adapter)

Untested on a real GPU until it runs on Kaggle: the installs, the 4-bit load, generation speed, fp16 stability for
Qwen3-4B (round 1 ran Phi-4-mini), the training throughput behind ROWS, and evalplus inside the image are all unverified. Every pure helper
here imports nothing heavy, so the check below runs with the standard library alone and never loads a model:

    python3 training/kaggle/coder/kernel.py --check
"""
import functools
import json
import math
import os
import random
import re
import shutil
import sys
import time

# Qwen3-4B-Instruct-2507 since 2026-12-09: on eval/app_bench.py, the test of coding in her own harness, it passed 9 of 10
# against Phi-4-mini's 5 of 11 (Qwen2.5-Coder-3B, what she ships today: 6 to 8). Round 1 trained Phi-4-mini.
BASE = os.environ.get("BASE", "Qwen/Qwen3-4B-Instruct-2507")
REVISION = os.environ.get("REVISION") or None
SEED = int(os.environ.get("SEED", "0"))
ROWS = int(os.environ.get("ROWS", "0"))  # other models' answers, 3,000 a round until round 5: rounds 2 to 4 came out flat
# (HumanEval+ down 8 to 11 tasks, MBPP+ up 6 or 7): their terse code taught her to drop her comments and edge cases, so training/self_rows.py's own passing answers take their place
THINK = int(os.environ.get("THINK", "0"))  # reasoning tokens before an answer, for a base that reasons first: longer rows, no dataset fixes, and GitHub does the scoring
MAXLEN = int(os.environ.get("MAXLEN", str(1536 + THINK)))  # 1024 until her fix rows: her prompt and two files run about 900 tokens
FIX_ROWS = int(os.environ.get("FIX_ROWS", "0" if THINK else "2000"))
# 2e-5, not 1e-4: round 1 (seed 200, 2026-12-09) at 1e-4 took Phi-4-mini's HumanEval+ from 67.1 to 59.8 percent with
# MBPP+ flat (54.8 to 55.3): an instruct model this tuned forgets at a hot rate. One change a round, so the next
# round says whether the rate was it.
LR = float(os.environ.get("LR", "2e-5"))
RANK = int(os.environ.get("RANK", "16"))
MICRO = int(os.environ.get("MICRO", "2"))
ACCUM = int(os.environ.get("ACCUM", "8"))  # 16 rows a step
EVAL_N = int(os.environ.get("EVAL_N", "0"))  # 0 scores the full sets
GEN_BATCH = int(os.environ.get("GEN_BATCH", "16"))
GEN_MAX = int(os.environ.get("GEN_MAX", "512"))
BUDGET_MIN = float(os.environ.get("BUDGET_MIN", "285"))
SCORE_BASE = os.environ.get("SCORE_BASE", "1") != "0"
COMPUTE = os.environ.get("COMPUTE", "fp16")
OUT = os.environ.get("OUT", "/kaggle/working/coder-adapter")
WORK = os.path.dirname(OUT) or "."
WARMUP, LOG_EVERY, EVAL_TIMEOUT = 20, 10, 1800

SOURCES = (  # (name, Hugging Face id, config, share of ROWS, rows in its train split per datasets-server, 2026-12-09)
    ("opc-edu", "OpenCoder-LLM/opc-sft-stage2", "educational_instruct", 0.35, 118_278),
    ("opc-pkg", "OpenCoder-LLM/opc-sft-stage2", "package_instruct", 0.30, 170_943),
    ("self-oss", "bigcode/self-oss-instruct-sc2-exec-filter-50k", None, 0.35, 50_661),
)
ASK_KEYS = ("instruction", "prompt", "question")
ANSWER_KEYS = ("output", "response", "answer")
PINS = (  # (module, pip spec): installed only when the module is missing; every version checked on PyPI 2026-12-09
    ("bitsandbytes", "bitsandbytes==0.50.2"), ("peft", "peft==0.17.1"), ("evalplus", "evalplus==0.3.1"),
    ("wget", "wget==3.2"), ("tempdir", "tempdir==0.7.1"), ("appdirs", "appdirs==1.4.4"), ("termcolor", "termcolor==2.4.0"),
    ("fire", "fire==0.7.1"), ("tree_sitter", "tree-sitter==0.23.2"), ("tree_sitter_python", "tree-sitter-python==0.23.6"),
    ("rich", "rich==13.9.4"), ("psutil", "psutil==6.1.1"), ("tqdm", "tqdm==4.67.1"),
)
# evalplus's chat prompt (evalplus/codegen.py and provider/utility.py, 0.3.1), kept word for word so scores compare
INSTRUCTION_PREFIX = "Please provide a self-contained Python script that solves the following problem in a markdown code block:"
RESPONSE_PREFIX = "Below is a Python script with a self-contained function that solves the problem and passes corresponding tests:"
SPLITTER = "-[[]]-this-is-really-our-highest-priority-[[]]-"
STOPS = ("\n```", "\nif __name__", "\ndef main(", "\nprint(")  # evalplus's chat-model stops, closing fence without its newline

RUN_RE = re.compile(r"CODER rows=(\d+) seed=(\d+) base=((?:[^\s\"\\]|\\/)+)")
SCORE_RE = re.compile(r"CODER (base|tuned) humaneval\+ (n/a|\d+(?:\.\d+)?%) mbpp\+ (n/a|\d+(?:\.\d+)?%) "
                      r"n=(\d+)/(\d+)(?: subset of (\d+)/(\d+))?")
TRAIN_RE = re.compile(r"CODER train rows=(\d+) steps=(\d+)/(\d+) tokens=(\d+) minutes=([\d.]+) tok/s=(\d+) stop=(done|deadline|nan)")


# ---- pure helpers: standard library only, covered by --check and tests/test_kaggle_coder.py ----

def split_rows(total, shares):
    """Split total rows across sources by share: whole numbers that add up to total, the largest remainders rounded up."""
    raw = [total * s / sum(shares) for s in shares]
    out = [int(r) for r in raw]
    for i in sorted(range(len(raw)), key=lambda i: (out[i] - raw[i], i))[: total - sum(out)]:
        out[i] += 1
    return out


def slice_for(seed, n, size):
    """[start, end) of the rows a seed reads from a source of `size` rows: slices of n laid end to end, seed k takes slice
    k, and seeds wrap after the last whole slice, so a slice never runs off the end and two seeds in a lap never overlap."""
    if n <= 0 or size <= 0:
        return 0, 0
    start = (seed % max(1, size // n)) * n
    return start, min(start + n, size)


def to_messages(row):
    """A dataset row as a [user, assistant] chat, or None when either side is missing or blank. opc-sft-stage2 rows
    carry instruction and output, self-oss-instruct rows instruction and response."""
    ask = next((row[k].strip() for k in ASK_KEYS if isinstance(row.get(k), str) and row[k].strip()), None)
    answer = next((row[k].strip() for k in ANSWER_KEYS if isinstance(row.get(k), str) and row[k].strip()), None)
    if ask is None or answer is None:
        return None
    return [{"role": "user", "content": ask}, {"role": "assistant", "content": answer}]


def mask_prompt(prompt_ids, full_ids):
    """Labels for one row: the prompt's tokens are -100 (ignored by the loss), the answer after them is learned.
    Raises ValueError when the prompt is not a prefix of the full row."""
    if list(full_ids[:len(prompt_ids)]) != list(prompt_ids):
        raise ValueError("prompt is not a prefix of the full text")
    return [-100] * len(prompt_ids) + list(full_ids[len(prompt_ids):])


def build_example(prompt_ids, full_ids, maxlen):
    """{input_ids, labels} for one row, or None when it is over maxlen tokens or has no answer tokens. A long row is
    dropped whole, never cut: half a program teaches the wrong thing."""
    if len(full_ids) > maxlen or len(full_ids) <= len(prompt_ids):
        return None
    return {"input_ids": list(full_ids), "labels": mask_prompt(prompt_ids, full_ids)}


def encode(tok, chat, maxlen):
    """One [user, assistant] chat to a training example through the tokenizer's chat template (the prompt is everything up
    to the assistant turn), or None when it is dropped. Falls back to prompt + answer + eos when the template does not
    render the prompt as a prefix of the whole chat."""
    prompt = tok.apply_chat_template(chat[:-1], add_generation_prompt=True, tokenize=False)
    full = tok.apply_chat_template(chat, tokenize=False)
    if not full.startswith(prompt):
        full = prompt + chat[-1]["content"] + tok.eos_token
    p = tok(prompt, add_special_tokens=False)["input_ids"]
    f = tok(full, add_special_tokens=False)["input_ids"]
    try:
        return build_example(p, f, maxlen)
    except ValueError:
        return None


def pad_batch(rows, pad_id):
    """Pad {input_ids, labels} rows to the longest one: inputs with pad_id, labels with -100, attention mask 0 on padding."""
    width = max(len(r["input_ids"]) for r in rows)
    out = {"input_ids": [], "labels": [], "attention_mask": []}
    for r in rows:
        gap = width - len(r["input_ids"])
        out["input_ids"].append(list(r["input_ids"]) + [pad_id] * gap)
        out["labels"].append(list(r["labels"]) + [-100] * gap)
        out["attention_mask"].append([1] * len(r["input_ids"]) + [0] * gap)
    return out


def length_batches(lengths, size, seed, window=64):
    """Micro-batches of row indices with similar lengths, so little of a batch is padding: shuffle with seed, sort each
    window of size*window rows by length, cut into batches of `size`, shuffle the batch order. Each index appears once."""
    rng = random.Random(seed)
    idx = list(range(len(lengths)))
    rng.shuffle(idx)
    batches = []
    for i in range(0, len(idx), size * window):
        chunk = sorted(idx[i:i + size * window], key=lambda j: lengths[j])
        batches += [chunk[k:k + size] for k in range(0, len(chunk), size)]
    rng.shuffle(batches)
    return batches


def ngrams(text, n=10):
    """The set of n-word shingles in text (lowercase letters, digits and underscores), the unit of the overlap filter."""
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def overlaps(text, grams, n=10):
    """True when text shares any n-word shingle with the benchmark prompts in grams."""
    return not grams.isdisjoint(ngrams(text, n))


def eval_prompt(render, task_prompt):
    """The prompt evalplus itself builds for a chat model (make_raw_chat_prompt): the task fenced after its instruction
    prefix, then the assistant turn opened with its response prefix and ```python. render(chat) is the chat template as
    text; the turn is rendered with a marker in it and cut at the marker, so the model continues inside the code block."""
    user = f"{INSTRUCTION_PREFIX}\n```\n{task_prompt.strip()}\n```\n"
    reply = f"{RESPONSE_PREFIX}\n```python\n{SPLITTER}\n```\n"
    return render([{"role": "user", "content": user}, {"role": "assistant", "content": reply}]).split(SPLITTER)[0]


def cut_code(text):
    """The generated code up to the first stop string (closing fence, main guard, main(), top-level print), as evalplus cuts it."""
    hits = [i for i in (text.find(s) for s in STOPS) if i != -1]
    return text[:min(hits)] if hits else text


def pick_ids(ids, n):
    """The task ids to score: all of them for n <= 0 or n >= len(ids), else a fixed subset of n spread over the whole
    set (sorted by the number ending each id, every len/n-th). It depends only on the ids, so every round scores the same ones."""
    ids = sorted(ids, key=lambda t: (int(re.search(r"\d*$", t).group() or 0), t))
    if n <= 0 or n >= len(ids):
        return ids
    return [ids[int(i * len(ids) / n)] for i in range(n)]


def passed_ids(results):
    """Task ids whose first sample passed both the base and the extra tests in an evalplus *_eval_results.json (the "+"
    pass@1). Anything unreadable counts as no passes."""
    out = set()
    for task_id, runs in ((results or {}).get("eval") or {}).items():
        if isinstance(runs, list) and runs and runs[0].get("base_status") == runs[0].get("plus_status") == "pass":
            out.add(task_id)
    return out


def score_line(stage, scores, totals=None):
    """The machine-readable line for one stage, e.g. "CODER base humaneval+ 41.5% mbpp+ 52.0% n=164/378". scores maps
    "humaneval" and "mbpp" to (percent or None, tasks scored); None prints n/a. totals (the full set sizes) is given only
    for a subset and adds "subset of 164/378"."""
    (he, nh), (mb, nm) = scores.get("humaneval", (None, 0)), scores.get("mbpp", (None, 0))
    show = lambda pct: "n/a" if pct is None else f"{pct:.1f}%"  # noqa: E731
    line = f"CODER {stage} humaneval+ {show(he)} mbpp+ {show(mb)} n={nh}/{nm}"
    return line + (f" subset of {totals['humaneval']}/{totals['mbpp']}" if totals else "")


def parse_score_line(text):
    """The first score line in text as {stage, humaneval, mbpp, n, of}: percents (None for n/a), n the tasks scored per
    dataset, of the full set sizes for a subset (else None). None when text holds no score line."""
    found = SCORE_RE.search(text.replace("\\/", "/"))
    if not found:
        return None
    pct = [None if s == "n/a" else float(s[:-1]) for s in (found[2], found[3])]
    return {"stage": found[1], "humaneval": pct[0], "mbpp": pct[1], "n": (int(found[4]), int(found[5])),
            "of": (int(found[6]), int(found[7])) if found[6] else None}


def run_line(rows, seed, base):
    """The line naming the round: rows kept after the filters, the seed and the base model."""
    return f"CODER rows={rows} seed={seed} base={base}"


def train_line(stats, stop):
    """The line summing up training: rows and optimizer steps done, tokens seen, minutes, throughput and why it stopped."""
    minutes = (time.time() - stats["start"]) / 60
    rate = stats["tokens"] / max(1.0, minutes * 60)
    return (f"CODER train rows={stats['rows']} steps={stats['steps']}/{stats['total']} tokens={stats['tokens']} "
            f"minutes={minutes:.1f} tok/s={rate:.0f} stop={stop}")


def parse_log(text):
    """Every CODER line in a kernel log (plain, or JSON-escaped as `kaggle kernels output` saves it), the last of each
    kind winning: {"run": {rows, seed, base}, "base": ..., "tuned": ..., "train": {...}}, None for a line not printed."""
    text = text.replace("\\/", "/")
    got = {"run": None, "base": None, "tuned": None, "train": None}
    for m in RUN_RE.finditer(text):
        got["run"] = {"rows": int(m[1]), "seed": int(m[2]), "base": m[3]}
    for m in SCORE_RE.finditer(text):
        got[m[1]] = parse_score_line(m[0])
    for m in TRAIN_RE.finditer(text):
        got["train"] = {"rows": int(m[1]), "steps": int(m[2]), "total": int(m[3]), "tokens": int(m[4]),
                        "minutes": float(m[5]), "tok_s": int(m[6]), "stop": m[7]}
    return got


def bad_loss(value):
    """True when a loss is NaN or infinite: the run has diverged and every further step only burns quota."""
    return not math.isfinite(value)


def train_deadline(start, budget_min, eval_seconds):
    """The wall-clock time training must stop by so the tuned score and the save still fit in budget_min: the base
    scoring time plus 25 percent (the adapter slows generation a little) plus 10 minutes, kept back from the budget."""
    return start + budget_min * 60 - (eval_seconds * 1.25 + 600)


def missing(pins, has):
    """The pip specs of the pinned packages whose module is missing (has(module) says whether it imports)."""
    return [spec for module, spec in pins if not has(module)]


# ---- the GPU round: everything below runs on Kaggle only ----

def install():
    """pip-install what the Kaggle image lacks, quietly and with --no-deps (evalplus's declared deps would pull openai,
    anthropic, google-generativeai and a second transformers into the image). A failed batch is retried one package at a
    time, then unpinned. Never fatal: a package still missing fails later with its own error."""
    import importlib
    import importlib.util
    import subprocess
    need = missing(PINS, lambda m: importlib.util.find_spec(m) is not None)
    if not need:
        return
    pip = [sys.executable, "-m", "pip", "install", "-q", "--no-deps"]
    try:
        if subprocess.run(pip + need, capture_output=True, timeout=900).returncode:
            for spec in need:
                if subprocess.run(pip + [spec], capture_output=True, timeout=600).returncode:
                    subprocess.run(pip + [spec.split("==")[0]], capture_output=True, timeout=600)
    except (OSError, subprocess.SubprocessError) as e:
        print("pip install failed:", e, flush=True)
    importlib.invalidate_caches()
    print("installed:", " ".join(need), flush=True)


def versions(names):
    """name=version for each installed package, for the log ("-" when one is missing)."""
    from importlib import metadata
    out = []
    for name in names:
        try:
            out.append(f"{name}={metadata.version(name)}")
        except Exception:  # log only: a missing or broken package must not stop the round
            out.append(f"{name}=-")
    return " ".join(out)


def load_problems():
    """HumanEval+ and MBPP+ from evalplus at its default versions (164 and 378 tasks), keyed by its dataset names."""
    from evalplus.data import get_human_eval_plus, get_mbpp_plus
    return {"humaneval": get_human_eval_plus(), "mbpp": get_mbpp_plus()}


def fetch_rows(seed, total, grams):
    """This round's chats: each source's slice for seed, streamed, minus malformed rows and rows overlapping a benchmark
    prompt. A source that fails is logged and skipped, so one outage does not sink the round. Returns (chats, report)."""
    from datasets import load_dataset
    chats, report = [], []
    if total <= 0:
        return chats, report
    for (name, repo, config, _, size), n in zip(SOURCES, split_rows(total, [s[3] for s in SOURCES])):
        start, end = slice_for(seed, n, size)
        kept = dirty = bad = 0
        try:
            for row in load_dataset(repo, config, split="train", streaming=True).skip(start).take(end - start):
                chat = to_messages(row)
                if chat is None:
                    bad += 1
                elif overlaps(chat[0]["content"] + "\n" + chat[1]["content"], grams):
                    dirty += 1
                else:
                    chats.append(chat)
                    kept += 1
        except Exception as e:  # network, a renamed config, a schema change: log it and train on the other sources
            print(f"source {name} failed: {type(e).__name__}: {e}", flush=True)
        report.append(f"{name}[{start}:{end}] kept {kept}, benchmark overlap {dirty}, malformed {bad}")
        print("data", report[-1], flush=True)
    return chats, report


def load_model(torch):
    """BASE in 4-bit NF4 with double quantization and fp16 compute (fp32 for COMPUTE=fp32) on the first GPU, and its
    tokenizer, padding on the left for batched generation (training pads its own batches)."""
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig
    dtype = torch.float32 if COMPUTE == "fp32" else torch.float16
    quant = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True,
                               bnb_4bit_compute_dtype=dtype)
    kw = {"revision": REVISION, "quantization_config": quant, "device_map": {"": 0}, "dtype": dtype}
    model = "looped" in globals() and looped(torch, BASE, **kw) or AutoModelForCausalLM.from_pretrained(BASE, **kw)  # noqa: F821, training/looped.py
    tok = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
    tok.pad_token = tok.pad_token or tok.eos_token
    tok.padding_side = "left"
    return model, tok


def autocast(torch):
    """fp16 autocast on the GPU, the same for training and scoring; a no-op context for COMPUTE=fp32."""
    return torch.autocast("cuda", dtype=torch.float16, enabled=COMPUTE != "fp32")


def generate_batch(model, tok, prompts, torch):
    """Greedy completions for one batch of prompt texts. Each row stops at evalplus's stop strings when this transformers
    supports stop_strings, else at the end-of-turn token or GEN_MAX tokens (cut_code trims the rest)."""
    enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to("cuda:0")
    kw = {"max_new_tokens": GEN_MAX, "do_sample": False, "use_cache": True, "pad_token_id": tok.pad_token_id}
    with torch.no_grad(), autocast(torch):
        try:
            ids = model.generate(**enc, stop_strings=list(STOPS), tokenizer=tok, **kw)
        except (TypeError, ValueError):
            ids = model.generate(**enc, **kw)
    return tok.batch_decode(ids[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)


def generate(model, tok, prompts, torch):
    """Greedy completions for every prompt, in batches of GEN_BATCH, longest prompts first. A batch that runs out of
    memory is redone one prompt at a time; a single prompt that still does not fit gets an empty answer (a fail)."""
    model.eval()
    order = sorted(range(len(prompts)), key=lambda i: -len(prompts[i]))
    out = [""] * len(prompts)
    for b in range(0, len(order), GEN_BATCH):
        idx = order[b:b + GEN_BATCH]
        try:
            texts = generate_batch(model, tok, [prompts[i] for i in idx], torch)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            texts = [one_prompt(model, tok, prompts[i], torch) for i in idx]
        for i, text in zip(idx, texts):
            out[i] = text
    return out


def one_prompt(model, tok, prompt, torch):
    """One prompt on its own after a batch ran out of memory; an empty answer (a fail) when even that does not fit."""
    try:
        return generate_batch(model, tok, [prompt], torch)[0]
    except torch.cuda.OutOfMemoryError:
        torch.cuda.empty_cache()
        return ""


def own_answers(model, tok, torch, tasks):
    """Her sampled replies for a batch of tasks (self_rows.sample); a batch that runs out of memory answers nothing."""
    try:
        return sample(model, tok, tasks, torch, SELF_TRIES)  # noqa: F821, self_rows.py
    except torch.cuda.OutOfMemoryError:
        torch.cuda.empty_cache()
        return [[""] for _ in tasks]


def clean(text, entry_point):
    """The code evalplus would score: cut at the stop strings, then evalplus's sanitizer (keeps imports and what the entry
    point needs, drops stray example calls). Falls back to the plain cut when the sanitizer is unavailable or fails."""
    code = cut_code(text)
    try:
        from evalplus.sanitize import sanitize
        return sanitize(code, entrypoint=entry_point)
    except Exception:  # tree-sitter missing or a parse it cannot handle: score the unsanitized code
        return code


def run_evalplus(dataset, stage, problems, solutions):
    """Run evalplus's own evaluator on the solutions in a child process (its sandbox and time limits, see the module
    docstring). Tasks outside a subset get an empty solution, which fails at once, because evalplus insists on a sample
    for every task. Returns the parsed *_eval_results.json, or None when it did not finish."""
    import subprocess
    folder = os.path.join(WORK, f"eval-{stage}-{dataset}")
    os.makedirs(folder, exist_ok=True)
    samples = os.path.join(folder, "samples.jsonl")
    result = samples.replace(".jsonl", "_eval_results.json")
    if os.path.exists(result):
        os.remove(result)  # evalplus would load a stale result instead of scoring
    with open(samples, "w") as f:
        f.writelines(json.dumps({"task_id": t, "solution": solutions.get(t, "")}) + "\n" for t in problems)
    cmd = [sys.executable, "-m", "evalplus.evaluate", "--dataset", dataset, "--samples", samples,
           "--parallel", str(os.cpu_count() or 2)]
    try:
        done = subprocess.run(cmd, capture_output=True, text=True, timeout=EVAL_TIMEOUT, stdin=subprocess.DEVNULL)
        if done.returncode:
            print(f"evalplus {dataset} exited {done.returncode}: {done.stderr[-600:]}", flush=True)
    except subprocess.TimeoutExpired:
        print(f"evalplus {dataset} ran past {EVAL_TIMEOUT} s", flush=True)
    try:
        with open(result) as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def score(stage, model, tok, problems, torch):
    """Score one stage: one greedy solution per task (pass@1), run by evalplus. Prints and returns the CODER line."""
    render = functools.partial(tok.apply_chat_template, tokenize=False)
    scores, totals = {}, {}
    for name, probs in {} if THINK else problems.items():  # evalplus opens her reply inside a code block, which skips the reasoning: .github/workflows/code.yml scores those
        began, ids = time.time(), pick_ids(list(probs), EVAL_N)
        totals[name] = len(probs)
        texts = generate(model, tok, [eval_prompt(render, probs[t]["prompt"]) for t in ids], torch)
        solutions = {t: clean(text, probs[t]["entry_point"]) for t, text in zip(ids, texts)}
        results = run_evalplus(name, stage, probs, solutions)
        passed = passed_ids(results) & set(ids)
        scores[name] = (None if results is None else 100.0 * len(passed) / len(ids), len(ids))
        print(f"{stage} {name}+: {len(passed)}/{len(ids)} in {(time.time() - began) / 60:.1f} min", flush=True)
    line = score_line(stage, scores, totals if any(scores[n][1] < totals[n] for n in scores) else None)
    print(line, flush=True)
    return line


def long_loss(model, t, torch):
    """The mean loss over the learned tokens, a slice at a time: the word scores of a 5,000-token row do not fit a T4 all at once."""
    from torch.utils.checkpoint import checkpoint
    net = model.get_base_model()
    hidden, labels = net.model(input_ids=t["input_ids"], attention_mask=t["attention_mask"]).last_hidden_state[:, :-1], t["labels"][:, 1:]
    learned = labels != -100

    def part(h, y):
        """The summed loss of one slice."""
        return torch.nn.functional.cross_entropy(net.lm_head(h).float(), y, reduction="sum")
    h, y = hidden[learned], labels[learned]
    return sum(checkpoint(part, a, b, use_reentrant=False) for a, b in zip(h.split(512), y.split(512))) / max(1, len(y))


def add_up(params, counts, torch):
    """Every card's gradients summed into all of them, and the same for counts, whose sums are returned. The cards then
    hold the same numbers, so they take the same step, skip the same overflow and stop at the same moment."""
    flat = torch.cat([(torch.zeros_like(p) if p.grad is None else p.grad).flatten() for p in params] + [params[0].new_tensor(counts)]).cpu()
    torch.distributed.all_reduce(flat)
    for p, part in zip(params, flat.split([p.numel() for p in params] + [len(counts)])):
        p.grad = part.view_as(p).to(p.device)
    return flat[-len(counts):].tolist()


def train(model, tok, examples, torch, deadline, card=0, cards=1):
    """One pass of QLoRA SFT over examples: AdamW on the LoRA weights, cosine schedule with warmup, fp16 autocast with a
    loss scaler, clipped gradients. With several cards each takes its share of every step's micro-batches. Returns (stop,
    stats); stop is "nan" at the first non-finite loss, "deadline" when time runs out, else "done". A micro-batch that
    runs out of memory is skipped with what its card had gathered for that step."""
    from transformers import get_cosine_schedule_with_warmup
    params = [p for p in model.parameters() if p.requires_grad]
    opt = torch.optim.AdamW(params, lr=LR, weight_decay=0.0)
    batches = length_batches([len(e["input_ids"]) for e in examples], MICRO, SEED)
    batches, each = batches[:max(1, len(batches) // cards) * cards][card::cards], max(1, ACCUM // cards)
    total = max(1, math.ceil(len(batches) / each))
    sched = get_cosine_schedule_with_warmup(opt, min(WARMUP, total // 10 + 1), total)
    scaler = torch.amp.GradScaler("cuda", enabled=COMPUTE != "fp32")  # bitsandbytes 0.50 needs torch 2.4+, which has it
    stats, mine = {"rows": 0, "steps": 0, "total": total, "tokens": 0, "oom": 0, "start": time.time()}, [0, 0, 0]  # rows, tokens and skipped batches: all cards', this card's
    run_loss, run_n = 0.0, 0
    model.train()
    for i, batch in enumerate(batches):
        t = {k: torch.tensor(v, device=params[0].device) for k, v in pad_batch([examples[j] for j in batch], tok.pad_token_id).items()}
        try:
            with autocast(torch):
                loss = long_loss(model, t, torch) if THINK else model(**t).loss
            value = loss.item()
            if bad_loss(value):
                kind = "NaN" if value != value else "infinite"
                print(f"CODER stopped: loss went {kind} at step {stats['steps']} (micro-batch {i}); nothing saved, "
                      "rerun with COMPUTE=fp32", flush=True)
                return "nan", stats
            scaler.scale(loss / each / cards).backward()
            mine[0] += len(batch)
            mine[1] += int(t["attention_mask"].sum())
            run_loss, run_n = run_loss + value, run_n + 1
        except torch.cuda.OutOfMemoryError:
            mine[2] += 1
            opt.zero_grad(set_to_none=True)
            torch.cuda.empty_cache()
        if (i + 1) % each and i + 1 != len(batches):
            continue
        counts = [float(time.time() > deadline), *map(float, mine)]
        late, *sums = add_up(params, counts, torch) if cards > 1 else counts
        stats.update(zip(("rows", "tokens", "oom"), map(int, sums)))
        if all(p.grad is None for p in params):
            continue  # everything since the last step ran out of memory
        scaler.unscale_(opt)
        norm = float(torch.nn.utils.clip_grad_norm_(params, 1.0))
        scaler.step(opt)
        scaler.update()
        opt.zero_grad(set_to_none=True)
        sched.step()
        stats["steps"] += 1
        if stats["steps"] % LOG_EVERY == 0 or stats["steps"] == total:
            elapsed = time.time() - stats["start"]
            print(f"step {stats['steps']}/{total} loss {run_loss / max(1, run_n):.4f} grad {norm:.3f} "
                  f"lr {sched.get_last_lr()[0]:.2e} rows {stats['rows']} tok/s {stats['tokens'] / max(1.0, elapsed):.0f} "
                  f"min {elapsed / 60:.1f} oom {stats['oom']}", flush=True)
            run_loss, run_n = 0.0, 0
        if late:
            return "deadline", stats
    return "done", stats


def save(model, record):
    """Write the LoRA adapter (adapter_config.json and adapter_model.safetensors, not a merged model) and scores.json to OUT."""
    os.makedirs(OUT, exist_ok=True)
    model.save_pretrained(OUT)
    with open(os.path.join(OUT, "scores.json"), "w") as f:
        json.dump(record, f, indent=1)
    print("saved", OUT, flush=True)


def main():
    """The round, on every GPU here when the base reasons first: its rows are three times as long, and Kaggle counts the
    hours of two T4s as it does one's. One process a card, each seeing only its own; when one fails the others are stopped."""
    install()
    import subprocess
    seen = subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.count("GPU ") if THINK and shutil.which("nvidia-smi") else 1
    if seen < 2:
        return one_round()
    from multiprocessing import get_context
    cards = [get_context("fork").Process(target=one_round, args=(k, seen)) for k in range(seen)]
    for p in cards:
        p.start()
    while any(p.is_alive() for p in cards):
        time.sleep(3)
        if any(p.exitcode for p in cards):  # it would wait for the failed one's gradients for ever
            for p in cards:
                p.terminate()
    if any(p.exitcode for p in cards):
        sys.exit(f"a card failed: {[p.exitcode for p in cards]}")


def one_round(card=0, cards=1):
    """One round: benchmarks and data, base score, train, tuned score, save. Of several cards the first one talks, scores
    and saves, the others only train. Every heavy import lives in here or in the functions it calls, so importing this
    file and --check need only the standard library."""
    start = time.time()
    if cards > 1:
        os.environ["CUDA_VISIBLE_DEVICES"] = str(card)
        if card:
            sys.stdout = open(os.path.join(WORK, f"card-{card}.txt"), "w", buffering=1)
    import torch
    if cards > 1:
        torch.distributed.init_process_group("gloo", init_method="tcp://127.0.0.1:29511", rank=card, world_size=cards)
    if not torch.cuda.is_available():
        sys.exit("No GPU. On Kaggle: verify your phone in Settings, then Accelerator: GPU T4 x2.")
    sys.modules.setdefault("torchao", None)  # Kaggle's torchao is too old for its peft; hidden, peft skips it (kaggle_train.py)
    from peft import LoraConfig, get_peft_model
    print("versions", versions(["torch", "transformers", "peft", "bitsandbytes", "datasets", "evalplus"]), flush=True)
    if card:
        torch.distributed.barrier()  # the first card downloads the benchmarks, the others find them there
    problems = load_problems()
    if cards > 1 and not card:
        torch.distributed.barrier()
    grams = set().union(*(ngrams(p["prompt"]) for probs in problems.values() for p in probs.values()))
    chats, report = fetch_rows(SEED, ROWS, grams)
    taken = {p["entry_point"].replace("_", "").lower() for probs in problems.values() for p in probs.values()}
    practice, fixed, mine_line = practice_chats(lambda text: overlaps(text, grams), taken) if "practice_chats" in globals() else ([], 0, "no practice")  # noqa: F821
    if FIX_ROWS and fixed < 300 and "fix_chats" in globals():  # training/fix_rows.py, bundled above by track.py
        fixes, line = fix_chats(CODE_SYSTEM, SEED, FIX_ROWS, lambda text: overlaps(text, grams), builds="self_chats" not in globals())  # noqa: F821
        chats, report = chats + fixes, report + [line]
        print("data", line, flush=True)
    model, tok = load_model(torch)
    if practice:  # training/practice.py: her right answers, and her own bugs to fix, made on the practice round's GPU time
        chats, report = chats + practice, report + [mine_line]
        print(f"CODER {mine_line}", flush=True)
    elif THINK:
        sys.exit("no answers with reasoning to learn: run the practice track with the same THINK first")
    elif "self_chats" in globals():  # no practice round to read: training/self_rows.py, her answers sampled here, slowly
        try:
            mine, line = self_chats(CODE_SYSTEM, SEED, lambda text: overlaps(text, grams), functools.partial(own_answers, model, tok, torch))  # noqa: F821
        except Exception as e:  # said in the round's log line; her fix rows and our code still train
            mine, line = [], f"self failed: {type(e).__name__}: {e}"
        chats, report = chats + mine, report + [line]
        print(f"CODER {line}", flush=True)
        torch.cuda.empty_cache()
    examples = [e for e in (encode(tok, c, MAXLEN) for c in chats) if e]
    own = own_examples(tok, SEED, OWN_ROWS, MAXLEN - THINK) if "own_examples" in globals() else ([], "no own code")  # noqa: F821, heldout.py
    print(run_line(len(examples) + len(own[0]), SEED, BASE), f"\n{len(chats) - len(examples)} of {len(chats)} rows dropped: over MAXLEN={MAXLEN} tokens or no answer\ndata {own[1]}", flush=True)
    examples, report = examples + own[0], report + [own[1]]
    if not examples:
        sys.exit("no training rows: every source failed or every row was dropped")
    began = time.time()
    base = score("base", model, tok, problems, torch) if SCORE_BASE else None
    held = not card and globals().get("heldout") and heldout("base", model, tok, torch)  # noqa: F821, 11.0 bar 3 (training/heldout.py)
    deadline = train_deadline(start, BUDGET_MIN, time.time() - began if SCORE_BASE else 45 * 60)
    print(f"training may run {max(0.0, deadline - time.time()) / 60:.0f} min (BUDGET_MIN={BUDGET_MIN:.0f})", flush=True)
    model.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    model.enable_input_require_grads()
    model.config.use_cache = False
    torch.manual_seed(SEED)
    model = get_peft_model(model, LoraConfig(r=RANK, lora_alpha=2 * RANK, lora_dropout=0.05, target_modules="all-linear",
                                             task_type="CAUSAL_LM"))
    for p in model.parameters():
        if p.requires_grad:
            p.data = p.data.float()  # the loss scaler refuses fp16 gradients; LoRA weights train in fp32
    model.print_trainable_parameters()
    stop, stats = train(model, tok, examples, torch, deadline, card, cards)
    summary = train_line(stats, stop)
    print(summary, flush=True)
    if stop == "nan":
        sys.exit(f"loss went NaN on {BASE}: stopped early, nothing saved")
    if card:
        return
    tuned, held = score("tuned", model, tok, problems, torch), [held, globals().get("heldout") and heldout("tuned", model, tok, torch)]  # noqa: F821
    save(model, {"base_model": BASE, "seed": SEED, "rows": len(examples), "maxlen": MAXLEN, "lr": LR, "rank": RANK,
                 "eval_n": EVAL_N, "train": parse_log(summary)["train"], "base": parse_score_line(base) if base else None,
                 "tuned": parse_score_line(tuned), "heldout": held, "data": report, "minutes": round((time.time() - start) / 60, 1)})


def self_check():
    """Assert the pure helpers on small cases. Standard library only: safe on the 8 GB Mac, it loads no model."""
    assert mask_prompt([1, 2], [1, 2, 3]) == [-100, -100, 3]
    assert build_example([1], [1, 2, 3], 2) is None and build_example([1], [1, 2], 2) == {"input_ids": [1, 2], "labels": [-100, 2]}
    counts = split_rows(3000, [s[3] for s in SOURCES])
    assert sum(counts) == 3000 and all(c > 0 for c in counts), counts
    for (_, _, _, _, size), n in zip(SOURCES, counts):
        a, b = slice_for(0, n, size), slice_for(1, n, size)
        assert a == slice_for(0, n, size) and a[1] <= b[0] and b[1] <= size, (a, b)
    line = score_line("base", {"humaneval": (41.46, 164), "mbpp": (52.0, 378)})
    assert line == "CODER base humaneval+ 41.5% mbpp+ 52.0% n=164/378", line
    assert parse_score_line(line) == {"stage": "base", "humaneval": 41.5, "mbpp": 52.0, "n": (164, 378), "of": None}
    got = parse_log(json.dumps([{"data": run_line(10, 3, BASE) + "\n"}, {"data": line + "\n"}]))
    assert got["run"] == {"rows": 10, "seed": 3, "base": BASE} and got["base"]["mbpp"] == 52.0 and got["tuned"] is None, got
    assert cut_code("def f():\n    return 1\n```\nmore") == "def f():\n    return 1"
    assert pick_ids([f"Mbpp/{i}" for i in (5, 1, 3, 2)], 2) == ["Mbpp/1", "Mbpp/3"]
    assert bad_loss(float("nan")) and bad_loss(float("inf")) and not bad_loss(0.5)
    print("coder kernel ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else main()
