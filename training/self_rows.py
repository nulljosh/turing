"""Her coder's self rows: she answers real tasks herself, and only answers that pass the task's own tests are learned.

Rounds 2 to 4 trained on other models' answers and came out flat: HumanEval+ down 8 to 11 tasks, MBPP+ up 6 or 7. Round
4's answers, read task by task (2026-12-18), say why: the terse teacher code made hers about half as long, without the
comments she plans in, and many of the tasks she lost are edge cases she used to handle (comments in 76 percent of her HumanEval+ answers before, 3 percent after). An answer she wrote herself
keeps her own style. Every second row is put in her `samantha code` form (fix_rows.build_row: only the tests in the folder, she writes
the module), so the harness's build rows are her own code too. Each task
(OpenCoder-LLM/opc-sft-stage2 educational_instruct, MIT, which keeps its asserts) is sampled TRIES times. A task she
gets right only sometimes teaches the most, so those are kept first; tasks she always gets right fill at most as many
rows again, to hold her steady; tasks she never gets right teach nothing here and are dropped.

Standard library only at import, because training/kaggle/track.py puts this file above the coder kernel, after
fix_rows.py (asserts_of, build_row, may_run, test_source and tests_pass come from there). Her answers are model-written code, so they run
only on Kaggle or in CI.

    python3 training/self_rows.py --check
    python3 training/self_rows.py --live     # CI only (.github/workflows/fixrows.yml): real tasks, a tiny model on the CPU
"""
import os
import random
import re
import sys
import time

if "tests_pass" not in globals():  # run or imported on its own, not bundled above the kernel
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fix_rows import asserts_of, build_row, may_run, test_source, tests_pass

SELF_ROWS = int(os.environ.get("SELF_ROWS", "1000"))   # at most this many; the clock usually stops it first
SELF_MIN = float(os.environ.get("SELF_MIN", "70"))     # minutes of sampling, taken from the round's budget
SELF_TRIES = int(os.environ.get("SELF_TRIES", "4"))
SELF_BATCH = 8                                         # tasks at once, TRIES answers each
SELF_SOURCE = ("OpenCoder-LLM/opc-sft-stage2", "educational_instruct", 118_278)
SELF_SPAN = 4000                                       # tasks set aside for a seed: more than a round can reach


def code_in(reply):
    """The longest Python (or unlabelled) fenced block of a reply, or None: an answer cut off mid-block never counts."""
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)\n```", reply, re.S)
    return max(blocks, key=len) if blocks else None


def passes(reply, entry, asserts):
    """Whether the code in a reply passes the task's asserts."""
    code = code_in(reply)
    if not code or not re.fullmatch(r"[A-Za-z_]\w*", entry or ""):
        return False
    name = f"task_{entry.lower()}"
    return tests_pass({f"{name}.py": code + "\n", f"test_{name}.py": test_source(name, asserts)}, f"test_{name}.py")


def choose(tried, rng, limit):
    """Picks from [(task, [(reply, passed), ...])]: (task, one passing reply), tasks she sometimes fails first, then at
    most as many she always passes. Returns (picks, sometimes, always)."""
    some, always = [], []
    for task, answers in tried:
        good = [reply for reply, ok in answers if ok]
        if good:
            (always if len(good) == len(answers) else some).append((task, rng.choice(good)))
    rng.shuffle(always)
    some = some[:limit]
    always = always[:min(len(some), limit - len(some))]
    return some + always, len(some), len(always)


def sample(model, tok, tasks, torch, tries):
    """TRIES sampled replies for each task, as one list per task. A reply ends where its code block closes, so no row
    teaches her to stop mid-sentence and no time goes to the explanation after."""
    prompts = [tok.apply_chat_template([{"role": "user", "content": t}], add_generation_prompt=True, tokenize=False) for t in tasks]
    enc = tok(prompts, return_tensors="pt", padding=True, add_special_tokens=False).to(model.device)
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16, enabled=model.device.type == "cuda"):
        ids = model.generate(**enc, max_new_tokens=768, stop_strings=["\n```\n"], tokenizer=tok, do_sample=True, temperature=0.8, top_p=0.95,
                             num_return_sequences=tries, use_cache=True, pad_token_id=tok.pad_token_id)
    texts = tok.batch_decode(ids[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)
    return [[t.strip() for t in texts[i * tries:(i + 1) * tries]] for i in range(len(tasks))]


def as_chat(system, pick, harness, rng, allow=False):
    """One pick as a training chat: in the `samantha code` form when harness is set and the code fits it, else plainly."""
    (prompt, task, entry, asserts), reply = pick
    made = build_row(system, code_in(reply), entry, asserts, task, rng, allow) if harness else None
    return made or [{"role": "user", "content": prompt}, {"role": "assistant", "content": reply}]


def self_chats(system, seed, dirty, ask, limit=None, minutes=None, rows=None, allow=False):
    """(chats, a report line) for this seed. system is code_cli's prompt. ask(tasks) returns her replies for each task; dirty(text) flags benchmark
    overlap. Stops at the clock or when the tasks she sometimes fails fill half of limit."""
    from concurrent.futures import ThreadPoolExecutor
    if not may_run(allow):
        raise PermissionError("model-written code runs only on Kaggle or in CI")
    limit, minutes = SELF_ROWS if limit is None else limit, SELF_MIN if minutes is None else minutes
    if rows is None:
        from datasets import load_dataset
        repo, config, size = SELF_SOURCE
        start = (seed * SELF_SPAN) % (size // 2 - SELF_SPAN)  # the near half: fix_rows.py reads from the far end
        rows = load_dataset(repo, config, split="train", streaming=True).skip(start).take(SELF_SPAN)
    until, tried, batch, stream = time.time() + minutes * 60, [], [], iter(rows)
    sometimes = 0
    with ThreadPoolExecutor(max_workers=8) as pool:
        while time.time() < until and sometimes * 2 < limit:
            batch = []
            for r in stream:
                task, asserts = (r.get("instruction") or "").strip(), asserts_of(r.get("testcase"))
                if task and len(task) <= 1500 and asserts and r.get("entry_point") and not dirty(f"{task}\n{r.get('code', '')}"):
                    batch.append((f"{task}\n\nName the function {r['entry_point']}.", task, r["entry_point"], tuple(asserts)))
                if len(batch) == SELF_BATCH:
                    break
            if not batch:
                break
            replies = ask([b[0] for b in batch])
            jobs = [[pool.submit(passes, reply, b[2], b[3]) for reply in got] for b, got in zip(batch, replies)]
            for b, got, checks in zip(batch, replies, jobs):
                oks = [c.result() for c in checks]
                tried.append((b, list(zip(got, oks))))
                sometimes += 0 < sum(oks) < len(oks)
        rng = random.Random(seed)
        picks, some, always = choose(tried, rng, limit)
        chats = list(pool.map(lambda i: as_chat(system, picks[i], i % 2, random.Random(seed * 1_000_003 + i), allow), range(len(picks))))
    harness = sum(len(c) == 3 for c in chats)
    answers = sum(len(a) for _, a in tried)
    right = sum(ok for _, a in tried for _, ok in a)
    return chats, (f"self kept {len(chats)} of {len(tried)} tasks ({some} sometimes right, {always} always right, "
                   f"{harness} in her code form), "
                   f"{right} of {answers} answers passed")


def live(base="Qwen/Qwen2.5-Coder-0.5B-Instruct"):
    """The whole path on a throwaway runner: real tasks, a tiny Qwen sampled on the CPU, its code run. Exit 1 when no
    answer passes or no row of either form comes out, so a Kaggle round never finds that out on GPU time."""
    if not may_run():
        raise PermissionError("no model here: CI only")
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
    os.environ.setdefault("SAMANTHA_HEADLESS", "1")
    import code_cli
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    tok = AutoTokenizer.from_pretrained(base)
    tok.padding_side, tok.pad_token = "left", tok.pad_token or tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(base).eval()
    chats, line = self_chats(code_cli.SYSTEM, 0, lambda text: False, lambda tasks: sample(model, tok, tasks, torch, SELF_TRIES),
                             limit=16, minutes=8)
    print(line)
    for c in chats[:2]:
        print("--- a row ---\n" + c[-2]["content"] + "\n>>>\n" + c[-1]["content"])
    forms = {len(c) for c in chats}
    return 0 if forms == {2, 3} else 1


def check():
    """No network, no model: canned replies to our own task."""
    good = "Here it is.\n```python\ndef double(n):\n    return n * 2\n```"
    bad = "```python\ndef double(n):\n    return n + 2\n```"
    assert code_in(good) == "def double(n):\n    return n * 2" and code_in("```python\ndef f(") is None
    asserts = ["assert double(3) == 6"]
    assert passes(good, "double", asserts) and not passes(bad, "double", asserts) and not passes("no code", "double", asserts)
    row = {"instruction": "x", "entry_point": "double", "testcase": '["assert double(3) == 6"]', "code": ""}
    replies = {"mixed": [bad, good], "right": [good, good], "wrong": [bad, bad]}
    rows = [dict(row, instruction=k) for k in ("mixed: double a number, please", "right: double a number, please", "right: double a number, please", "wrong: double a number, please")]
    system = "Root {root}, files:\n{files}"
    ask = lambda tasks: [replies[t.split(":")[0]] for t in tasks]  # noqa: E731
    chats, line = self_chats(system, 1, lambda text: False, ask, limit=10, minutes=1, rows=rows, allow=True)
    assert chats[0][1]["content"] == good and chats[0][0]["content"].startswith("mixed"), chats
    assert chats[1][2]["content"] == "--- double.py\ndef double(n):\n    return n * 2\n---\nRUN python3 -m unittest", chats[1]
    assert "kept 2 of 4 tasks (1 sometimes right, 1 always right, 1 in her code form), 5 of 8 answers passed" in line, line
    assert self_chats(system, 1, lambda text: True, ask, limit=10, minutes=1, rows=rows, allow=True)[0] == []
    saved = {k: os.environ.pop(k, None) for k in ("CI", "KAGGLE_KERNEL_RUN_TYPE")}
    try:
        self_chats(system, 1, lambda text: False, ask, rows=rows)
        raise AssertionError("her code ran outside Kaggle and CI")
    except PermissionError:
        pass
    finally:
        os.environ.update({k: v for k, v in saved.items() if v is not None})
    print("self_rows ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        sys.exit(live() if "--live" in sys.argv else __doc__)
