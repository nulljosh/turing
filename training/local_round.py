#!/usr/bin/env python3
"""A coder round on Joshua's own Mac, for the days Kaggle has no hours left. The Mac answers and trains; everything her model
or a dataset wrote is run on GitHub's throwaway machines, never here (.github/workflows/local-round.yml).

    GitHub  tasks SEED N DIR [LEVEL]  the practice tasks (training/practice.py), with the tests kept back; LEVEL is a level.json as text
    Mac     answer DIR MINUTES        four answers a task into DIR/answers.jsonl; run it again and it goes on where it stopped
    GitHub  grade DIR                 the tests decide; DIR/rows.jsonl holds her right answers and fix-a-bug rows,
                                      DIR/level.json how hard the next round should be
    GitHub  rows DIR                  or start here: Kaggle's finished practice rounds under DIR, as the same DIR/rows.jsonl
    Mac     train DIR OUT             a LoRA on those rows and on our own code, all of Pith in it, saved for llama.cpp in OUT
    Mac     app ADAPTER OUT           a trained adapter, from here or from Kaggle, as the Mac app carries it (app/coder_fetch.py)

The practice kernel is reused whole (kaggle/track.py's bundle), so a round here asks, tests and picks what a Kaggle one does.
Set ADAPTER to a folder `train` made and she answers with what she learned so far. Set BASE to the 4-bit MLX model and BASE_FULL to the model it was made from. ram_guard decides whether there is room.

    TRY=4 python3 training/local_round.py train DIR OUT    # the longest rows only: writes OUT/speed.json, and fails when a round would not fit
    START=ADAPTER HOURS=5 SPEED=speed.json ... train DIR OUT  # go on from an adapter, with as many rows as fit in the time, the first ones first
    python3 training/local_round.py --check
"""
import json
import math
import os
import pickle
import random
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.environ.get("BASE", "mlx-community/Qwen3-4B-Instruct-2507-4bit")
BASE_FULL = os.environ.get("BASE_FULL", "Qwen/Qwen3-4B-Instruct-2507")
TRIES, AT_ONCE, LONGEST = int(os.environ.get("TRIES", "4")), int(os.environ.get("AT_ONCE", "4")), int(os.environ.get("LONGEST", "1536"))  # four at once: 7.6 GB at its peak and 78 tokens a second on an M4 with 16 GB, about 40 seconds a task
RANK, SCALE, LR, ACCUM = 16, 2.0, float(os.environ.get("LR", "2e-5")), 16  # the Kaggle coder's own settings: alpha is twice the rank
MAXLEN = int(os.environ.get("MAXLEN", "1536"))  # longer rows are skipped, never cut; answers that reason first need far more
OWN_ROWS, WHOLE = 800, ("pith",)  # chunks of our code a round; these repos go in whole, not by luck of the draw
TRY = int(os.environ.get("TRY", "0"))  # train only: this many of the longest rows, to see speed and memory before a whole round
LIMIT = float(os.environ.get("LIMIT_GB", "6")) * 1024 ** 3
HOURS, SPEED = float(os.environ.get("HOURS", "0")), os.environ.get("SPEED", "")  # train only: how long, and the try's speed.json that says how much that is
OWN_SHARE = 0.2  # of a round that is cut to its hours: Joshua's own code, the rest is her right answers


def kernel(track, seed):
    """A Kaggle kernel's functions, without its main(): the same text Kaggle would run. GitHub only, it may run answers."""
    sys.path.insert(0, os.path.join(HERE, "kaggle"))
    from track import bundle
    names = {"__name__": track, "__file__": __file__}
    exec(compile(bundle(track, seed), f"{track} kernel", "exec"), names)  # our own files, joined
    return names


def write_tasks(seed, n, out, level="{}"):
    """tasks.json, the questions for the Mac, and tasks.pkl, the same tasks with their tests, for grade."""
    k = kernel("practice", seed)
    level = {**k["LEVEL"], **json.loads(level or "{}")}
    tasks = k["load_tasks"](seed, n, level=level) + k["shell_tasks"](k["CODE_SYSTEM"], k["HANDS"], seed, n // 6)
    random.Random(seed).shuffle(tasks)
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "tasks.json"), "w") as f:
        json.dump({"seed": seed, "level": level, "asks": [t["ask"] for t in tasks]}, f)
    with open(os.path.join(out, "tasks.pkl"), "wb") as f:
        pickle.dump(tasks, f)
    print(f"{len(tasks)} tasks at level " + json.dumps({k: v for k, v in level.items() if k != "langs"}))


def lines_of(path):
    """The whole JSON lines of a file, or [] when there is none. A line cut off by a stop is left out."""
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return [json.loads(line) for line in f if line.endswith("\n")]


def room():
    """Stops with the reason when ram_guard says this Mac has no room to train right now."""
    sys.path.insert(0, os.path.join(HERE, "..", "app"))
    import ram_guard
    ok, why = ram_guard.room_for(max(ram_guard.EST_TRAIN, float(os.environ.get("BASE_GB", "0")) * 1024 ** 3), "her coder's local round")
    if not ok:
        sys.exit(why)


def load():
    """The base model and its tokenizer, once there is room, under a memory limit."""
    room()
    import mlx.core as mx
    from mlx_lm import load as mlx_load
    mx.set_memory_limit(int(LIMIT))
    mx.set_cache_limit(512 * 1024 ** 2)
    return mlx_load(BASE)


def answer(folder, minutes):
    """Her answers, a few at a time, a line a task."""
    with open(os.path.join(folder, "tasks.json")) as f:
        asks = json.load(f)["asks"]
    out = os.path.join(folder, "answers.jsonl")
    kept = lines_of(out)
    with open(out, "w") as f:  # drops a half-written last line
        f.writelines(json.dumps(x) + "\n" for x in kept)
    done = {x["i"] for x in kept}
    left = [i for i in range(len(asks)) if i not in done]
    model, tok = load()
    if os.environ.get("ADAPTER"):  # what the last round taught her, over the same base
        learner(model, os.environ["ADAPTER"])
        model.eval()
        print("answering with", os.environ["ADAPTER"], flush=True)
    from mlx_lm import batch_generate
    from mlx_lm.sample_utils import make_sampler
    began, tokens, sampler = time.time(), 0, make_sampler(temp=0.8, top_p=0.95)
    for at in range(0, len(left), AT_ONCE):
        if time.time() - began > minutes * 60:
            break
        part = left[at:at + AT_ONCE]
        prompts = [tok.apply_chat_template(asks[i], add_generation_prompt=True) for i in part for _ in range(TRIES)]
        got = batch_generate(model, tok, prompts, max_tokens=LONGEST, sampler=sampler, return_token_ids=True,
                             completion_batch_size=AT_ONCE, prefill_batch_size=min(4, AT_ONCE))
        tokens += sum(map(len, got.token_ids))
        replies = [[text, len(ids) < LONGEST] for text, ids in zip(got.texts, got.token_ids)]
        with open(out, "a") as f:
            f.writelines(json.dumps({"i": i, "replies": replies[j * TRIES:(j + 1) * TRIES]}) + "\n" for j, i in enumerate(part))
        spent = time.time() - began
        print(f"{len(done) + at + len(part)}/{len(asks)} tasks, {tokens / spent:.0f} tok/s, {got.stats.peak_memory:.1f} GB, {spent / 60:.0f} min", flush=True)


def grade(folder):
    """Run her answers against their tests and keep the rows worth learning, minus any that look like a benchmark's."""
    from concurrent.futures import ThreadPoolExecutor
    with open(os.path.join(folder, "tasks.pkl"), "rb") as f:  # written by this workflow's own tasks step
        tasks = pickle.load(f)
    with open(os.path.join(folder, "tasks.json")) as f:
        made = json.load(f)
    seed = made["seed"]
    k = kernel("practice", seed)
    langs = set(k["lang_install"](list(k["LANG_WEIGHTS"])))
    asked = [(tasks[x["i"]], x["replies"]) for x in lines_of(os.path.join(folder, "answers.jsonl"))]
    asked = [(t, r) for t, r in asked if t["kind"] != "lang" or t["lang"] in langs]
    with ThreadPoolExecutor(os.cpu_count() or 4) as pool:
        jobs = [(t, [(text, ok, pool.submit(k["tested"], t, text, ok)) for text, ok in r]) for t, r in asked]
        tried = [(t, [(text, ok, job.result()) for text, ok, job in r]) for t, r in jobs]
        rows = k["choose_rows"](tried, random.Random(seed))
        fixes = k["fix_rows_of"](k["CODE_SYSTEM"], tried, seed, pool)
    with open(os.path.join(folder, "practice-rows.jsonl"), "w") as f:
        f.writelines(json.dumps({"kind": t["kind"], "entry": t.get("entry"), "messages": k["chat_for"](k["CODE_SYSTEM"], t, reply, i)}) + "\n" for i, (t, reply) in enumerate(rows))
        f.writelines(json.dumps({"kind": "fix", "entry": entry, "messages": chat}) + "\n" for entry, chat in fixes)
    level = k["next_level"](made.get("level", {}), tried)
    with open(os.path.join(folder, "level.json"), "w") as f:
        json.dump(level, f)
    print("\n".join(k["report"](tried, rows) + [keep(folder, seed), "next level " + json.dumps(level)]))


def keep(folder, seed):
    """rows.jsonl from every practice-rows.jsonl under folder, minus any that look like a benchmark's. Returns the report line."""
    c = kernel("coder", seed)
    problems = c["load_problems"]()  # HumanEval+ and MBPP+: nothing like them is ever trained on
    grams = set().union(*(c["ngrams"](p["prompt"]) for probs in problems.values() for p in probs.values()))
    taken = {p["entry_point"].replace("_", "").lower() for probs in problems.values() for p in probs.values()}
    chats, _, line = c["practice_chats"](lambda text: c["overlaps"](text, grams), taken, folder)
    with open(os.path.join(folder, "rows.jsonl"), "w") as f:
        f.writelines(json.dumps(chat) + "\n" for chat in chats)
    return line


def gather(folder):
    """Kaggle's finished practice rounds as rows.jsonl, and how long the rows are: MAXLEN decides how many the Mac can learn."""
    from tokenizers import Tokenizer
    print(keep(folder, 0))
    tok = Tokenizer.from_pretrained(BASE_FULL)
    sizes = sorted(sum(len(tok.encode(m["content"]).ids) + 5 for m in chat) for chat in lines_of(os.path.join(folder, "rows.jsonl")))
    if not sizes:
        sys.exit("no rows")
    print(f"LENGTHS {len(sizes)} rows, {sum(sizes)} tokens, half over {sizes[len(sizes) // 2]}, longest {sizes[-1]}; "
          + ", ".join(f"{sum(s <= n for s in sizes)} fit in {n}" for n in (1536, 2048, 3072, 4096, 5632)))


def own_code(seed, public):
    """Chunks of Joshua's public code to learn from: every one from the WHOLE repos, and a draw from the rest. No held-out file."""
    sys.path.insert(0, HERE)
    import coder_data
    whole, rest = [], []
    for repo in coder_data.repos():
        name = "labs" if repo == coder_data.ROOT else os.path.basename(repo)
        if name in public:  # her adapter is public, so private code never goes near it
            for rel, text in coder_data.files(repo):
                if coder_data.split(f"{name}/{rel}") == "train":
                    (whole if name in WHOLE else rest).extend(f"// file: {name}/{rel}\n{c}" for c in coder_data.chunks(text))
    return whole, random.Random(seed).sample(rest, min(max(OWN_ROWS - len(whole), 0), len(rest)))


def peft_name(key):
    """MLX's name for a LoRA weight as the one peft and llama.cpp use."""
    stem, half = key.rsplit(".lora_", 1)
    return f"base_model.model.{stem}.lora_{half.upper()}.weight"


def mlx_name(key):
    """peft's name for a LoRA weight as the one MLX uses: peft_name the other way round."""
    stem, half = key.removeprefix("base_model.model.").removesuffix(".weight").rsplit(".lora_", 1)
    return f"{stem}.lora_{half.lower()}"


def for_app(adapter, out):
    """A trained adapter in peft's form as the folder the Mac app carries: MLX's names and shapes, in 16 bits. Loads no model."""
    import mlx.core as mx
    with open(os.path.join(adapter, "adapter_config.json")) as f:
        c = json.load(f)
    weights = {mlx_name(k): mx.contiguous(v.T).astype(mx.float16) for k, v in mx.load(os.path.join(adapter, "adapter_model.safetensors")).items()}
    where = [k.split(".layers.")[1].split(".", 1) for k in weights]
    os.makedirs(out, exist_ok=True)
    mx.save_safetensors(os.path.join(out, "adapters.safetensors"), weights)
    with open(os.path.join(out, "adapter_config.json"), "w") as f:
        json.dump({"base": c["base_model_name_or_path"], "fine_tune_type": "lora", "num_layers": 1 + max(int(n) for n, _ in where),
                   "lora_parameters": {"rank": c["r"], "scale": c["lora_alpha"] / c["r"], "dropout": 0.0, "keys": sorted({k.rsplit(".lora_", 1)[0] for _, k in where})}}, f, indent=1)
    print(f"{len(weights)} weights in {out}, over {c['base_model_name_or_path']}")


def learner(model, adapter=None):
    """Her LoRA layers on a frozen base, the same ones every round, with what an adapter `train` made knows when one is given."""
    import mlx.core as mx
    from mlx.utils import tree_flatten
    from mlx_lm.tuner.utils import linear_to_lora_layers
    model.freeze()
    linear_to_lora_layers(model, len(model.layers), {"rank": RANK, "scale": SCALE, "dropout": 0.05})
    if adapter:
        weights = mx.load(os.path.join(adapter, "mlx.safetensors"))
        if set(weights) != {name for name, _ in tree_flatten(model.trainable_parameters())}:
            sys.exit(f"{adapter} is not an adapter for this base")
        model.load_weights(list(weights.items()), strict=False)


def public_repos():
    """The names of Joshua's public repos: her adapter is public, so nothing else is learned from."""
    return set(subprocess.run(["gh", "repo", "list", "nulljosh", "-L", "300", "--visibility", "public", "--source", "--json", "name", "-q", ".[].name"],
                              capture_output=True, text=True, check=True, timeout=60).stdout.split())


def within(chats, own, tokens, rng):
    """The rows that fit in this many tokens: her answers in the order they came, and OWN_SHARE of it a draw from our own code."""
    out = []
    for rows, room in ((chats, tokens * (1 - OWN_SHARE)), (rng.sample(own, len(own)), tokens * OWN_SHARE)):
        for row in rows:
            if len(row[0]) <= room:
                room -= len(row[0])
                out.append(row)
    return out


def train(folder, out):
    """One pass over the rows and our own code. Only her replies are learned from a chat, all of it from a file."""
    seed = int(os.environ.get("SEED", "0"))
    whole, rest = own_code(seed, public_repos())
    model, tok = load()
    import mlx.core as mx
    import mlx.optimizers as optim
    from mlx.utils import tree_flatten
    from mlx_fit import spare
    from mlx_lm.tuner.trainer import TrainingArgs, TrainingCallback
    from mlx_lm.tuner.trainer import train as fit
    data = []
    for chat in lines_of(os.path.join(folder, "rows.jsonl")):
        start = len(tok.apply_chat_template(chat[:-1], add_generation_prompt=True))
        data.append((tok.apply_chat_template(chat), start))
    own = [(tok.encode(text) + [tok.eos_token_id], 0) for text in whole + rest]
    kept = [d for d in data + own if len(d[0]) <= MAXLEN]
    if TRY:  # the longest ones: what fits these fits the night, and its speed says how long the night is
        print(f"a try: {TRY} of {len(kept)} rows, {sum(len(d[0]) for d in kept)} tokens in a whole round", flush=True)
        kept = sorted(kept, key=lambda d: -len(d[0]))[:TRY]
    elif HOURS and SPEED:
        with open(SPEED) as f:
            tokens = HOURS * 3600 * json.load(f)["tokens_a_second"]
        kept = within([d for d in data if len(d[0]) <= MAXLEN], [d for d in own if len(d[0]) <= MAXLEN], tokens, random.Random(seed))
        print(f"{HOURS:g} hours is {tokens:.0f} tokens", flush=True)
    size = sum(len(d[0]) for d in kept)
    print(f"{len(kept)} rows of {len(data) + len(own)}, {size} tokens: {len(data)} of her answers, {len(whole)} chunks of {', '.join(WHOLE)} and {len(rest)} of our other code to pick from", flush=True)
    # On 2026-12-25 a Qwen2.5 went NaN in float16, and bfloat16 gave its first layer gradients a thousand times too big
    model.set_dtype(getattr(mx, os.environ.get("DTYPE", "float32")))
    learner(model, os.environ.get("START"))
    os.makedirs(out, exist_ok=True)
    each = min(ACCUM, TRY or ACCUM)  # a try updates once too, so it holds all that a round holds
    steps = max(len(kept) // each, 1)
    warm = min(20, steps // 10 + 1)
    rate = optim.join_schedules([optim.linear_schedule(LR / warm, LR, warm), optim.cosine_decay(LR, max(steps - warm, 1))], [warm])

    class Watch(TrainingCallback):
        """Stops at the first bad loss: a night of training on NaN teaches nothing."""

        def on_train_loss_report(self, info):
            """Called every steps_per_report rows."""
            if not math.isfinite(info["train_loss"]):
                sys.exit(f"the loss went {info['train_loss']} by row {info['iteration']}: stopped, nothing saved")

    mx.random.seed(seed)
    model.train()
    mx.reset_peak_memory()
    began = time.time()
    fit(model, optim.AdamW(learning_rate=rate, weight_decay=0.0), kept, None,
        TrainingArgs(batch_size=1, iters=len(kept), steps_per_report=TRY or 50, steps_per_save=200, max_seq_length=MAXLEN + 1,
                     adapter_file=os.path.join(out, "mlx.safetensors"), grad_checkpoint=True, grad_accumulation_steps=each), loss=spare(model), training_callback=Watch())
    speed, peak = size / (time.time() - began), mx.get_peak_memory() / 1024 ** 3
    print(f"{speed:.0f} tokens a second, {peak:.1f} GB at its peak", flush=True)
    if TRY:
        if peak > LIMIT / 1024 ** 3 * 1.2:
            sys.exit(f"that is too much for this Mac: rows of {MAXLEN} tokens do not fit")
        with open(os.path.join(out, "speed.json"), "w") as f:
            json.dump({"tokens_a_second": speed, "peak_gb": peak, "maxlen": MAXLEN}, f)
    weights = {peft_name(k): mx.contiguous(v.T) for k, v in tree_flatten(model.trainable_parameters())}
    if not all(mx.isfinite(v).all().item() for v in weights.values()):
        sys.exit("the weights are not finite: nothing saved")
    mx.save_safetensors(os.path.join(out, "adapter_model.safetensors"), weights)
    with open(os.path.join(out, "adapter_config.json"), "w") as f:
        json.dump({"base_model_name_or_path": BASE_FULL, "peft_type": "LORA", "task_type": "CAUSAL_LM", "r": RANK, "lora_alpha": int(RANK * SCALE),
                   "lora_dropout": 0.05, "bias": "none", "target_modules": sorted({k.split(".lora_")[0].rsplit(".", 1)[-1] for k in weights})}, f, indent=1)
    print(f"saved {len(weights)} weights in {out}")


def check():
    """No model and no network: the names, the resume, and what is never learned."""
    import tempfile
    assert peft_name("model.layers.3.self_attn.q_proj.lora_a") == "base_model.model.model.layers.3.self_attn.q_proj.lora_A.weight"
    assert mlx_name(peft_name("model.layers.3.mlp.up_proj.lora_b")) == "model.layers.3.mlp.up_proj.lora_b"
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "a.jsonl")
        with open(path, "w") as f:
            f.write('{"i": 0}\n{"i": 1, "re')
        assert lines_of(path) == [{"i": 0}] and lines_of(os.path.join(d, "none")) == []
    few = within([([1] * 50, 0), ([2] * 50, 0), ([3] * 20, 0)], [([4] * 10, 0)] * 9, 100, random.Random(0))
    assert [row[0][0] for row in few] == [1, 3, 4, 4], "first answers first, a fifth our own code, never over"
    sys.path.insert(0, HERE)
    import coder_data
    assert coder_data.split("pith/src/model.hpp") == "train", "C++ joined after the held-out set was fixed"
    k = kernel("practice", 1)
    assert all(callable(k[name]) for name in ("load_tasks", "next_level", "tongue_task", "shell_tasks", "tested", "choose_rows", "fix_rows_of", "report", "chat_for", "lang_install"))
    c = kernel("coder", 1)
    assert all(callable(c[name]) for name in ("load_problems", "ngrams", "overlaps", "practice_chats"))
    print("local round ok")


if __name__ == "__main__":
    step, args = sys.argv[1] if len(sys.argv) > 1 else "", sys.argv[2:]
    if step == "--check":
        check()
    elif step == "tasks" and len(args) in (3, 4):
        write_tasks(int(args[0]), int(args[1]), *args[2:])
    elif step == "room":
        room()
    elif step == "answer" and len(args) == 2:
        answer(args[0], float(args[1]))
    elif step == "grade" and len(args) == 1:
        grade(args[0])
    elif step == "rows" and len(args) == 1:
        gather(args[0])
    elif step == "train" and len(args) == 2:
        train(*args)
    elif step == "app" and len(args) == 2:
        for_app(*args)
    else:
        sys.exit(__doc__)
