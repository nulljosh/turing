"""A night on the Mac Mini in miniature, on GitHub's Linux machines: the same code, a copy of her model a thousandth the size.

training/mini_round.sh runs for nine hours before a mistake at its end would show, and the shared iMac cannot run any of it.
So .github/workflows/mini.yml does each step here first, with random weights and her base's real tokenizer:

    python3 training/mini_check.py train        # slices give the library's own loss and gradient in a fraction of the memory,
                                                # then: a try, a round, a second round on from it, and answers with what it made
    python3 training/mini_check.py answers DIR  # right and wrong answers to DIR's made-up-language tasks, for `grade DIR`
    python3 training/mini_check.py graded DIR   # the right ones are kept, and the next level is what it should be
"""
import json
import os
import pickle
import random
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.update(BASE="mlx-community/Nanbeige4.3-3B-oQ8e", BASE_FULL="Nanbeige/Nanbeige4.3-3B", MAXLEN="4096", LIMIT_GB="9", TRIES="2", AT_ONCE="2", LONGEST="8")


def tiny():
    """Her base's design with two thin layers and random weights, in 8 bits as the real one, and its real tokenizer."""
    from pathlib import Path
    import mlx.core as mx
    import mlx.nn as nn
    from huggingface_hub import snapshot_download
    from mlx_lm.models import nanbeige
    from mlx_lm.tokenizer_utils import load
    if not os.environ.get("CI"):  # a person's computer: the one place that decides whether a model may load
        sys.path.insert(0, os.path.join(HERE, "..", "app"))
        import ram_guard
        ram_guard.require(ram_guard.EST_SMALL, "the training miniature")
    mx.random.seed(1)
    model = nanbeige.Model(nanbeige.ModelArgs(model_type="nanbeige", hidden_size=192, num_hidden_layers=2, intermediate_size=128, num_attention_heads=12,
                                              num_key_value_heads=4, head_dim=16, rms_norm_eps=1e-5, vocab_size=166144, num_loops=2, rope_theta=1e6))
    model.set_dtype(mx.bfloat16)
    nn.quantize(model, group_size=64, bits=8)
    mx.eval(model.parameters())
    where = snapshot_download(os.environ["BASE"], allow_patterns=["*.json", "*.model", "*.jinja"])
    return model, load(Path(where))


def same_loss():
    """The slices against the library: the loss, every gradient, and how much memory each took."""
    import mlx.core as mx
    import mlx.nn as nn
    import numpy as np
    from mlx.utils import tree_flatten
    from mlx_lm.tuner.trainer import default_loss
    import local_round
    import mlx_fit
    mlx_fit.SLICE = 128  # eight slices of a row this long
    model, _ = tiny()
    model.set_dtype(mx.float32)
    local_round.learner(model)
    for name, value in tree_flatten(model.trainable_parameters()):  # B starts at zero, and then A's gradient would be too
        model.load_weights([(name, mx.random.normal(value.shape) * 0.02)], strict=False)
    model.eval()  # no dropout: both must see the same model
    row = mx.array(np.random.default_rng(0).integers(0, 166144, (1, 1026)))
    got = []
    for name in ("library", "slices", "slices, compiled"):  # mlx-lm compiles its training step
        loss = default_loss if name == "library" else mlx_fit.spare(model)
        both = nn.value_and_grad(model, loss)
        step = lambda *batch, both=both: both(model, *batch)
        step = mx.compile(step, inputs=model.state) if "compiled" in name else step
        mx.reset_peak_memory()
        (value, count), grads = step(row, mx.array([[300, 1026]]))
        mx.eval(value, count, grads)
        got.append((value.item(), count.item(), dict(tree_flatten(grads)), mx.get_peak_memory() / 1e9))
        print(f"{name}: loss {got[-1][0]:.5f} over {got[-1][1]} tokens, {got[-1][3]:.2f} GB at its peak")
        del value, grads
    a, n, one, big = got[0]
    for b, m, two, small in got[1:]:
        assert n == m and abs(a - b) < 1e-3, "another loss"
        for name in one:
            off = mx.abs(one[name] - two[name]).max().item() / (mx.abs(one[name]).max().item() + 1e-12)
            assert off < 0.01, f"another gradient for {name}: {off}"
        assert small < big / 2, "the slices are all held at once"  # measured: 3.05 GB; 1.04 GB, 1.39 GB compiled; 2 GB when they were


def night():
    """The try, the first round, a second on from it, and answers with the adapter, all through local_round.py's own functions."""
    import local_round
    local_round.load = tiny
    local_round.public_repos = set
    local_round.own_code = lambda seed, public: ([f"// file: pith/{n}.cpp\nint main() {{ return {n}; }}" for n in range(3)], ["// file: labs/a.py\nprint(1)"] * 3)
    _, tok = tiny()
    think = "I add them up.\n" * 12 + "</think>\n\n```python\nprint(sum(map(int, input().split())))\n```"
    chats = [[{"role": "user", "content": f"Add the numbers. Case {n}."}, {"role": "assistant", "content": think}] for n in range(12)]
    asked, whole = tok.apply_chat_template(chats[0][:-1], add_generation_prompt=True), tok.apply_chat_template(chats[0])
    assert whole[:len(asked)] == asked, "what she is asked is not how the row she learns begins"
    learned = tok.decode(whole[len(asked):])
    assert learned.startswith("I add them up.") and "</think>" in learned and "print(sum(" in learned, learned[:200]
    with tempfile.TemporaryDirectory() as d:
        at = lambda *names: os.path.join(d, *names)
        os.makedirs(at("rows"))
        with open(at("rows", "rows.jsonl"), "w") as f:
            f.writelines(json.dumps(c) + "\n" for c in chats)
        local_round.TRY, local_round.ACCUM = 2, 4  # few rows: this machine has no graphics chip, and it is the steps that are tried here
        local_round.train(at("rows"), at("try"))
        speed = json.load(open(at("try", "speed.json")))
        assert speed["maxlen"] == 4096 and speed["tokens_a_second"] > 0 and speed["peak_gb"] > 0, speed
        local_round.TRY, local_round.SPEED, local_round.HOURS = 0, at("fixed.json"), 1
        with open(at("fixed.json"), "w") as f:
            json.dump({"tokens_a_second": 900 / 3600}, f)  # room for 900 tokens: some of the rows
        local_round.train(at("rows"), at("one"))
        os.environ["START"] = at("one")
        local_round.train(at("rows"), at("two"))
        import mlx.core as mx
        first, second = (mx.load(at(n, "mlx.safetensors")) for n in ("one", "two"))
        assert set(first) == set(second) and any(mx.abs(first[k] - second[k]).max().item() > 0 for k in first), "the second round learned nothing"
        assert all(os.path.getsize(at("two", n)) for n in ("adapter_config.json", "adapter_model.safetensors"))
        with open(at("tasks.json"), "w") as f:
            json.dump({"seed": 1, "asks": [c[:-1] for c in chats[:3]]}, f)
        os.environ["ADAPTER"] = at("two")
        local_round.answer(d, 5)
        local_round.answer(d, 5)  # nothing left to do: it must say so and stop, not start over
        lines = local_round.lines_of(at("answers.jsonl"))
        assert [x["i"] for x in lines] == [0, 1, 2] and all(len(x["replies"]) == 2 for x in lines), lines
    print("a night in miniature ok")


def right_program(tongue, task):
    """A program in this language for one of the two goals of level 1, written by hand."""
    from tongue_rows import tongue_sum
    w = tongue["words"]
    read = [f"{w['read']} {n}" for n in "abc"]
    if "three numbers" in task:
        return "\n".join(read + [f"{w['out']} " + tongue_sum(tongue, ["a", "mul", "b", "add", "c"])])
    return "\n".join(read[:2] + [f"{w['out']} " + tongue_sum(tongue, ["a", "add", "b"]), f"{w['out']} " + tongue_sum(tongue, [2, "mul", "a", "sub", "b"])])


def answers(folder):
    """answers.jsonl as she would leave it: a right and a wrong answer to every made-up-language task, only wrong ones to the rest."""
    from tongue_rows import tongue_make
    with open(os.path.join(folder, "tasks.pkl"), "rb") as f:  # made by this workflow, a step ago
        tasks = pickle.load(f)
    judge = open(os.path.join(HERE, "tongue_rows.py")).read().split('\nif __name__ == "__main__":')[0]
    with open(os.path.join(folder, "answers.jsonl"), "w") as f:
        for i, task in enumerate(tasks):
            code = "print('no')"
            if task["kind"] == "tongue" and "tongue" in task:
                code = right_program(task["tongue"], task["task"])
            elif task["kind"] == "tongue":  # its interpreter: our own, told this language
                _, seed, level = task["id"].split("/")
                tongue = tongue_make(random.Random(f"tongue {seed} {level}"), int(level))
                code = judge + (f"\n\ntext, _, given = sys.stdin.read().partition('\\n---\\n')\nprint('\\n'.join(tongue_run({tongue!r}, text, list(map(int, given.split())))))")
            f.write(json.dumps({"i": i, "replies": [[f"Let me see.\n</think>\n\n```\n{text}\n```", True] for text in (code, "print('no')")]}) + "\n")


def graded(folder):
    """Every right answer passed, those short enough to learn were kept, and the level moved the right way for both kinds."""
    with open(os.path.join(folder, "tasks.pkl"), "rb") as f:
        tasks = pickle.load(f)
    mine = [t for t in tasks if t["kind"] == "tongue"]
    programs = sum("tongue" in t for t in mine)
    level = json.load(open(os.path.join(folder, "level.json")))
    rows = [json.loads(line) for line in open(os.path.join(folder, "rows.jsonl"))]
    print(f"{len(mine)} made-up languages, {programs} of them programs; {len(rows)} rows; next level {level}")
    assert len(mine) >= 8 and programs and level["tongue"] == 2 and level["contest"] == 1300, "the level did not follow the answers"
    assert len(rows) == programs and all("</think>" in chat[-1]["content"] for chat in rows), "a right answer was lost"


if __name__ == "__main__":
    if sys.argv[1:] == ["train"]:
        same_loss()
        night()
    elif len(sys.argv) == 3 and sys.argv[1] in ("answers", "graded"):
        {"answers": answers, "graded": graded}[sys.argv[1]](sys.argv[2])
    else:
        sys.exit(__doc__)
