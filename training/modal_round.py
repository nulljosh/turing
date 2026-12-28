"""Her coder's round on Modal, for when Kaggle's GPU line does not move: the very script Kaggle runs, on one A10.

training/kaggle/track.py makes the script (bundle), so the recipe is Kaggle's to the letter. This file only gives it a card,
the same files under /kaggle/input, and a place to leave the adapter. .github/workflows/modal-round.yml gathers those files
and starts it; code.yml -f adapter=local scores what comes back.

What it can cost: HOURS is a hard stop, there are no retries and only one card, and most() is the most a round can bill.
Modal gives $30 of computing a month before it charges (modal.com/pricing, read 2026-12-28).

    modal run --detach training/modal_round.py --inputs round --seed 220                # the round
    modal run --detach training/modal_round.py --inputs round --seed 220 --minutes 25   # a short try of the same thing
    python3 training/modal_round.py --check                                             # no network, no modal
"""
import os
import subprocess
import sys
import tarfile

try:
    import modal
except ImportError:  # the check and the tests run without it
    modal = None

CARD, HOURS, CORES, MEMORY = "A10", 6, 4, 32  # MEMORY in GiB
PRICE = {"card": 0.000275, "core": 0.0000131, "gib": 0.00000222}  # dollars a second, modal.com/pricing 2026-12-28
# what Kaggle ran her last finished coder round on (seed 209): looped.py leans on this transformers
PACKAGES = ("torch==2.11.0", "transformers==5.20.2", "peft==0.21.2", "bitsandbytes==0.50.2", "accelerate", "datasets==4.8.5")
# evalplus and the few modules it needs, without what it declares (openai, anthropic, a second transformers): the kernel's own PINS
BARE = ("evalplus==0.3.1", "wget==3.2", "tempdir==0.7.1", "appdirs==1.4.4", "termcolor==2.4.0", "fire==0.7.1", "tree-sitter==0.23.2",
        "tree-sitter-python==0.23.6", "rich==13.9.4", "psutil==6.1.1", "tqdm==4.67.1")
SHELF = "/shelf"  # the Modal volume: in/ what the round reads, out/SEED/ what it leaves
NEEDS = ("practice-rows.jsonl", "train.jsonl", "test.jsonl")


def most(hours=HOURS):
    """The most dollars one round can bill, every second of the limit used."""
    return hours * 3600 * (PRICE["card"] + CORES * PRICE["core"] + MEMORY * PRICE["gib"])


def lacking(folder):
    """What a round needs and folder does not hold: a round without her answers or our held-out files is money for nothing."""
    have = {name for _, _, files in os.walk(folder) for name in files}
    return [name for name in NEEDS if name not in have]


def pack(folder, path):
    """folder as one tar at path, the way code.yml's adapter=local opens it."""
    with tarfile.open(path, "w") as tar:
        tar.add(folder, arcname=os.path.basename(folder))
    return path


def play(script, minutes, work="/kaggle/working", log=None):
    """Run the bundled script as Kaggle would, its words going to the screen and to log. Returns its exit code."""
    os.makedirs(work, exist_ok=True)
    path = os.path.join(work, "kernel.py")
    with open(path, "w") as f:
        f.write(script)
    env = {**os.environ, "BUDGET_MIN": str(minutes), "PYTHONUNBUFFERED": "1", "OUT": os.path.join(work, "coder-adapter")}
    with open(log or os.path.join(work, "round.log"), "w") as out:
        p = subprocess.Popen([sys.executable, path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env, cwd=work)
        for line in p.stdout:
            print(line, end="", flush=True)
            out.write(line)
            out.flush()
    return p.wait()


if modal:
    app = modal.App("samantha-coder")
    shelf = modal.Volume.from_name("samantha-coder", create_if_missing=True)
    image = modal.Image.debian_slim(python_version="3.12").pip_install(*PACKAGES).pip_install(*BARE, extra_options="--no-deps")

    @app.function(image=image, gpu=CARD, cpu=CORES, memory=MEMORY * 1024, timeout=HOURS * 3600, retries=0, max_containers=1, volumes={SHELF: shelf})
    def learn(script, seed, minutes):
        """The round itself. Leaves round.log, and adapter.tar when it trained, on the volume."""
        os.makedirs("/kaggle", exist_ok=True)
        os.symlink(f"{SHELF}/in", "/kaggle/input")
        out = f"{SHELF}/out/{seed}"
        if os.path.exists(f"{out}/adapter.tar"):  # an earlier round with this seed must not pass for this one
            os.remove(f"{out}/adapter.tar")
        os.makedirs(out, exist_ok=True)
        try:
            code = play(script, minutes, log=f"{out}/round.log")
            if code == 0:
                pack("/kaggle/working/coder-adapter", f"{out}/adapter.tar")
        finally:
            shelf.commit()  # the log too, when it failed
        if code:
            raise RuntimeError(f"the round stopped with {code}: read round.log")

    @app.local_entrypoint()
    def main(inputs: str, seed: int = 220, minutes: int = 330):
        """Send what the round reads, then start it."""
        gone = lacking(inputs)
        if gone:
            sys.exit(f"{inputs} has no {', '.join(gone)}: nothing started, nothing billed")
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "kaggle"))
        import track
        with shelf.batch_upload(force=True) as up:
            up.put_directory(inputs, "/in")
        print(f"seed {seed}, one {CARD}, at most ${most():.2f}", flush=True)
        learn.remote(track.bundle("coder", seed), seed, minutes)


def self_check():
    """The parts that need no card."""
    import tempfile
    assert 6 < most() < 10, most()
    with tempfile.TemporaryDirectory() as d:
        assert lacking(d) == list(NEEDS)
        os.makedirs(os.path.join(d, "a", "turing-own-code"))
        for name in NEEDS:
            open(os.path.join(d, "a", "turing-own-code", name), "w").close()
        assert lacking(d) == []
        work = os.path.join(d, "work")
        script = "import os\nos.makedirs(os.environ['OUT'])\nopen(os.environ['OUT'] + '/adapter_config.json', 'w').write('{}')\nprint('budget', os.environ['BUDGET_MIN'])\n"
        assert play(script, 25, work) == 0 and open(os.path.join(work, "round.log")).read() == "budget 25\n"
        with tarfile.open(pack(os.path.join(work, "coder-adapter"), os.path.join(d, "adapter.tar"))) as tar:
            assert "coder-adapter/adapter_config.json" in tar.getnames()
        assert play("raise SystemExit(3)", 25, work) == 3
    print("modal_round ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else print(__doc__)
