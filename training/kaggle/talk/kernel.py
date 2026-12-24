#!/usr/bin/env python3
"""Teach Samantha's own small model to hold a conversation, and everything in Fieldbook, on a free Kaggle T4.

The lessons come from training/talk_rows.py, which track.py puts above this file: Fieldbook, general conversation and
conversations in her voice. Every one of her turns is learned, the person's words and the system text are masked.

The exam is the same before and after, and none of it is in a lesson:
    quiz   Fieldbook's 92 questions, four answers each: the one she finds likeliest has to be the right one (guessing is 25%)
    tell   "so what's X actually about?" for the 92 fields, in her own words: right when it uses four words that matter
    talk   the talk questions of eval/talk_live.jsonl, graded by the same plain rules as the site
    route  its lookup and do questions: right when she answers with a LOOKUP or a DO line
    TALK rows=6100 seed=7 base=Qwen/Qwen2.5-0.5B-Instruct
    TALK base quiz 40.2% tell 30.0% talk 41.7% route 0.0% n=92/92/36/25
    TALK tuned quiz ...

Settings from the environment: BASE, SEED, EPOCHS (2), LR (2e-4), RANK (32), BATCH (8), MAXLEN (640), TRAIN_MIN (150), LIMIT (0: every
row; a number trains on that many and shortens the exam, for a try on a machine with no GPU), OUT.
    python3 training/kaggle/track.py talk              # push a round (needs KAGGLE_API_TOKEN)
    python3 training/kaggle/talk/kernel.py --check     # the pure helpers, standard library only
"""
import json
import math
import os
import re
import sys
import time

BASE, SEED = os.environ.get("BASE", "Qwen/Qwen2.5-0.5B-Instruct"), int(os.environ.get("SEED", "7"))
EPOCHS, LR, RANK = float(os.environ.get("EPOCHS", "2")), float(os.environ.get("LR", "2e-4")), int(os.environ.get("RANK", "32"))
BATCH, MAXLEN = int(os.environ.get("BATCH", "8")), int(os.environ.get("MAXLEN", "640"))
TRAIN_MIN, LIMIT = float(os.environ.get("TRAIN_MIN", "150")), int(os.environ.get("LIMIT", "0"))
OUT = os.environ.get("OUT", "/kaggle/working/talk-adapter")


def spans(full, marker, end):
    """(start, stop) of each of her turns in a tokenized row: after `marker` (the tokens that open her turn) up to and with `end`."""
    out, i = [], 0
    while i <= len(full) - len(marker):
        if full[i:i + len(marker)] == marker:
            start = i + len(marker)
            stop = next((k + 1 for k in range(start, len(full)) if full[k] == end), len(full))
            out.append((start, stop))
            i = stop
        else:
            i += 1
    return out


def lesson(full, marker, end, maxlen):
    """{"ids", "labels"} with only her turns to learn, cut after her last whole turn within maxlen, or None when none fits."""
    fits = [(a, b) for a, b in spans(full, marker, end) if b <= maxlen]
    if not fits:
        return None
    ids, labels = full[:fits[-1][1]], [-100] * fits[-1][1]
    for a, b in fits:
        labels[a:b] = ids[a:b]
    return {"ids": ids, "labels": labels}


def batches(rows, size, seed):
    """Rows in batches of similar length, the batches in a seeded order: little padding, no order to learn."""
    import random
    order = sorted(range(len(rows)), key=lambda i: len(rows[i]["ids"]))
    groups = [order[i:i + size] for i in range(0, len(order), size)]
    random.Random(seed).shuffle(groups)
    return [[rows[i] for i in g] for g in groups]


def rate_at(step, steps, peak):
    """The learning rate: a short climb, then a cosine down to a tenth."""
    warm = max(1, steps // 20)
    if step < warm:
        return peak * (step + 1) / warm
    return peak * (0.1 + 0.45 * (1 + math.cos(math.pi * (step - warm) / max(1, steps - warm))))


def told(reply, words):
    """Did a reply about a field use at least four of the words that matter in it?"""
    return len(set(content(reply)) & words) >= 4


def talk_right(case, reply):
    """A talk question answered as her: no LOOKUP or DO, says what it must, not what it must not, short, one question at most."""
    return bool(reply) and not re.match(r"(?:LOOKUP|DO)\b", reply) and not (case["says"] and not re.search(case["says"], reply, re.S)) and not (case["never"] and re.search(case["never"], reply)) \
        and len(reply.split()) <= 80 and reply.count("?") <= 1 and "\u2014" not in reply and "**" not in reply and not re.search(r"(?i)as an ai\b|how can i (?:help|assist)", reply)


def pct(right):
    """A list of rights and wrongs as a percentage."""
    return 100 * sum(right) / max(1, len(right))


def check():
    """The helpers above on made-up tokens."""
    full = [1, 5, 6, 2, 9, 9, 7, 8, 2, 1, 4, 2, 9, 9, 3, 2]
    assert spans(full, [9, 9], 2) == [(6, 9), (14, 16)]
    row = lesson(full, [9, 9], 2, 12)
    assert row["ids"] == full[:9] and row["labels"] == [-100] * 6 + [7, 8, 2] and lesson(full, [9, 9], 2, 5) is None
    got = batches([{"ids": [0] * n} for n in (5, 1, 9, 2)], 2, 1)
    assert sorted(sorted(len(r["ids"]) for r in b) for b in got) == [[1, 2], [5, 9]]
    assert rate_at(0, 100, 1.0) == 0.2 and abs(rate_at(5, 100, 1.0) - 1) < 1e-9 and rate_at(99, 100, 1.0) < 0.11
    case = {"says": "(?i)cat", "never": "dog"}
    assert talk_right(case, "Cats.") and not talk_right(case, "Cats and dogs? dog") and not talk_right(case, "LOOKUP: cats") and not talk_right(case, "")
    print("ok: the masks, the batches, the rate and the grader")


def main():
    """The exam, the lessons, the exam again, and the adapter saved."""
    began = time.time()
    import torch
    sys.modules.setdefault("torchao", None)   # Kaggle's is too old for its own peft, which then refuses to load
    from datasets import load_dataset
    from peft import LoraConfig, get_peft_model
    from transformers import AutoModelForCausalLM, AutoTokenizer
    device = "cuda" if torch.cuda.is_available() else "cpu"
    if device == "cpu" and not LIMIT:
        sys.exit("No GPU. Set LIMIT to try a few rows without one.")
    torch.manual_seed(SEED)
    fields = json.loads(read_url(FIELDS_URL))
    hers = her_rows(read_url("training/talk_batches/one.jsonl").splitlines())
    everyday = everyday_rows(load_dataset("HuggingFaceTB/everyday-conversations-llama3.1-2k", split="train_sft")["messages"])
    assistant = assistant_rows(load_dataset("OpenAssistant/oasst2", split="train").to_list())
    print(f"TALK train fieldbook {2 * len(field_rows(fields))} hers {len(hers)} everyday {len(everyday)} assistant {len(assistant)}", flush=True)
    chats = mix(fields, hers, everyday, assistant, SEED)[:LIMIT or None]
    exam = [json.loads(line) for line in read_url("eval/talk_live.jsonl").splitlines()]
    talks, routes = [c for c in exam if c["kind"] == "talk"], [c for c in exam if c["kind"] != "talk"]
    asks, tells = quiz(fields), asked(fields)
    if LIMIT:
        talks, routes, asks, tells = talks[:6], routes[:4], asks[:8], tells[:6]

    tok = AutoTokenizer.from_pretrained(BASE)
    tok.pad_token = tok.pad_token or tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(BASE, torch_dtype=torch.float32).to(device)
    marker, end = tok.encode("<|im_start|>assistant\n", add_special_tokens=False), tok.convert_tokens_to_ids("<|im_end|>")
    rows = [r for r in (lesson(tok.encode(tok.apply_chat_template(c["messages"], tokenize=False), add_special_tokens=False), marker, end, MAXLEN) for c in chats) if r]
    print(f"TALK rows={len(rows)} seed={SEED} base={BASE}", flush=True)

    def prompt(turns):
        """A conversation up to her next turn, as text."""
        return tok.apply_chat_template(chat(*turns)["messages"], tokenize=False, add_generation_prompt=True)

    def replies(convs, size=16):
        """Her greedy reply to each conversation."""
        out = []
        tok.padding_side = "left"
        for i in range(0, len(convs), size):
            enc = tok([prompt(c) for c in convs[i:i + size]], return_tensors="pt", padding=True, add_special_tokens=False).to(device)
            with torch.no_grad():
                got = model.generate(**enc, max_new_tokens=110, do_sample=False, repetition_penalty=1.1, pad_token_id=tok.pad_token_id, eos_token_id=end)
            out += [t.strip() for t in tok.batch_decode(got[:, enc["input_ids"].shape[1]:], skip_special_tokens=True)]
        return out

    def likeliest(question, options):
        """The option she finds likeliest as her whole reply, by mean log probability."""
        head = tok.encode(prompt([question]), add_special_tokens=False)
        scores = []
        for o in options:
            tail = tok.encode(o, add_special_tokens=False)
            with torch.no_grad():
                logits = model(torch.tensor([head + tail], device=device)).logits[0, len(head) - 1:-1]
            scores.append(torch.log_softmax(logits.float(), -1).gather(1, torch.tensor(tail, device=device)[:, None]).mean().item())
        return options[scores.index(max(scores))]

    def score(stage):
        """One stage's exam, printed as one line, with a few replies to read."""
        model.eval()
        q = [likeliest(ask, sorted([right, *wrong])) == right for ask, right, wrong in asks]
        t = replies([[a] for a, _ in tells])
        c, r = replies([x["turns"] for x in talks]), replies([x["turns"] for x in routes])
        print(f"TALK {stage} quiz {pct(q):.1f}% tell {pct([told(x, w) for x, (_, w) in zip(t, tells)]):.1f}% talk {pct([talk_right(x, y) for x, y in zip(talks, c)]):.1f}% "
              f"route {pct([y.startswith({'lookup': 'LOOKUP', 'do': 'DO'}[x['kind']]) for x, y in zip(routes, r)]):.1f}% n={len(q)}/{len(t)}/{len(c)}/{len(r)}", flush=True)
        for them, her in [(x["turns"][-1], y) for x, y in zip(talks, c) if not x["held"]][:12] + [(x["turns"][-1], y) for x, y in zip(routes, r) if not x["held"]][:6] + [(a, y) for (a, _), y in zip(tells, t)][:6]:
            print(f"  {stage} | {them[:70]} | {her[:220]!r}", flush=True)

    score("base")
    model = get_peft_model(model, LoraConfig(r=RANK, lora_alpha=RANK * 2, lora_dropout=0.05, task_type="CAUSAL_LM",
                                             target_modules=["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]))
    params = [p for p in model.parameters() if p.requires_grad]
    adam = torch.optim.AdamW(params, lr=LR, weight_decay=0.01)
    plan = [b for e in range(math.ceil(EPOCHS)) for b in batches(rows, BATCH, SEED + e)]
    plan = plan[:max(1, round(len(plan) * EPOCHS / math.ceil(EPOCHS)))]
    model.train()
    start, tokens, recent = time.time(), 0, []
    for step, batch in enumerate(plan):
        width = max(len(r["ids"]) for r in batch)
        ids = torch.tensor([r["ids"] + [tok.pad_token_id] * (width - len(r["ids"])) for r in batch], device=device)
        labels = torch.tensor([r["labels"] + [-100] * (width - len(r["labels"])) for r in batch], device=device)
        mask = torch.tensor([[1] * len(r["ids"]) + [0] * (width - len(r["ids"])) for r in batch], device=device)
        loss = model(input_ids=ids, attention_mask=mask, labels=labels).loss
        if not math.isfinite(loss.item()):
            sys.exit(f"TALK train the loss went {loss.item()} at step {step}: stopped, nothing saved")
        loss.backward()
        torch.nn.utils.clip_grad_norm_(params, 1.0)
        for g in adam.param_groups:
            g["lr"] = rate_at(step, len(plan), LR)
        adam.step()
        adam.zero_grad(set_to_none=True)
        tokens += int(mask.sum())
        recent = (recent + [loss.item()])[-50:]
        if step % 50 == 0 or step == len(plan) - 1:
            spent = time.time() - start
            print(f"step {step + 1}/{len(plan)} loss {sum(recent) / len(recent):.3f} {tokens / max(spent, 1):.0f} tokens a second, {spent / 60:.0f} min", flush=True)
        if time.time() - start > TRAIN_MIN * 60:
            print(f"TALK train stopped at step {step + 1} of {len(plan)}: {TRAIN_MIN:.0f} minutes are up", flush=True)
            break
    score("tuned")
    model.save_pretrained(OUT)
    tok.save_pretrained(OUT)
    print(f"TALK train {tokens} tokens, loss {sum(recent) / len(recent):.3f}, {(time.time() - began) / 60:.0f} minutes in all, saved", flush=True)


if __name__ == "__main__":
    check() if "--check" in sys.argv else main()
