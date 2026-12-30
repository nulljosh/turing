#!/usr/bin/env python3
"""Her coder's practice round on Kaggle's two T4s: she answers tasks, the tests decide, her right answers are the output.

The coder kernel's own sampler wrote 1,088 answers in 70 minutes. vLLM batches far better, so each T4 runs one here, and
training/practice.py (put above this file by training/kaggle/track.py, with fix_rows.py, js_rows.py and self_rows.py)
makes the tasks, runs the tests and picks the rows. vLLM wants its own torch, so it lives in a separate environment
built by uv and resolved as of EXCLUDE_NEWER: the last versions known to run on a T4 with Qwen3. With GGUF set, llama.cpp
answers instead (training/llama_gpu.py), from the same 4-bit file her scores come from.

    gh workflow run train.yml -f track=practice        # push a round; the coder's next round reads its output

Output: practice-rows.jsonl ({kind, entry, messages}) and practice-report.txt. Lines starting with PRACTICE reach the log.
Settings from the environment: SEED, PRACTICE_MIN (answering minutes), TASKS, TRIES, GGUF (a link to the base's 4-bit file)
and THINK, the reasoning tokens a base that reasons first may write before its answer (track.py's SETTINGS). Only what
follows them is tested. vLLM drops an answer whose reasoning ran past them; llama.cpp ends it there in WRAP_UP's words, as
the scorer and the Mac do. Needs a GPU, so only --check runs anywhere else:

    python3 training/kaggle/practice/kernel.py --check
"""
import json
import os
import random
import subprocess
import sys
import time

BASE = os.environ.get("BASE", "Qwen/Qwen3-4B-Instruct-2507")
SEED = int(os.environ.get("SEED", "0"))
PRACTICE_MIN = float(os.environ.get("PRACTICE_MIN", "90"))
THINK = int(os.environ.get("THINK", "0"))
TASKS = int(os.environ.get("TASKS", "5000"))  # more than the clock allows; a round stops at PRACTICE_MIN
SHELL_TASKS = int(os.environ.get("SHELL_TASKS", "0" if THINK else "900"))  # terminal jobs among them, training/shell_practice.py
TRIES = int(os.environ.get("TRIES", "4"))
GGUF = os.environ.get("GGUF", "")
LORA = os.environ.get("LORA", "")  # her last adapter as a GGUF file: she answers with what she knows by now, not as the untrained base
SEQS = int(os.environ.get("SEQS", "24" if GGUF else "16" if THINK else "48"))  # answers written at once on a T4: vLLM's default of 256 kept throwing half-written ones away
TEST_MIN = float(os.environ.get("TEST_MIN", "50"))  # testing may run this long after the answering stops, then the rest go untested
TEST_UNTIL = [float("inf")]
WORK = "/kaggle/working"
SCRATCH = "/tmp/practice"
VLLM, EXCLUDE_NEWER = "vllm==0.8.5.post1", "2025-05-20"

WORKER = '''"""One vLLM on one GPU: answers its share of the tasks until the clock stops it, a line per task."""
import json, os, sys, time
from vllm import LLM, SamplingParams
tasks, out, minutes, tries, seed = json.load(open(sys.argv[1])), sys.argv[2], float(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
think = int(sys.argv[7])  # reasoning tokens before the answer
llm = LLM(model=sys.argv[6], dtype="half", max_model_len=max(6144, think + 4096), gpu_memory_utilization=0.92, seed=seed, enable_prefix_caching=True,
          max_num_seqs=int(sys.argv[8]))
until, tokens, began = time.time() + minutes * 60, 0, time.time()
token = llm.get_tokenizer().convert_tokens_to_ids
params = SamplingParams(n=tries, max_tokens=1536 + think, stop_token_ids=[token("<|im_end|>")], **({"temperature": 0.6, "top_p": 0.95, "top_k": 20} if think else {"temperature": 0.8, "top_p": 0.95}))
end, step = token("</think>"), 32 if think else 64
def done(o):
    """Whether an answer ended by itself, its reasoning inside the budget."""
    return o.finish_reason == "stop" and (not think or end in list(o.token_ids)[:think])
with open(out, "w") as f:
    for i in range(0, len(tasks), step):
        if time.time() > until:
            break
        part = tasks[i:i + step]
        for t, got in zip(part, llm.chat([t["ask"] for t in part], params, use_tqdm=False)):
            tokens += sum(len(o.token_ids) for o in got.outputs)
            f.write(json.dumps({"i": t["i"], "replies": [[o.text, done(o)] for o in got.outputs]}) + "\\n")
        f.flush()
        print(f"worker {out[-7]}: {i + len(part)} tasks, {tokens / (time.time() - began):.0f} tok/s", flush=True)
'''


def shares(tasks, n):
    """The tasks dealt out to n workers, each with its number."""
    return [[{"i": i, "ask": t["ask"]} for i, t in enumerate(tasks) if i % n == k] for k in range(n)]


def new_lines(handle, rest):
    """(whole JSON lines written since the last look, the unfinished rest)."""
    text = rest + handle.read()
    whole, _, rest = text.rpartition("\n")
    return [json.loads(line) for line in whole.split("\n") if line], rest


def tested(task, reply, finished):
    """Whether a finished answer passes its tests, or None when the testing clock ran out before its turn. One that
    cannot even be written down or run is wrong, never the end of the round."""
    if time.time() > TEST_UNTIL[0]:
        return None  # compilers are slow: an untested answer is left out, never counted as wrong
    try:
        reply.encode()  # a character cut in half cannot be written to a file, or learned from
        return bool(finished and (shell_right(task, reply) if task["kind"] == "shell" else right(task, block(said(reply)))))  # noqa: F821, training/practice.py
    except Exception as e:  # noqa: BLE001, seen 2026-12-18: one bad character threw away 75 minutes of answers
        print(f"answer not tested: {type(e).__name__}: {str(e)[:120]}", flush=True)
        return False


def drop_untested(tried):
    """tried without the answers nobody got to test, and without the tasks left with none. Says how many."""
    kept = [(task, [a for a in answers if a[2] is not None]) for task, answers in tried]
    lost = sum(len(a) for _, a in tried) - sum(len(a) for _, a in kept)
    print(f"PRACTICE self untested {lost} answers of {sum(len(a) for _, a in tried)}", flush=True)
    return [(task, answers) for task, answers in kept if answers]


def install():
    """vLLM in its own environment; returns its Python. Raises when it cannot be built."""
    env = f"{SCRATCH}/env"
    uv = [sys.executable, "-m", "uv"]
    subprocess.run(uv + ["venv", "--python", "3.11", env], check=True, timeout=600)
    subprocess.run(uv + ["pip", "install", "-q", "--python", f"{env}/bin/python", "--exclude-newer", EXCLUDE_NEWER, VLLM,
                         "setuptools>=77.0.3,<80", "six"], check=True, timeout=1800)  # vLLM lists these two for Python 3.12 up, but its torch needs them here too
    subprocess.run([f"{env}/bin/python", "-c", "from vllm import LLM"], check=True, timeout=600, env=dict(os.environ, PYTHONPATH=""))  # fail here, not after the tasks
    return f"{env}/bin/python"


def answer(python, tasks, gpus):
    """Start a worker on each GPU and test her answers as they land. Returns [(task, [(reply, finished, passed), ...])]."""
    from concurrent.futures import ThreadPoolExecutor
    with open(f"{SCRATCH}/worker.py", "w") as f:
        f.write(WORKER)
    procs, files, jobs = [], [], []
    for k, part in enumerate(shares(tasks, gpus)):
        with open(f"{SCRATCH}/tasks-{k}.json", "w") as f:
            json.dump(part, f)
        out = f"{SCRATCH}/out-{k}.jsonl"
        files.append(open(out, "w+"))
        log = open(f"{WORK}/worker-{k}.txt", "w")
        procs.append(subprocess.Popen([python, f"{SCRATCH}/worker.py", f"{SCRATCH}/tasks-{k}.json", out, str(PRACTICE_MIN), str(TRIES), str(SEED), BASE, str(THINK), str(SEQS)],
                                      env=dict(os.environ, CUDA_VISIBLE_DEVICES=str(k), PYTHONPATH=""), stdout=log, stderr=subprocess.STDOUT))
    rests = [""] * gpus
    TEST_UNTIL[0] = time.time() + (PRACTICE_MIN + TEST_MIN + 8) * 60  # 8: about what the model takes to load
    with ThreadPoolExecutor(max_workers=max(2, (os.cpu_count() or 4) - 1)) as pool:
        running = True
        while running:
            running = any(p.poll() is None for p in procs)  # read once more after the last worker ends
            for k, f in enumerate(files):
                got, rests[k] = new_lines(f, rests[k])
                for line in got:
                    task = tasks[line["i"]]
                    jobs.append((task, [(r, ok, pool.submit(tested, task, r, ok)) for r, ok in line["replies"]]))
            time.sleep(5 if running else 0)
        for k, p in enumerate(procs):
            print(f"worker {k} exit {p.returncode}\n" + open(f"{WORK}/worker-{k}.txt").read()[-1500:], flush=True)
        return drop_untested([(task, [(r, ok, job.result()) for r, ok, job in answers]) for task, answers in jobs])


def answer_llama(tasks, at):
    """The same from llama.cpp's servers at these addresses (training/llama_gpu.py): SEQS answers at once on each GPU. What
    the clock or a dead server stopped is left out."""
    from concurrent.futures import ThreadPoolExecutor
    began, tokens, done = time.time(), [], []
    until = began + PRACTICE_MIN * 60
    TEST_UNTIL[0] = until + TEST_MIN * 60
    how = {"max_tokens": 1536 + THINK, "top_p": 0.95, **({"temperature": 0.6, "top_k": 20} if THINK else {"temperature": 0.8})}

    def tries(job, address):
        """(task, her answers to it), each already on its way to the tests."""
        i, task = job
        answers = []
        for k in range(TRIES):
            if time.time() > until:
                break
            try:
                reply, ended, n = answer_one(address, task["ask"], THINK, seed=SEED * 1_000_003 + i * TRIES + k, **how)  # noqa: F821, training/llama_gpu.py
            except (OSError, ValueError, KeyError) as e:
                print(f"no answer: {type(e).__name__}: {str(e)[:120]}", flush=True)
                up(address, 300)  # noqa: F821
                continue
            answers.append((reply, ended, testing.submit(tested, task, reply, ended)))
            tokens.append(n)
        done.append(i)
        if len(done) % 64 == 0:
            print(f"{len(done)} tasks, {len(tokens)} answers, {sum(tokens) / (time.time() - began):.0f} tok/s, {(time.time() - began) / 60:.0f} min", flush=True)
        return task, answers
    with ThreadPoolExecutor(max_workers=max(2, (os.cpu_count() or 4) - 1)) as testing:
        tried = on_cards(at, SEQS, tries, list(enumerate(tasks)))  # noqa: F821
        return drop_untested([(task, [(r, ok, job.result()) for r, ok, job in answers]) for task, answers in tried if answers])


def out_of_time(tried):
    """The report's line on answers whose thinking had to be ended: how many, and how many were right all the same."""
    cut = [ok for _, answers in tried for reply, _, ok in answers if reply.partition("</think>")[0].rstrip().endswith(WRAP_UP)]  # noqa: F821
    return f"PRACTICE self out of thinking time {len(cut)} of {sum(len(a) for _, a in tried)} answers, {sum(cut)} of them right"


def main():
    """Install, read the tasks, answer, test, pick, write."""
    from concurrent.futures import ThreadPoolExecutor
    os.makedirs(SCRATCH, exist_ok=True)
    began = time.time()
    gpus = len([x for x in subprocess.run(["nvidia-smi", "-L"], capture_output=True, text=True).stdout.splitlines() if x.startswith("GPU")])
    if not gpus:
        sys.exit("No GPU. On Kaggle: Accelerator: GPU T4 x2.")
    subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv", "nodejs-wheel-binaries==22.20.0"], check=True, timeout=600)
    engine = start_cards(*get_llama(GGUF), gpus, SEQS, THINK, *(["--lora", LORA] if LORA else [])) if GGUF else install()  # noqa: F821, the servers' addresses, or vLLM's Python
    print(f"{'llama.cpp' if GGUF else 'vLLM'} in after {(time.time() - began) / 60:.1f} min, {gpus} GPUs", flush=True)
    langs = lang_install(list(LANG_WEIGHTS)) if SHARES["lang"] else []  # noqa: F821, training/lang_rows.py: only what builds here is practised
    print(f"PRACTICE self languages {len(langs)}: {' '.join(langs)}, ready after {(time.time() - began) / 60:.1f} min", flush=True)
    tasks = load_tasks(SEED, TASKS, langs=langs) + shell_tasks(CODE_SYSTEM, HANDS, SEED, SHELL_TASKS)  # noqa: F821, training/practice.py and shell_practice.py
    random.Random(SEED).shuffle(tasks)
    if not GGUF:
        from huggingface_hub import snapshot_download
        snapshot_download(BASE)
    print(f"tasks and model in after {(time.time() - began) / 60:.1f} min", flush=True)
    tried = answer_llama(tasks, engine) if GGUF else answer(engine, tasks, gpus)
    if GGUF:
        stop_cards()  # noqa: F821
    print(f"answered and tested after {(time.time() - began) / 60:.1f} min", flush=True)
    rows = choose_rows(tried, random.Random(SEED))  # noqa: F821
    if not rows:
        sys.exit("no right answers: the workers' logs say why")
    with open(f"{WORK}/practice-rows.jsonl", "w") as f:
        for i, (task, reply) in enumerate(rows):
            f.write(json.dumps({"kind": task["kind"], "entry": task.get("entry"), "messages": chat_for(CODE_SYSTEM, task, reply, i)}) + "\n")  # noqa: F821
        with ThreadPoolExecutor(max_workers=4) as pool:
            fixes = [] if THINK else fix_rows_of(CODE_SYSTEM, tried, SEED, pool)  # noqa: F821, a fix row has no reasoning to learn
        f.writelines(json.dumps({"kind": "fix", "entry": entry, "messages": chat}) + "\n" for entry, chat in fixes)
    lines = report(tried, rows) + [out_of_time(tried)] * bool(GGUF) + [f"PRACTICE rows fix {len(fixes)}", f"PRACTICE train minutes={(time.time() - began) / 60:.0f}"]  # noqa: F821
    print("\n".join(lines), flush=True)
    with open(f"{WORK}/practice-report.txt", "w") as f:
        f.write("\n".join(lines) + "\n")


def self_check():
    """The pure helpers, and that the worker is Python."""
    import io
    compile(WORKER, "worker.py", "exec")
    parts = shares([{"ask": a} for a in "abc"], 2)
    assert parts == [[{"i": 0, "ask": "a"}, {"i": 2, "ask": "c"}], [{"i": 1, "ask": "b"}]], parts
    assert drop_untested([("a", [("x", True, True), ("y", True, None)]), ("b", [("z", True, None)])]) == [("a", [("x", True, True)])]
    TEST_UNTIL[0] = 0
    assert tested({}, "x", True) is None
    TEST_UNTIL[0] = float("inf")
    assert new_lines(io.StringIO('1}\n{"b": 2}\n{"c"'), '{"a": ') == ([{"a": 1}, {"b": 2}], '{"c"')
    print("practice kernel ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else main()
