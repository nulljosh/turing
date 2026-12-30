"""Teach one small rule to grow the snake from a single cell, and to grow it back after a wound.

Every cell of a 56 by 56 grid holds 16 numbers: a colour, whether it is alive, and 12 it may use as it likes. Each step a
cell looks at itself and its eight neighbours and changes a little, all by the same 8,320 weights. Nobody tells a cell where it is.
The method is "Growing Neural Cellular Automata" (Mordvintsev, Randazzo, Niklasson and Levin, Distill 2020).

    python grow.py TARGET.raw OUT.npz MINUTES [EARLIER.npz]     # TARGET.raw: 48 x 48 x 4 bytes, colour already multiplied by alpha
"""
import sys
import time
import mlx.core as mx
import mlx.nn as nn
import numpy as np

SIZE, CH, HIDDEN, POOL, BATCH = 56, 16, 128, 512, 8
target = np.zeros((SIZE, SIZE, 4), np.float32)
target[4:52, 4:52] = np.fromfile(sys.argv[1], np.uint8).reshape(48, 48, 4) / 255
goal, rng = mx.array(target), np.random.default_rng(4)
seed = np.zeros((SIZE, SIZE, CH), np.float32)
START = (48, 28)   # the foot of the trunk
assert target[START][3] > 0.5
seed[START][3:] = 1


def alive(x):
    """Cells with a living neighbour, or alive themselves."""
    a = mx.pad(x[..., 3], ((0, 0), (1, 1), (1, 1)))
    a = mx.maximum(mx.maximum(a[:, :-2], a[:, 1:-1]), a[:, 2:])
    return mx.maximum(mx.maximum(a[..., :-2], a[..., 1:-1]), a[..., 2:])[..., None] > 0.1


def look(x):
    """What a cell senses: itself, and which way each number is rising around it, sideways and down."""
    w = mx.pad(x, ((0, 0), (1, 1), (1, 1), (0, 0)))
    down, side = w[:, :-2] + 2 * w[:, 1:-1] + w[:, 2:], w[:, :, :-2] + 2 * w[:, :, 1:-1] + w[:, :, 2:]
    return mx.stack([x, (down[:, :, 2:] - down[:, :, :-2]) / 8, (side[:, 2:] - side[:, :-2]) / 8], -1).reshape(*x.shape[:3], CH * 3)


def step(p, x, turn):
    """Every cell looks around, and about half of them change."""
    before = alive(x)
    d = nn.relu(look(x) @ p["a"] + p["b"]) @ p["c"]
    x = x + d * turn
    return x * (before & alive(x))


def loss(p, x, turns):
    """How far the colours are from the snake after some steps, and where every cell got to."""
    for i in range(turns.shape[0]):
        x = step(p, x, turns[i])
    return mx.mean((x[..., :4] - goal) ** 2, axis=(1, 2, 3)).mean() + 0.01 * mx.mean(mx.maximum(mx.abs(x) - 2, 0)), x


def wound(x):
    """A round hole somewhere."""
    r, (cy, cx) = rng.uniform(5, 12), rng.uniform(9, 47, 2)
    y, z = np.ogrid[:SIZE, :SIZE]
    x[(y - cy) ** 2 + (z - cx) ** 2 < r * r] = 0


g = np.random.default_rng(0)
p = {"a": mx.array(g.normal(0, 0.12, (CH * 3, HIDDEN)).astype(np.float32)), "b": mx.zeros(HIDDEN), "c": mx.zeros((HIDDEN, CH))}
if len(sys.argv) > 4:                                  # carry on from an earlier run
    p = {k: mx.array(x) for k, x in np.load(sys.argv[4]).items()}
m, v = ({k: mx.zeros_like(x) for k, x in p.items()} for _ in range(2))
grad, pool = mx.compile(mx.value_and_grad(loss)), np.repeat(seed[None], POOL, 0)
began, n, seen = time.time(), 0, []
minutes = float(sys.argv[3])
while time.time() - began < minutes * 60:
    n += 1
    at = rng.choice(POOL, BATCH, replace=False)
    x = pool[at]
    at = at[np.argsort(-((x[..., :4] - target) ** 2).mean((1, 2, 3)))]
    x = pool[at]
    x[0] = seed                                        # the worst starts over, the three best get hurt
    if n > 600 or len(sys.argv) > 4:
        for k in (5, 6, 7):
            wound(x[k])
    (l, out), d = grad(p, mx.array(x), mx.array(rng.random((int(rng.choice([48, 56, 64])), BATCH, SIZE, SIZE, 1), np.float32) < 0.5).astype(mx.float32))
    done = (time.time() - began) / minutes / 60
    lr = 2e-3 * (1 if done < 0.3 else 0.3 if done < 0.75 else 0.1)
    for k in p:
        e = d[k] / (mx.linalg.norm(d[k]) + 1e-8)
        m[k], v[k] = 0.9 * m[k] + 0.1 * e, 0.999 * v[k] + 0.001 * e * e
        p[k] = p[k] - lr * (m[k] / (1 - 0.9 ** n)) / (mx.sqrt(v[k] / (1 - 0.999 ** n)) + 1e-8)
    mx.eval(l, out, p, m, v)
    pool[at] = np.array(out)
    seen.append(l.item())
    if n in (5, 50) or n % 250 == 0:
        print(f"{n} loss {np.mean(seen[-100:]):.5f} {(time.time() - began) / n:.2f} s a round, {(time.time() - began) / 60:.1f} min, {mx.get_peak_memory() / 1e9:.1f} GB", flush=True)
        np.savez(sys.argv[2], **{k: np.array(x) for k, x in p.items()})
np.savez(sys.argv[2], **{k: np.array(x) for k, x in p.items()})
print("done", n, float(np.mean(seen[-100:])))
np.concatenate([np.array(p[k]).astype(np.float32).ravel() for k in "abc"]).tofile(sys.argv[2] + ".raw")
