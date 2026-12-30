"""llama.cpp on Kaggle's T4s, one server a card: the version, 4-bit file and thinking budget her scorer uses
(.github/workflows/code.yml). It runs designs vLLM does not know, and keeps its sums out of half precision.
training/kaggle/track.py puts this file above the practice and score kernels, which hand on_cards() their questions.
It loads a model on Kaggle's machines only: on a person's own computer app/ram_guard.py decides, and this never asks it.

    python3 training/llama_gpu.py --check      # a stand-in server that dies at its first question, no model
"""
import itertools
import json
import os
import subprocess
import sys
import threading
import time
import urllib.request

LLAMA = "b13107"  # code.yml's LLAMA_TAG, and its words for when the thinking has to end:
WRAP_UP = "Time is short, so I will give the solution now, based on the thinking so far."
LLAMA_HOME = "/tmp/llama"
POOL = int(os.environ.get("POOL", "110592"))  # tokens a T4 can remember beside a 3 GB model, shared by its answers: Nanbeige's 44 passes take 96 KB each at half size (q8_0)
CARDS, RESTART = {}, threading.Lock()  # {address: [command, environment, process]}


def unpack(url, folder):
    """Download a .tar.gz into this folder, without the folder it is packed in."""
    os.makedirs(folder, exist_ok=True)
    subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", f"{folder}.tgz", url], check=True, timeout=900)
    subprocess.run(["tar", "-xzf", f"{folder}.tgz", "--strip-components=1", "-C", folder], check=True, timeout=600)


def with_libs(folder):
    """The environment for a server in this folder: its own libraries first, then the machine's, where the GPU's driver is.
    Without the second half llama.cpp says it has no GPU (2026-12-25, Kaggle keeps the driver outside the usual places)."""
    return dict(os.environ, LD_LIBRARY_PATH=os.pathsep.join(filter(None, (folder, os.environ.get("LD_LIBRARY_PATH")))))


def get_llama(gguf):
    """(the server, the model file): llama.cpp's own GPU build, the CUDA files it was made with, and the GGUF at this
    link. Stops when the server sees no GPU: it would answer on the processor, at two words a second."""
    if not os.path.isdir("/kaggle"):
        sys.exit("only on Kaggle: on your own computer app/ram_guard.py decides what may load")
    page = f"https://github.com/ggml-org/llama.cpp/releases/download/{LLAMA}"
    for name in (f"llama-{LLAMA}-bin-ubuntu-cuda-12.8-x64", f"cudart-llama-{LLAMA}-bin-ubuntu-cuda-12.8-x64"):
        unpack(f"{page}/{name}.tar.gz", LLAMA_HOME)
    subprocess.run(["curl", "-fsSL", "--retry", "3", "-o", f"{LLAMA_HOME}/model.gguf", gguf], check=True, timeout=1800)
    exe = f"{LLAMA_HOME}/llama-server"
    seen = subprocess.run([exe, "--list-devices"], capture_output=True, text=True, timeout=300, env=with_libs(LLAMA_HOME))
    print(seen.stdout[-600:], flush=True)
    if "CUDA0" not in seen.stdout:
        sys.exit("llama.cpp sees no GPU here:\n" + seen.stderr[-2000:])
    return exe, f"{LLAMA_HOME}/model.gguf"


def start_card(exe, model, card, seqs, think, *more):
    """Start this card's server, seqs answers at once, and return its address. They share POOL, so a long answer borrows
    from the short ones."""
    port = str(8100 + card)
    at = f"http://127.0.0.1:{port}"
    flags = ["-m", model, "--device", "CUDA0", "-ngl", "99", "--host", "127.0.0.1", "--port", port, "-np", str(seqs), "--kv-unified", "-c", str(POOL),
             "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "--cache-ram", "0", "--no-webui", "--threads-http", str(seqs + 4), "--timeout", "3600",
             "--reasoning", "on" if think else "off", "--reasoning-budget", str(think), "--reasoning-budget-message", WRAP_UP, *more]
    CARDS[at] = [[exe, *flags], dict(with_libs(os.path.dirname(exe)), CUDA_VISIBLE_DEVICES=str(card)), None]
    with RESTART:
        launch(at)
    return at


def launch(at):
    """Start the server of this address, its words added to its log."""
    with open(server_log(at), "a") as log:
        CARDS[at][2] = subprocess.Popen(CARDS[at][0], env=CARDS[at][1], stdout=log, stderr=subprocess.STDOUT)


def server_log(at):
    """Where the server of this address writes its log."""
    return os.path.join(os.environ.get("SERVER_LOGS", "/tmp"), f"llama-{at[-4:]}.log")


def start_cards(exe, model, cards, seqs, think, *more):
    """Every card's server, up and answering: their addresses. Stops with the log's end when one never comes up."""
    at = [start_card(exe, model, k, seqs, think, *more) for k in range(cards)]
    for a in at:
        if not up(a, 420):
            with open(server_log(a)) as f:
                print(f.read()[-3000:], flush=True)
            stop_cards()
            sys.exit(f"the server at {a} never came up")
    return at


def stop_cards():
    """End every server."""
    with RESTART:
        while CARDS:
            server = CARDS.popitem()[1][2]
            server.kill()
            server.wait()


def call(at, path, body=None, wait=3600):
    """One request to a server, its answer as a dict."""
    ask = urllib.request.Request(at + path, body and json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(ask, timeout=wait) as r:
        return json.load(r)


def up(at, seconds):
    """Whether the server answers within so many seconds: a model takes one or two minutes to load. One that died is
    started again first, by whoever asks."""
    end = time.time() + seconds
    while time.time() < end:
        with RESTART:
            if at in CARDS and CARDS[at][2].poll() is not None:
                print(f"the server at {at} ended ({CARDS[at][2].returncode}), starting it again", flush=True)
                launch(at)
        try:
            return bool(call(at, "/health", wait=5))
        except (OSError, ValueError):
            time.sleep(1)
    return False


def answer_one(at, chat, think, **how):
    """(reply, whether it ended by itself, its length in tokens). A reasoning model's reply is as its chat template wants it
    back: the reasoning, </think>, the answer. how is the request's own settings: temperature, seed, max_tokens."""
    got = call(at, "/v1/chat/completions", {"messages": chat, "min_p": 0, **how})
    said, ended = got["choices"][0]["message"], got["choices"][0]["finish_reason"] == "stop"
    text = said.get("content") or ""
    return (said.get("reasoning_content") or "").strip() + "\n</think>\n\n" + text if think else text, ended and bool(text), got["usage"]["completion_tokens"]


def on_cards(at, seqs, work, jobs):
    """[work(job, address) for every job], seqs at once on each card: whoever is free takes the next one."""
    from concurrent.futures import ThreadPoolExecutor
    seat, deal = threading.local(), itertools.cycle(at)

    def sit():
        """Give a new thread its card."""
        seat.at = next(deal)
    with ThreadPoolExecutor(seqs * len(at), initializer=sit) as pool:
        return list(pool.map(lambda job: work(job, seat.at), jobs))


FAKE_SERVER = '''#!/usr/bin/env python3
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
class Fake(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self, got={"status": "ok"}):
        self.send_response(200); self.end_headers(); self.wfile.write(json.dumps(got).encode())
    def do_POST(self):
        said = json.loads(self.rfile.read(int(self.headers["Content-Length"])))["messages"][-1]["content"].upper()
        if not os.path.exists(sys.argv[0] + ".died"):
            open(sys.argv[0] + ".died", "w").close(); os._exit(1)
        self.do_GET({"choices": [{"message": {"reasoning_content": "hm", "content": said}, "finish_reason": "stop"}], "usage": {"completion_tokens": 5}})
ThreadingHTTPServer(("127.0.0.1", int(sys.argv[sys.argv.index("--port") + 1])), Fake).serve_forever()
'''


def fake_llama(folder):
    """A stand-in for the server in this folder, for the checks: it dies at its first question, then answers in capitals."""
    path = os.path.join(folder, "llama-server")
    with open(path, "w") as f:
        f.write(FAKE_SERVER)
    os.chmod(path, 0o755)
    return path


def self_check():
    """Two cards with a stand-in server each: one dies and comes back, and every question still gets its answer."""
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        os.environ["SERVER_LOGS"] = d
        try:
            at = start_cards(fake_llama(d), "model.gguf", 2, 2, 64)

            def work(job, address):
                """Ask until it answers, as a kernel would."""
                while True:
                    try:
                        return address, *answer_one(address, [{"role": "user", "content": job}], 64)
                    except (OSError, ValueError):
                        up(address, 30)
            got = on_cards(at, 2, work, "abcdefgh")
        finally:
            stop_cards()
            del os.environ["SERVER_LOGS"]
    assert [g[1:] for g in got] == [(f"hm\n</think>\n\n{c}", True, 5) for c in "ABCDEFGH"], got
    assert {g[0] for g in got} == set(at), got
    print("llama_gpu ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else print(__doc__)
