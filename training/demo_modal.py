"""Her practice at demos on a rented GPU: she writes an animation for each of training/demo_scenes.py's scenes, many times over,
and only her own that run well and look like their scene become rows. 2026-12-31: until then no row was a demo at all, and the
site is full of demos. The twelve scenes the site shows are not here, so they stay a fair test.

An animation is kept when it plays without a fault, moves without flicker (PLAY), and a picture model that was never told the
scene picks its caption near the top of all of them: "a maze" that was only stripes passed the player alone.
It loads a model on the rented card only: on a person's own computer app/ram_guard.py decides, and this never asks it.

    modal run training/demo_modal.py --lora her.gguf --seed 231 --tries 9     # leaves in/demo-231/practice-rows.jsonl on the volume
    python3 training/demo_modal.py --check
"""
import json
import os
import re
import subprocess
import sys
import tempfile

try:
    import modal
except ImportError:  # --check needs only the standard library
    modal = None

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE) if os.path.basename(HERE) == "training" else "/repo"
TAG, SHELF, HOURS, CARDS = "b13107", "/shelf", 1.4, 1
GGUF = "https://huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF/resolve/main/Nanbeige4.3-3B-Q4_K_M.gguf"
SERVERS, SEQS, ROOM = 4, 10, 60000   # one server picks its words on one processor core, so several share the card
THINK, MOST = 3000, 6000             # she learns to be done thinking sooner than the 4,096 she is given at work
KEEP_A_SCENE, NEAR = 3, 8            # rows a scene, and how near the top of all captions its own must come
WRAP = "Time is short, so I will give the solution now, based on the thinking so far."
RULES = ("It defines one function, `function draw(t, set)`. t is the time in seconds, and set(x, y, r, g, b) colours one pixel: x from 0 to 159, y from 0 at "
         "the top to 89 at the bottom, r, g and b from 0 to 255. The screen is black before every frame, and draw is called 20 times a second. Plain "
         "JavaScript with no require, no canvas and no console.log; variables outside draw keep their values between frames.")
ASKS = ("Write draw.js, an animation for a screen of 160 by 90 pixels. " + RULES + " Make it fill the screen, colourful and smooth. The scene: {}. Then run "
        "`node play.js`, which plays 200 frames and tells you what is wrong.",
        "I want an animation of this: {}. The screen is 160 by 90 pixels. Put it in draw.js. " + RULES + " Check it with `node play.js`.",
        "Make draw.js show this on a 160 by 90 screen: {}. " + RULES + " Every thing in the scene should be easy to recognise. Run `node play.js` when it is written.")
PLAY = r"""// Plays draw.js for 200 frames without a screen, and says what is wrong with it.
const fs = require('fs'), W = 160, H = 90;
let px = new Uint8Array(W * H * 3), bad = 0, off = 0;
function set(x, y, r, g, b) {
  x = Math.floor(x); y = Math.floor(y);
  if (![x, y, r, g, b].every(Number.isFinite)) { bad++; return; }
  if (x < 0 || x >= W || y < 0 || y >= H) { off++; return; }
  const c = v => Math.max(0, Math.min(255, Math.round(v))), i = (y * W + x) * 3;
  px[i] = c(r); px[i + 1] = c(g); px[i + 2] = c(b);
}
const draw = new Function(fs.readFileSync(__dirname + '/draw.js', 'utf8') + '\n;return draw;')();
let before = null, moved = 0, lit = 0, jump = 0, colours = new Set(), began = Date.now(), kept = [];
for (let f = 0; f < 200; f++) {
  px = new Uint8Array(W * H * 3);
  draw(f / 20, set);
  let on = 0, diff = 0, far = 0;
  for (let i = 0; i < px.length; i += 3) {
    if (px[i] + px[i + 1] + px[i + 2] > 60) { on++; if (f % 20 === 0) colours.add((px[i] >> 5) * 64 + (px[i + 1] >> 5) * 8 + (px[i + 2] >> 5)); }
    if (before) { const d = Math.abs(px[i] - before[i]) + Math.abs(px[i + 1] - before[i + 1]) + Math.abs(px[i + 2] - before[i + 2]); if (d) diff++; if (d > 150) far++; }
  }
  lit += on / (W * H) / 200; if (diff > 5) moved++; jump += far / (W * H) / 199; before = px;
  if ([20, 60, 100, 140, 180].includes(f)) kept.push(px);
}
const ms = (Date.now() - began) / 200, wrong = [];
if (bad) wrong.push(bad + ' calls of set had a number that is not finite (NaN or undefined)');
if (lit < 0.02) wrong.push('the screen is almost all black: ' + (lit * 100).toFixed(1) + '% of the pixels are lit');
if (colours.size < 4) wrong.push('only ' + colours.size + ' colours');
if (moved < 80) wrong.push('it hardly moves: only ' + moved + ' of 199 frames differ from the one before');
if (jump > 0.12) wrong.push('it flickers: ' + (jump * 100).toFixed(0) + '% of the pixels jump to another colour every frame');
if (ms > 30) wrong.push('too slow: ' + ms.toFixed(0) + ' ms a frame, 30 is the most');
if (process.argv[2]) fs.writeFileSync(process.argv[2], Buffer.concat(kept.map(k => Buffer.from(k))));
console.log(wrong.length ? 'WRONG: ' + wrong.join('; ') : 'PLAYS WELL');
process.exit(wrong.length ? 1 : 0);
"""


def parts():
    """Her terminal's own reading of a reply, so a row teaches exactly what `samantha code` takes."""
    sys.path.insert(0, os.path.join(REPO, "app"))
    import code_reply
    return code_reply


def program(reply):
    """draw.js out of one reply with its reasoning, or None: no end to the thinking, no file, more than one file, words in it."""
    head, mark, answer = reply.partition("</think>")
    if not mark or "</think>" in answer:
        return None
    read = parts()
    edits = read.edits_in(read.plain(answer))
    if len(edits) != 1 or edits[0][0] != "draw.js" or "```" in edits[0][1] or re.search(r"\b(require|process|document|window|eval)\b", edits[0][1]):
        return None
    return edits[0][1] if "RUN node play.js" in answer else None


def plays(code):
    """(whether it plays well, its five moments as raw pixels)."""
    with tempfile.TemporaryDirectory() as d:
        for name, text in (("draw.js", code), ("play.js", PLAY)):
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        try:
            p = subprocess.run(["node", "play.js", "frames"], cwd=d, capture_output=True, text=True, errors="replace", timeout=40, env={"PATH": os.environ["PATH"], "HOME": d})
        except subprocess.TimeoutExpired:
            return False, b""
        return (True, open(os.path.join(d, "frames"), "rb").read()) if p.returncode == 0 and "PLAYS WELL" in p.stdout else (False, b"")


def choose(good):
    """Rows from [(scene, ask number, place of its caption, score, messages)]: the nearest to their scene, one for each way of asking."""
    rows, had = [], {}
    for scene, ask, place, _, chat in sorted(good, key=lambda g: (g[2], -g[3])):
        mine = had.setdefault(scene, set())
        if place < NEAR and ask not in mine and len(mine) < KEEP_A_SCENE:
            mine.add(ask)
            rows.append({"kind": "js", "entry": None, "messages": chat, "scene": scene})
    return rows


if modal:
    app = modal.App("samantha-demo-practice")
    shelf = modal.Volume.from_name("samantha-coder", create_if_missing=True)
    PAGE = f"https://github.com/ggml-org/llama.cpp/releases/download/{TAG}"
    image = (modal.Image.debian_slim(python_version="3.12").apt_install("curl", "libgomp1", "git", "nodejs")
             .run_commands("mkdir -p /llama",
                           f"curl -fsSL --retry 3 {PAGE}/llama-{TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz | tar -xz --strip-components=1 -C /llama",
                           f"curl -fsSL --retry 3 {PAGE}/cudart-llama-{TAG}-bin-ubuntu-cuda-12.8-x64.tar.gz | tar -xz --strip-components=1 -C /llama",
                           f"curl -fsSL --retry 3 -o /llama/model.gguf {GGUF}")
             .add_local_dir(os.path.join(REPO, "app"), "/repo/app", ignore=["**/__pycache__"]).add_local_file(os.path.join(HERE, "demo_scenes.py"), "/root/demo_scenes.py"))
    looks = (modal.Image.debian_slim(python_version="3.12").pip_install("torch==2.11.0", "transformers==5.20.2", "pillow")
             .run_commands("python -c \"from transformers import CLIPModel, CLIPProcessor as P; n='openai/clip-vit-large-patch14'; CLIPModel.from_pretrained(n); P.from_pretrained(n)\"")
             .add_local_file(os.path.join(HERE, "demo_scenes.py"), "/root/demo_scenes.py"))

    @app.function(image=image, gpu="A100-40GB", cpu=16, memory=24576, timeout=int(HOURS * 3600), retries=0, max_containers=CARDS, volumes={SHELF: shelf})
    def write(seed, tries, minutes, lora):
        """Her answers, played. Leaves every one that plays well on the volume as it goes, and returns how many."""
        import random
        import threading
        import time
        import urllib.request
        from concurrent.futures import ThreadPoolExecutor
        from demo_scenes import SCENES
        sys.path.insert(0, "/repo/app")
        import code_cli
        os.environ["LD_LIBRARY_PATH"] = "/llama:" + os.environ.get("LD_LIBRARY_PATH", "")
        log = open("/tmp/server.log", "w")
        servers = [subprocess.Popen(["/llama/llama-server", "-m", "/llama/model.gguf", "--lora", lora, "-ngl", "99", "--host", "127.0.0.1", "--port", str(8000 + k), "-np", str(SEQS),
                                     "--kv-unified", "-c", str(ROOM), "-fa", "on", "-ctk", "q8_0", "-ctv", "q8_0", "--no-webui", "--timeout", "3600", "--reasoning", "on",
                                     "--reasoning-format", "none", "--reasoning-budget", str(THINK), "--reasoning-budget-message", WRAP], stdout=log, stderr=log) for k in range(SERVERS)]
        for k in range(SERVERS):
            for _ in range(200):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{8000 + k}/health", timeout=3)
                    break
                except OSError:
                    time.sleep(2)
            else:
                raise RuntimeError(open("/tmp/server.log").read()[-3000:])
        jobs = [(n, say, k) for k in range(tries) for n, say in SCENES]   # every scene once before any scene twice
        until, lock, seen, kept = time.time() + minutes * 60, threading.Lock(), {"asked": 0, "written": 0, "plays": 0, "tokens": 0, "failed": 0}, []
        folder = f"{SHELF}/out/demo-{seed}"
        os.makedirs(folder, exist_ok=True)

        def one(i):
            """One answer, asked for in one of the three ways, in her terminal's own words."""
            name, say, k = jobs[i]
            if time.time() > until - 60:
                return
            root = os.path.join(os.path.expanduser("~"), f"{random.Random(i).choice(['job', 'demo', 'art', 'screen'])}-{i}")
            os.makedirs(root)
            with open(os.path.join(root, "play.js"), "w") as f:
                f.write(PLAY)
            with lock:
                system = code_cli.Session(root, confirm=lambda q: False, say=lambda t: None).messages[0]
            chat = [system, {"role": "user", "content": ASKS[k % len(ASKS)].format(say)}]
            body = {"messages": chat, "temperature": 0.7, "top_p": 0.95, "top_k": 20, "max_tokens": MOST, "seed": seed * 100003 + i, "samplers": ["top_k", "top_p", "temperature"]}
            try:
                with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{8000 + i % SERVERS}/v1/chat/completions", json.dumps(body).encode(),
                                                                   {"Content-Type": "application/json"}), timeout=max(60, until - time.time())) as r:
                    got = json.load(r)
            except (OSError, ValueError) as e:
                seen["failed"] += 1
                return print("DEMO failed", str(e)[:120], flush=True) if seen["failed"] < 6 else None
            said = got["choices"][0]["message"]
            reply = (said.get("reasoning_content") or "") + ("</think>" if said.get("reasoning_content") else "") + (said.get("content") or "")
            code = program(reply) if got["choices"][0]["finish_reason"] == "stop" else None
            fine, frames = plays(code) if code else (False, b"")
            with lock:
                seen["asked"] += 1
                seen["written"] += bool(code)
                seen["plays"] += fine
                seen["tokens"] += got.get("usage", {}).get("completion_tokens", 0)
                if i < 2:
                    print("DEMO first answer:", reply[:300], "\n...\n", reply[-500:], flush=True)
                if fine:
                    kept.append(i)
                    json.dump({"scene": name, "ask": k % len(ASKS), "code": code, "frames": frames.hex(), "messages": [*chat, {"role": "assistant", "content": reply.strip()}]}, open(f"{folder}/{i}.json", "w"))
                if seen["asked"] % 50 == 0:
                    shelf.commit()
                    print("DEMO", seen, f"{seen['tokens'] / (time.time() - began):.0f} tok/s, {(time.time() - began) / 60:.0f} min", flush=True)
        began = time.time()
        with ThreadPoolExecutor(SERVERS * SEQS) as pool:
            list(pool.map(one, range(len(jobs))))
        for p in servers:
            p.kill()
        print("DEMO wrote", seen, flush=True)
        shelf.commit()
        return len(kept)

    @app.function(image=looks, gpu="T4", memory=8192, timeout=1200, retries=0, volumes={SHELF: shelf})
    def judge(seed):
        """Whether each looks like its scene, by a picture model that sees only pixels. Leaves the rows where the coder round reads them."""
        import glob
        import torch
        from demo_scenes import SCENES
        from PIL import Image
        from transformers import CLIPModel, CLIPProcessor
        shelf.reload()
        name = "openai/clip-vit-large-patch14"
        model, prep = CLIPModel.from_pretrained(name).cuda().eval(), CLIPProcessor.from_pretrained(name)
        names, good = [n for n, _ in SCENES], []

        def unit(x):
            """Features of length one, whichever shape this transformers hands back."""
            x = getattr(x, "pooler_output", x)
            return x / x.norm(dim=-1, keepdim=True)
        with torch.no_grad():
            words = unit(model.get_text_features(**prep(text=[f"pixel art of a {n}: {say}" for n, say in SCENES], return_tensors="pt", padding=True, truncation=True).to("cuda")))
            for path in sorted(glob.glob(f"{SHELF}/out/demo-{seed}/*.json")):
                d = json.load(open(path))
                raw = bytes.fromhex(d["frames"])
                views = [Image.frombytes("RGB", (160, 90), raw[k:k + 43200]).resize((398, 224), Image.NEAREST) for k in range(0, len(raw), 43200)]
                sight = unit(model.get_image_features(**prep(images=views, return_tensors="pt").to("cuda")))
                good.append([d["scene"], d["ask"], (sight @ words.T).mean(0), d["messages"]])
        # how much a caption is liked by every picture is no sign of this one: each caption's own average comes off first
        like = torch.stack([g[2] for g in good])
        like = like - like.mean(0, keepdim=True)
        ranked = [(s, a, int((like[i] > like[i][names.index(s)]).sum()), float(like[i][names.index(s)]), m) for i, (s, a, _, m) in enumerate(good)]
        rows = choose(ranked)
        out = f"{SHELF}/in/demo-{seed}"
        os.makedirs(out, exist_ok=True)
        with open(f"{out}/practice-rows.jsonl", "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        shelf.commit()
        print(f"DEMO judged {len(good)}, its own caption first for {sum(r[2] == 0 for r in ranked)}, in the first {NEAR} for {sum(r[2] < NEAR for r in ranked)}; "
              f"rows={len(rows)} of {len({r['scene'] for r in rows})} scenes", flush=True)

    @app.local_entrypoint()
    def main(lora: str, seed: int = 231, tries: int = 9, minutes: int = 60):
        """Send her adapter, have her write, then judge."""
        if not 0 < minutes <= HOURS * 60 - 15:
            sys.exit("minutes must leave 15 for loading: nothing started, nothing billed")
        with shelf.batch_upload(force=True) as up:
            up.put_file(lora, f"/lora/demo-{seed}.gguf")
        print("plays well:", write.remote(seed, tries, minutes, f"{SHELF}/lora/demo-{seed}.gguf"), flush=True)
        judge.remote(seed)


def self_check():
    """The parts that need no card: reading a reply, choosing rows, and the player when node is here."""
    import shutil
    good = "function draw(t, set) { for (let y = 0; y < 90; y++) for (let x = 0; x < 160; x++) set(x, y, x + t * 9, y * 2, 120); }"
    assert program(f"I think.</think>\nHere.\n--- draw.js\n{good}\n---\nRUN node play.js") == good
    assert program(f"never ends\n--- draw.js\n{good}\n---\nRUN node play.js") is None
    assert program(f"a</think>--- play.js\n{good}\n---\nRUN node play.js") is None and program(f"a</think>--- draw.js\n{good}\n---") is None
    rows = choose([("a", 0, 0, .9, "x"), ("a", 0, 1, .8, "y"), ("a", 1, 2, .5, "z"), ("b", 0, NEAR, .9, "no")])
    assert [r["messages"] for r in rows] == ["x", "z"]
    if shutil.which("node"):
        assert plays(good)[0] and len(plays(good)[1]) == 5 * 43200
        assert not plays("function draw(t, set) { for (let y = 0; y < 90; y++) for (let x = 0; x < 160; x++) set(x, y, Math.random() * 255, Math.random() * 255, 90); }")[0]
        assert not plays("function draw(t, set) { while (0) {} }")[0] and not plays("not code")[0]
    print("demo_modal ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else print(__doc__)
