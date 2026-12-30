"""Open-ended work for her own model, in the real `samantha code` engine, on a throwaway GitHub runner only.

    python3 impress.py NAME OUT    # server on 127.0.0.1:8000

Each job is a request and then up to TURNS more of the same person saying what is still wrong, worked out from what the
program really does and never from reading her code. The transcript and the finished folder are kept."""
import json
import os
import subprocess
import sys
import time

if not os.environ.get("CI"):
    sys.exit("only on a throwaway runner: this runs code a model wrote")
sys.path.insert(0, os.path.join(os.environ["GITHUB_WORKSPACE"], "app"))
import code_cli  # noqa: E402

TURNS = 5
# name: the scene. She writes the whole of draw.js; play.js, which calls it and says what went wrong, is given.
ASK = ("Write draw.js, an animation for a screen of 160 by 90 pixels. It defines one function, `function draw(t, set)`. t is the time in seconds, and "
       "set(x, y, r, g, b) colours one pixel: x from 0 to 159, y from 0 at the top to 89 at the bottom, r, g and b from 0 to 255. The screen is black before "
       "every frame, and draw is called 20 times a second. Plain JavaScript with no require, no canvas and no console.log; variables outside draw keep their "
       "values between frames. Make it fill the screen, colourful and smooth. The scene: {} Then run `node play.js`, which plays 200 frames and tells you what is wrong.")
SCENES = {
    "tree": "a tree grows from the ground, branch by branch, over eight seconds, then leaves appear at the tips. Under a night sky with stars.",
    "stars": "flying through stars: they start near the middle and rush outwards, getting brighter and bigger.",
    "fire": "a fire burning along the bottom of the screen, its flames going from white to yellow to red to black as they rise.",
    "planet": "a round planet lit from the left, with coloured bands that turn, a dark side, and a small moon that goes around it.",
    "snow": "snow falls on dark hills at night, with a small house whose window is lit.",
    "rain": "drops fall on a pond seen from above, and each makes a ring that grows and fades. Rings that meet add up.",
    "life": "Conway's Game of Life on a wrapping board of 80 by 45 cells, two pixels a cell, from a random start. New cells are bright and old ones change colour.",
    "city": "a city skyline at night with lit windows that go on and off, and fireworks bursting above it.",
    "cube": "a wire cube with thick, coloured edges turns in space around two axes, seen in perspective.",
    "sort": "80 coloured bars of random heights get sorted by a real sorting algorithm, a few swaps a frame, then shuffle and start again.",
    "maze": "a maze is carved by depth-first search, then the way from corner to corner is found and drawn in bright colour, then it starts again.",
    "sea": "a sunset over the sea: a sky that goes from purple to orange, a round sun, and waves that glitter below it.",
}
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
let before = null, moved = 0, lit = 0, colours = new Set(), began = Date.now(), kept = [];
for (let f = 0; f < 200; f++) {
  px = new Uint8Array(W * H * 3);
  draw(f / 20, set);
  let on = 0, diff = 0;
  for (let i = 0; i < px.length; i += 3) {
    if (px[i] + px[i + 1] + px[i + 2] > 60) { on++; if (f % 20 === 0) colours.add((px[i] >> 5) * 64 + (px[i + 1] >> 5) * 8 + (px[i + 2] >> 5)); }
    if (before && (px[i] !== before[i] || px[i + 1] !== before[i + 1] || px[i + 2] !== before[i + 2])) diff++;
  }
  lit += on / (W * H) / 200; if (diff > 5) moved++; before = px;
  if ([10, 50, 90, 130, 165, 199].includes(f)) kept.push(px);
}
const ms = (Date.now() - began) / 200, wrong = [];
if (bad) wrong.push(bad + ' calls of set had a number that is not finite (NaN or undefined)');
if (lit < 0.02) wrong.push('the screen is almost all black: ' + (lit * 100).toFixed(1) + '% of the pixels are lit');
if (colours.size < 4) wrong.push('only ' + colours.size + ' colours');
if (moved < 80) wrong.push('it hardly moves: only ' + moved + ' of 199 frames differ from the one before');
if (ms > 30) wrong.push('too slow: ' + ms.toFixed(0) + ' ms a frame, 30 is the most');
if (process.argv[2]) fs.writeFileSync(process.argv[2], Buffer.concat(kept.map(k => Buffer.from(k))));
for (let y = 0; y < H; y += 6) { let row = ''; for (let x = 0; x < W; x += 3) { const i = (y * W + x) * 3; row += ' .:-=+*#%@'[Math.min(9, Math.floor((px[i] + px[i + 1] + px[i + 2]) / 77))]; } console.log(row.trimEnd()); }
console.log('the last frame is above. lit ' + (lit * 100).toFixed(0) + '%, ' + colours.size + ' colours, ' + moved + ' frames moved, ' + ms.toFixed(1) + ' ms a frame, ' + off + ' pixels off the screen');
console.log(wrong.length ? 'WRONG: ' + wrong.join('; ') : 'PLAYS WELL');
process.exit(wrong.length ? 1 : 0);
"""
JOBS = {name: (ASK.format(scene), ["node", "play.js"], lambda out, d: "PLAYS WELL" in out) for name, scene in SCENES.items()}


def sheet(raw, path):
    """Six moments of 160 by 90, three across, each pixel three wide, as a PNG to look at."""
    import struct
    import zlib
    data, rows = open(raw, "rb").read(), []
    for top in (0, 3):
        for y in range(90):
            line = b"".join(data[(k * 14400 + y * 160 + x) * 3:(k * 14400 + y * 160 + x) * 3 + 3] * 3 for k in range(top, top + 3) for x in range(160))
            rows += [b"\0" + line] * 3
    chunk = lambda kind, body: struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))  # noqa: E731
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 1440, 540, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(b"".join(rows))) + chunk(b"IEND", b""))


def nums(out):
    """Every number in a text."""
    found = []
    for word in out.split():
        try:
            found.append(float(word))
        except ValueError:
            pass
    return found


def picture(path):
    """Whether a PPM is a real picture: the right size, with many colours."""
    try:
        data = open(path, "rb").read()
    except OSError:
        return False
    head = data[:60].split()
    if head[:3] not in ([b"P3", b"160", b"100"], [b"P6", b"160", b"100"]):
        return False
    pixels = data.split()[4:] if head[0] == b"P3" else data[-48000:]
    return len(pixels) == 48000 and len({tuple(pixels[i:i + 3]) for i in range(0, 48000, 3)}) > 30


def main(name, out):
    """One job, start to finish."""
    ask, command, good = JOBS[name]
    root = os.path.join(os.path.expanduser("~"), "job-" + name)
    os.makedirs(root)
    os.makedirs(out, exist_ok=True)
    for path, text in {"play.js": PLAY}.items():
        with open(os.path.join(root, path), "w") as f:
            f.write(text)
    log = open(os.path.join(out, name + ".log"), "w")

    def say(text):
        """Kept, and shown in the job's log."""
        print(text, file=log, flush=True)
        print(text, flush=True)
    session = code_cli.Session(root, confirm=lambda q: say("YES TO: " + q) or True, say=say)
    began, passed, turn = time.time(), False, 0
    for turn in range(1, TURNS + 1):
        say(f"\n===== turn {turn}, {time.time() - began:.0f}s\n> {ask}\n")
        try:
            say("\nSHE SAYS: " + str(session.ask(ask)))
        except Exception as e:  # what is being looked for
            say(f"SHE CRASHED: {type(e).__name__}: {e}")
        try:
            p = subprocess.run(command, cwd=root, capture_output=True, text=True, errors="replace", timeout=120)
            shown, code = (p.stdout + p.stderr)[-1500:], p.returncode
        except (OSError, subprocess.TimeoutExpired) as e:
            shown, code = str(e)[:300], 1
        passed = code == 0 and good(shown, root)
        say(f"\nCHECK {'passed' if passed else 'failed'} (exit {code}):\n{shown}")
        if passed:
            break
        ask = f"I ran it (`{' '.join(command)[:200]}`) and got exit {code}:\n{shown[-700:]}\nThat is not right yet. Fix it, and run it again." if shown.strip() else \
              "I ran it and it printed nothing useful. Fix it, and run it again."
    say(f"\nIMPRESS {name} {'pass' if passed else 'fail'} turns={turn} minutes={(time.time() - began) / 60:.1f}")
    with open(os.path.join(out, name + ".json"), "w") as f:
        json.dump({"name": name, "pass": passed, "turns": turn, "minutes": round((time.time() - began) / 60, 1)}, f)
    with open(os.path.join(root, "play.js"), "w") as f:  # ours again, whatever she did to it
        f.write(PLAY)
    done = subprocess.run(["node", "play.js", "/tmp/frames.raw"], cwd=root, capture_output=True, text=True, timeout=120)
    say("\nOURS: " + (done.stdout + done.stderr)[-300:])
    if os.path.exists("/tmp/frames.raw"):
        sheet("/tmp/frames.raw", os.path.join(out, name + ".png"))
    subprocess.run(["cp", os.path.join(root, "draw.js"), os.path.join(out, name + ".js")])


if __name__ == "__main__":
    main(*sys.argv[1:3])
