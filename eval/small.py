"""How little memory does her picker need, and does a smaller file still pick right?

Runs one GGUF the way app/tools_agent.py does on Windows and Linux (llama.cpp, no graphics card), scores it on open
held-out phrasings with eval/hands.py's own rules, and prints the most memory it ever held. .github/workflows/small.yml
runs it again inside a hard 500 MB limit, with no swap: there the system kills it if it does not fit.

Run: python3 eval/small.py MODEL.gguf [--cases 300] [--min PERCENT]
     python3 eval/small.py --shrink BIG.gguf SMALL.gguf q4_0|q5_0|q3_k_m|q4_k_m|q5_k_m [WORDS]   fewer bits per number
     python3 eval/small.py --trim BIG.gguf SMALL.gguf 32000 [FILE...]   only the commonest word pieces, and those the files use
"""
import json
import os
import re
import sys
import time

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
sys.path.insert(0, os.path.join(REPO, "eval"))
os.environ["SAMANTHA_HEADLESS"] = "1"
import ram_guard  # noqa: E402  (law 14: asked before the model loads)

SETS = ("heldout2.jsonl", "heldout4.jsonl", "heldout15.jsonl")  # open sets; eval/sealed is never read here
FILE_TYPES = {"q4_0": 2, "q5_0": 8, "q3_k_m": 12, "q4_k_m": 15, "q5_k_m": 17}  # llama.h's llama_ftype
TENSOR_TYPES = {"q4_0": 2, "q5_0": 6, "q8_0": 8}  # ggml.h's ggml_type, for the word table


def _flag(name, default):
    """A command-line value, or its default."""
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def shrink(big, small, kind, words=""):
    """Rewrites a GGUF with fewer bits per number. `words` sets the word table's own type, which is a third of a model this small."""
    import llama_cpp
    p = llama_cpp.llama_model_quantize_default_params()
    p.ftype, p.allow_requantize = FILE_TYPES[kind], True
    p.pure = kind in ("q4_0", "q5_0") and not words
    if words:
        p.token_embedding_type = TENSOR_TYPES[words]
    if llama_cpp.llama_model_quantize(big.encode(), small.encode(), p) != 0:
        sys.exit("could not shrink it")
    print(f"{small}: {os.path.getsize(small) / 1e6:.0f} MB")


def her_words(big, files):
    """Every word piece the texts in `files` use: her tools' names, her code, her docs and the phrasings she was trained on."""
    import llama_cpp
    vocab = llama_cpp.Llama(model_path=big, vocab_only=True, verbose=False)
    used = set()
    for path in files:
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                used.update(vocab.tokenize(line.encode(), add_bos=False))
                used.update(p for w in re.findall(r"[A-Za-z']+", line) for v in {w, w.lower(), w.capitalize()} for p in vocab.tokenize((" " + v).encode(), add_bos=False))
    return used


def trim(big, small, keep, *files):
    """Rewrites a GGUF with only the `keep` commonest word pieces, the ones `files` use and the special ones. A third of a
    model this small is its word table. Qwen numbers its pieces in the order they were learned, so the commonest come first,
    and a rarer word is still spelled out of shorter pieces: nothing becomes unsayable. Needs `pip install gguf`."""
    import gguf
    keep = int(keep)
    assert not [f for f in files if "heldout" in f or f.startswith("eval")], "the test phrasings may not choose her words"
    r = gguf.GGUFReader(big)
    field = {k: f.contents() for k, f in r.fields.items() if not k.startswith("GGUF.")}
    words, kinds, merges = (field["tokenizer.ggml." + k] for k in ("tokens", "token_type", "merges"))
    for i in (0, 1000, keep - 257, len(merges) - 1):  # piece 256 + n is what merge n makes; if that ever changes, stop
        assert words[256 + i] == merges[i].replace(" ", ""), (i, words[256 + i], merges[i])
    special = [i for i, w in enumerate(words) if w in ("<|endoftext|>", "<|im_start|>", "<|im_end|>")]
    assert len(special) == 3 and min(special) >= keep, special
    piece = {w: i for i, w in enumerate(words)}
    kept, todo = set(range(keep)), [i for i in her_words(big, files) if i < 256 + len(merges)] if files else []
    while todo:  # a piece is made by joining two shorter ones, so those stay too
        i = todo.pop()
        if i not in kept:
            kept.add(i)
            todo += [piece[half] for half in merges[i - 256].split(" ")]
    ids = sorted(kept) + special
    new = {"tokenizer.ggml.tokens": [words[i] for i in ids], "tokenizer.ggml.token_type": [kinds[i] for i in ids], "tokenizer.ggml.merges": [merges[i - 256] for i in sorted(kept) if i >= 256]}
    w = gguf.GGUFWriter(small, field["general.architecture"])
    for k, f in r.fields.items():
        if k.startswith("GGUF.") or k == "general.architecture":
            continue
        v = new.get(k, field[k])
        if k.endswith("_token_id"):
            if v not in ids:
                continue
            v = ids.index(v)
        elif k.endswith(".vocab_size"):
            v = len(ids)
        w.add_key_value(k, v, f.types[0], sub_type=f.types[-1] if f.types[0] == gguf.GGUFValueType.ARRAY else None)
    parts = [(t, t.data[ids] if t.name in ("token_embd.weight", "output.weight") else t.data) for t in r.tensors]
    for t, data in parts:
        w.add_tensor_info(t.name, data.shape, data.dtype, data.nbytes, t.tensor_type)
    w.write_header_to_file()
    w.write_kv_data_to_file()
    w.write_ti_data_to_file()
    for _, data in parts:
        w.write_tensor_data(data)
    w.close()
    print(f"{small}: {len(ids)} word pieces, {os.path.getsize(small) / 1e6:.0f} MB")


def held():
    """Memory this process has held at most, in MB: everything, and the part that can't be read back from the disk."""
    out = {}
    try:
        for line in open("/proc/self/status"):
            k, _, v = line.partition(":")
            if k in ("VmHWM", "RssAnon"):
                out[k] = int(v.split()[0]) // 1024
    except OSError:
        pass
    return out


def cases(n):
    """n rows spread evenly over the open sets."""
    rows = [json.loads(line) for name in SETS for line in open(os.path.join(REPO, "eval", name))]
    step = max(1, len(rows) // n)
    return [("heldout", r["text"], r.get("tool"), r.get("arg_hint", ""), False) for r in rows[::step][:n]]


def main():
    """Shrinks a file, or scores one and says what it cost."""
    if sys.argv[1] == "--trim":
        return trim(*sys.argv[2:])
    if sys.argv[1] == "--shrink":
        return shrink(*sys.argv[2:6])
    path = sys.argv[1]
    ok, why = ram_guard.room_for(os.path.getsize(path), "her picker", headless_ok=True)
    print(why)
    if not ok and not os.environ.get("GITHUB_ACTIONS"):  # on GitHub's own machines the point is to see what really happens
        sys.exit(1)
    import tools_agent
    start = time.time()
    model = tools_agent.small_llama(path)
    print(f"loaded in {time.time() - start:.1f}s", held(), flush=True)
    picks, start = [], time.time()
    for group, text, tool, arg, exact in cases(_flag("--cases", 300)):
        raw = tools_agent._generate_hands("llama_cpp", model, None, text)[0]
        try:
            got = json.loads(re.search(r"\{.*?\}", raw, re.S).group(0))
        except (AttributeError, ValueError):
            got = {}
        picks.append((group, text, tool, arg, exact, got.get("tool"), str(got.get("arg") or "").strip()))
    each = (time.time() - start) / len(picks)
    peak = held()
    import hands  # after the reading: the scorer's own memory is not hers
    score, wrong, fired, *_ = hands.score_picks(picks)
    right, total = score["heldout"]
    print(f"RESULT {os.path.basename(path)} {os.path.getsize(path) / 1e6:.0f} MB: {right}/{total} right, {wrong} wrong tool, "
          f"{fired} past the guard, {each:.2f}s each, held {peak}")
    if 100 * right < _flag("--min", 0) * total:
        sys.exit(1)


if __name__ == "__main__":
    main()
