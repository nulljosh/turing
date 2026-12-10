"""11.0 bar 3 on Kaggle: her coder's loss on our own held-out files, per token and per byte, and our own code to train on.

The files are training/coder_data.py's split of Joshua's public repos (.github/workflows/own-code.yml builds them in CI
and keeps them as the private Kaggle dataset joshuatrommel/turing-own-code): test.jsonl is held out, train.jsonl is
trained on. The bar is the v10.1.0 adapter's 1.83 nats per Phi-4-mini token. Her coder has another tokenizer, so the
bar is also read per byte: 1.83 times Phi-4-mini's tokens over the same bytes. Both must hold.

Standard library only at import, because training/kaggle/track.py puts this file above the coder kernel (after
fix_rows.py); torch and the tokenizers come in as arguments.

    python3 training/heldout.py --check
"""
import glob
import json
import os
import random
import sys

BAR = 1.83            # v10.1.0: the MLX adapter on Phi-4-mini, held-out test loss per token (docs/roadmap.md, 11.0)
PHI = "microsoft/Phi-4-mini-instruct"
OWN_ROWS = int(os.environ.get("OWN_ROWS", "800"))  # chunks of our code a round, about 1,000 tokens each
SCORE_LEN = 4096      # a chunk is at most 3,000 characters, so nothing is cut when scored


def own_texts(split, root="/kaggle/input"):
    """The texts of one split (train or test) of the turing-own-code dataset, wherever Kaggle mounted it; [] if absent."""
    found = sorted(glob.glob(os.path.join(root, "**", "*own-code*", "**", f"{split}.jsonl"), recursive=True))
    return [json.loads(line)["text"] for line in open(found[0]) if line.strip()] if found else []


def own_examples(tok, seed, n, maxlen, texts=None):
    """(examples, line): n train chunks as plain text the model learns every token of, ended with eos."""
    texts = own_texts("train") if texts is None else texts
    pick = random.Random(seed).sample(texts, min(n, len(texts)))
    out = []
    for t in pick:
        ids = tok(t, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
        if len(ids) <= maxlen:
            out.append({"input_ids": ids, "labels": list(ids)})
    return out, f"own code {len(out)} of {len(texts)} chunks"


def predicted(tok, text):
    """Token ids of one chunk, cut at SCORE_LEN; every token after the first is predicted."""
    return tok(text, add_special_tokens=False)["input_ids"][:SCORE_LEN]


def rates(nats, tokens, nbytes):
    """(per token, per byte) from summed nats."""
    return nats / max(tokens, 1), nats / max(nbytes, 1)


def bar_line(phi_tokens, nbytes):
    """The bar in both units: 1.83 per Phi-4-mini token, and the same total over the held-out bytes."""
    return f"CODER heldout bar tok={BAR:.3f} byte={BAR * phi_tokens / max(nbytes, 1):.4f} phi_tokens={phi_tokens}"


def loss_line(stage, nats, tokens, nbytes, chunks):
    """One score line; track.py logs it."""
    tok, byte = rates(nats, tokens, nbytes)
    return f"CODER heldout {stage} tok={tok:.3f} byte={byte:.4f} chunks={chunks} tokens={tokens} bytes={nbytes}"


def heldout(stage, model, tok, torch, texts=None):
    """Print the held-out loss of model (base or tuned), and before the base the bar in both units. Returns the line."""
    texts = own_texts("test") if texts is None else texts
    if not texts:
        print(f"CODER heldout {stage} n/a (no turing-own-code dataset)", flush=True)
        return None
    nbytes = sum(len(t.encode()) for t in texts)
    if stage == "base":
        from transformers import AutoTokenizer
        phi = AutoTokenizer.from_pretrained(PHI)
        print(bar_line(sum(max(len(predicted(phi, t)) - 1, 0) for t in texts), nbytes), flush=True)
    was_training, nats, tokens = model.training, 0.0, 0
    model.eval()
    with torch.no_grad(), torch.autocast("cuda", dtype=torch.float16):
        for t in texts:
            ids = predicted(tok, t)
            if len(ids) < 2:
                continue
            x = torch.tensor([ids], device="cuda:0")
            nats += float(model(input_ids=x, labels=x).loss) * (len(ids) - 1)
            tokens += len(ids) - 1
    if was_training:
        model.train()
    line = loss_line(stage, nats, tokens, nbytes, len(texts))
    print(line, flush=True)
    return line


def self_check():
    """No network, no torch."""
    import tempfile

    class Tok:
        """A tokenizer with one token per character."""
        eos_token_id = 0

        def __call__(self, text, add_special_tokens=False):
            """Ids for text, as a tokenizer returns them."""
            return {"input_ids": [ord(c) for c in text]}
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "turing-own-code"))
        with open(os.path.join(d, "turing-own-code", "test.jsonl"), "w") as f:
            f.write(json.dumps({"text": "ab"}) + "\n" + json.dumps({"text": "cde"}) + "\n")
        assert own_texts("test", d) == ["ab", "cde"] and own_texts("train", d) == []
    ex, line = own_examples(Tok(), 1, 5, 3, texts=["ab", "abcd"])
    assert ex == [{"input_ids": [97, 98, 0], "labels": [97, 98, 0]}] and line == "own code 1 of 2 chunks", (ex, line)
    assert rates(6.0, 3, 12) == (2.0, 0.5)
    assert bar_line(100, 400) == "CODER heldout bar tok=1.830 byte=0.4575 phi_tokens=100"
    assert loss_line("tuned", 6.0, 3, 12, 2) == "CODER heldout tuned tok=2.000 byte=0.5000 chunks=2 tokens=3 bytes=12"
    print("heldout check ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        self_check()
    else:
        sys.exit(__doc__)
