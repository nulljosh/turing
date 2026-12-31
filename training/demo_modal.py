"""Her practice at demos on a rented GPU: she writes an animation for each of training/demo_scenes.py's scenes, many times over,
and only her own that run well and look like their scene become rows. 2026-12-31: until then no row was a demo at all, and the
site is full of demos. The twelve scenes the site shows are not here, so they stay a fair test.

An animation is kept when it plays without a fault, moves without flicker (PLAY), and a picture model that was never told the
scene picks its caption near the top of all of them: "a maze" that was only stripes passed the player alone.
It loads a model on the rented card only: on a person's own computer app/ram_guard.py decides, and this never asks it.

    modal run training/demo_modal.py --lora her.gguf --seed 231 --tries 9     # leaves in/demo-231/practice-rows.jsonl on the volume
    modal run training/demo_modal.py --lora her.gguf --seed 9001 --tries 6 --test    # the site's twelve scenes, scored, no rows
    modal run training/demo_modal.py::recover --seed 231    # after program() learned to read more: what the run dropped, once more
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
SEQS, ROOM = 22, 8192     # answers at once, and the tokens of memory each has for itself: 253 tokens a second from one shared pool, 742 like this, 2026-12-31
THINK, MOST = 4096, 6600  # what she is given at work; at 3,000 she was often cut off and then answered nothing
KEEP_A_SCENE, NEAR, TIMES = 3, 8, 3  # rows a scene, how near the top of all captions its own must come, and how often a round shows her each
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
    """draw.js out of one reply with its reasoning, or None: no end to the thinking, no program, or one that asks for more than draw and set."""
    head, mark, answer = reply.partition("</think>")
    if not mark or "</think>" in answer:
        return None
    read = parts()
    found = [body for path, body in read.edits_in(read.plain(answer)) if os.path.basename(path) == "draw.js"]
    if not found:  # a fence with no name at all: hers all the same, and the row gives it its name
        found = [b for b in re.findall(r"^```(?:js|javascript)[^\n]*\n(.*?)\n```", answer, re.M | re.S) if "function draw" in b]
    if len(found) != 1 or "```" in found[0] or not re.search(r"\bfunction draw\s*\(", found[0]):
        return None
    bare = re.sub(r"//[^\n]*|/\*.*?\*/", "", found[0], flags=re.S)
    return None if re.search(r"\b(require|process|document|window|eval|console|module|import|export)\b", bare) else found[0].strip("\n")


def lesson(reply, code):
    """The answer she learns: her thinking and her program word for word, in the form her terminal reads. What she said after it goes:
    she had run nothing yet and still wrote that it plays well."""
    return reply.partition("</think>")[0].strip() + f"\n</think>\n\n--- draw.js\n{code}\n---\nRUN node play.js"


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
            rows.append({"kind": "js", "entry": None, "messages": chat, "scene": scene, "times": TIMES})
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
    def write(seed, tries, minutes, lora, test=False):
        """Her answers, played. Leaves every one that plays well on the volume as it goes, and returns how many."""
        import random
        import threading
        import time
        import urllib.request
        from concurrent.futures import ThreadPoolExecutor
        from demo_scenes import SCENES, TEST
        sys.path.insert(0, "/repo/app")
        import code_cli
        os.environ["LD_LIBRARY_PATH"] = "/llama:" + os.environ.get("LD_LIBRARY_PATH", "")
        log = open("/tmp/server.log", "w")
        server = subprocess.Popen(["/llama/llama-server", "-m", "/llama/model.gguf", "--lora", lora, "-ngl", "99", "--host", "127.0.0.1", "--port", "8000", "-np", str(SEQS),
                                   "--no-kv-unified", "-c", str(SEQS * ROOM), "-fa", "on", "--no-webui", "--timeout", "3600", "--reasoning", "on",
                                   "--reasoning-format", "none", "--reasoning-budget", str(THINK), "--reasoning-budget-message", WRAP], stdout=log, stderr=log)
        for _ in range(200):
            try:
                urllib.request.urlopen("http://127.0.0.1:8000/health", timeout=3)
                break
            except OSError:
                time.sleep(2)
        else:
            raise RuntimeError(open("/tmp/server.log").read()[-3000:])
        jobs = [(n, say, k) for k in range(tries) for n, say in (TEST if test else SCENES)]   # every scene once before any scene twice
        until, lock, seen, kept = time.time() + minutes * 60, threading.Lock(), {"asked": 0, "written": 0, "plays": 0, "tokens": 0, "failed": 0, "too long": 0, "nothing said": 0}, []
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
                with urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8000/v1/chat/completions", json.dumps(body).encode(),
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
                seen["too long"] += got["choices"][0]["finish_reason"] != "stop"
                seen["nothing said"] += not reply.partition("</think>")[2].strip()
                if not fine:  # kept apart, to read what went wrong
                    with open(f"{folder}/dropped.jsonl", "a") as f:
                        f.write(json.dumps({"scene": name, "code": bool(code), "reply": reply, "ask": k % len(ASKS), "chat": chat}) + "\n")
                seen["tokens"] += got.get("usage", {}).get("completion_tokens", 0)
                if i < 2:
                    print("DEMO first answer:", reply[:300], "\n...\n", reply[-500:], flush=True)
                if fine:
                    kept.append(i)
                    json.dump({"scene": name, "ask": k % len(ASKS), "code": code, "frames": frames.hex(), "messages": [*chat, {"role": "assistant", "content": lesson(reply, code)}]}, open(f"{folder}/{i}.json", "w"))
                if seen["asked"] in (5, 20) or seen["asked"] % 50 == 0:
                    shelf.commit()
                    print("DEMO", seen, f"{seen['tokens'] / (time.time() - began):.0f} tok/s, {(time.time() - began) / 60:.0f} min", flush=True)
        began = time.time()
        with ThreadPoolExecutor(SEQS) as pool:
            list(pool.map(one, range(len(jobs))))
        server.kill()
        print("DEMO wrote", seen, flush=True)
        shelf.commit()
        return len(kept), seen["asked"]

    @app.function(image=image, cpu=8, memory=8192, timeout=2400, retries=0, volumes={SHELF: shelf})
    def again(seed):
        """Reads the answers a run dropped once more, with today's program(): what plays well now joins the rest."""
        import collections
        import glob
        from concurrent.futures import ThreadPoolExecutor
        from demo_scenes import SCENES
        sys.path.insert(0, "/repo/app")
        import code_cli
        folder, say, turn = f"{SHELF}/out/demo-{seed}", dict(SCENES), collections.Counter()
        for path in glob.glob(f"{folder}/[0-9]*.json"):  # the ones kept already, their answer put in the form she learns
            d = json.load(open(path))
            d["messages"][-1]["content"] = lesson(d["messages"][-1]["content"], d["code"])
            json.dump(d, open(path, "w"))
            turn[d["scene"]] += 1
        root = os.path.expanduser("~/demo-0")
        os.makedirs(root)
        with open(os.path.join(root, "play.js"), "w") as f:
            f.write(PLAY)
        system = code_cli.Session(root, confirm=lambda q: False, say=lambda t: None).messages[0]
        jobs = []
        for n, line in enumerate(open(f"{folder}/dropped.jsonl")):
            d = json.loads(line)
            if d["scene"] not in say:
                continue
            ask = d.get("ask", turn[d["scene"]] % len(ASKS))  # the first run did not keep which way it was asked
            turn[d["scene"]] += 1
            at = re.search(r"/root/((?:job|demo|art|screen)-\d+)", d["reply"])
            here = json.loads(json.dumps(system).replace("/root/demo-0", "/root/" + at.group(1))) if at else system
            jobs.append((n, d, ask, d.get("chat") or [here, {"role": "user", "content": ASKS[ask].format(say[d["scene"]])}]))

        def one(job):
            """One dropped answer, played."""
            n, d, ask, chat = job
            code = program(d["reply"])
            fine, frames = plays(code) if code else (False, b"")
            if fine:
                json.dump({"scene": d["scene"], "ask": ask, "code": code, "frames": frames.hex(),
                           "messages": [*chat, {"role": "assistant", "content": lesson(d["reply"], code)}]}, open(f"{folder}/{100000 + n}.json", "w"))
            return bool(code), fine
        with ThreadPoolExecutor(8) as pool:
            ends = list(pool.map(one, jobs))
        shelf.commit()
        print(f"DEMO again: of {len(ends)} dropped, {sum(c for c, _ in ends)} hold a program and {sum(f for _, f in ends)} play well", flush=True)

    @app.function(image=looks, gpu="T4", memory=8192, timeout=1200, retries=0, volumes={SHELF: shelf})
    def judge(seed, asked=0, test=False):
        """Whether each looks like its scene, by a picture model that sees only pixels. Leaves the rows where the coder round reads them."""
        import glob
        import torch
        from demo_scenes import SCENES, TEST
        from PIL import Image
        from transformers import CLIPModel, CLIPProcessor
        shelf.reload()
        name = "openai/clip-vit-large-patch14"
        model, prep = CLIPModel.from_pretrained(name).cuda().eval(), CLIPProcessor.from_pretrained(name)
        every = SCENES + TEST if test else SCENES
        names, good = [n for n, _ in every], []

        def unit(x):
            """Features of length one, whichever shape this transformers hands back."""
            x = getattr(x, "pooler_output", x)
            return x / x.norm(dim=-1, keepdim=True)
        with torch.no_grad():
            words = unit(model.get_text_features(**prep(text=[f"pixel art of a {n}: {say}" for n, say in every], return_tensors="pt", padding=True, truncation=True).to("cuda")))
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
        if test:  # a score, and nothing left where a round would read it
            near = {n: sum(r[0] == n and r[2] < NEAR for r in ranked) for n, _ in TEST}
            return print(f"DEMO TEST seed {seed}: plays well {len(good)} of {asked}, and looks like its scene {sum(near.values())} of {asked}; by scene {near}", flush=True)
        rows = choose(ranked)
        out = f"{SHELF}/in/demo-{seed}"
        os.makedirs(out, exist_ok=True)
        with open(f"{out}/practice-rows.jsonl", "w") as f:
            f.writelines(json.dumps(r) + "\n" for r in rows)
        shelf.commit()
        print(f"DEMO judged {len(good)}, its own caption first for {sum(r[2] == 0 for r in ranked)}, in the first {NEAR} for {sum(r[2] < NEAR for r in ranked)}; "
              f"rows={len(rows)} of {len({r['scene'] for r in rows})} scenes", flush=True)

    @app.local_entrypoint()
    def recover(seed: int):
        """The answers a run dropped, read again, then judged again with the rest."""
        again.remote(seed)
        judge.remote(seed)

    @app.local_entrypoint()
    def main(lora: str, seed: int = 231, tries: int = 9, minutes: int = 60, test: bool = False):
        """Send her adapter, have her write, then judge."""
        if not 0 < minutes <= HOURS * 60 - 15:
            sys.exit("minutes must leave 15 for loading: nothing started, nothing billed")
        with shelf.batch_upload(force=True) as up:
            up.put_file(lora, f"/lora/demo-{seed}.gguf")
        good, asked = write.remote(seed, tries, minutes, f"{SHELF}/lora/demo-{seed}.gguf", test)
        print(f"plays well: {good} of {asked}", flush=True)
        judge.remote(seed, asked, test)


def self_check():
    """The parts that need no card: reading a reply, choosing rows, and the player when node is here."""
    import shutil
    good = "function draw(t, set) { for (let y = 0; y < 90; y++) for (let x = 0; x < 160; x++) set(x, y, x + t * 9, y * 2, 120); }"
    assert program(f"I think.</think>\nHere.\n--- draw.js\n{good}\n---\nRUN node play.js") == good
    assert program(f"never ends\n--- draw.js\n{good}\n---\nRUN node play.js") is None
    assert program(f"a</think>--- play.js\n{good}\n---\nRUN node play.js") is None and program("a</think>") is None
    assert program(f"a</think>```js\n// no require here\n{good}\n```\nIt PLAYS WELL.").endswith(good) and program(f"a</think>```js\nrequire('fs');\n{good}\n```") is None
    assert program(lesson("a</think>x", good)) == good and "PLAYS" not in lesson("a</think>PLAYS WELL", good)
    rows = choose([("a", 0, 0, .9, "x"), ("a", 0, 1, .8, "y"), ("a", 1, 2, .5, "z"), ("b", 0, NEAR, .9, "no")])
    assert [r["messages"] for r in rows] == ["x", "z"]
    if shutil.which("node"):
        assert plays(good)[0] and len(plays(good)[1]) == 5 * 43200
        assert not plays("function draw(t, set) { for (let y = 0; y < 90; y++) for (let x = 0; x < 160; x++) set(x, y, Math.random() * 255, Math.random() * 255, 90); }")[0]
        assert not plays("function draw(t, set) { while (0) {} }")[0] and not plays("not code")[0]
    print("demo_modal ok")


if __name__ == "__main__":
    self_check() if "--check" in sys.argv else print(__doc__)
