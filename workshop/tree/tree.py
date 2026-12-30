"""An arbutus as 48 by 48 cells, for grow.py to aim at: red bark that bends towards the light, and leaves in clumps.

    python tree.py OUT.raw     # and OUT.raw.png to look at
"""
import math
import random
import sys
from PIL import Image, ImageDraw

N, K = 48, 20
rng = random.Random(7)
im = Image.new("RGBA", (N * K, N * K), (0, 0, 0, 0))
d = ImageDraw.Draw(im)
tips = []


def limb(x, y, angle, long, wide, deep):
    """One branch: it bends as it goes, light on the left and dark on the right, then splits."""
    steps = max(6, int(long / 5))
    bend = rng.uniform(-0.45, 0.45) / steps
    for i in range(steps):
        w = wide * (1 - 0.4 * i / steps)
        for off, c in ((0, (142, 52, 30)), (-0.24, (214, 96, 46)), (-0.5, (244, 150, 84))):
            r = w * (1 if off == 0 else 0.55 if off > -0.3 else 0.22)
            d.ellipse((x + off * w - r, y - r, x + off * w + r, y + r), fill=(*c, 255))
        x, y, angle = x + math.cos(angle) * long / steps, y - math.sin(angle) * long / steps, angle + bend + rng.uniform(-0.02, 0.02)
    if deep == 0:
        tips.append((x, y))
        return
    for turn in ((0.55, -0.5) if deep % 2 else (0.42, -0.62)):
        limb(x, y, angle + turn + rng.uniform(-0.12, 0.12), long * 0.74, wide * 0.62, deep - 1)


limb(24 * K, 46.5 * K, 1.62, 14 * K, 1.9 * K, 3)
leaves = [(x + rng.gauss(0, 1.6) * K, y + rng.gauss(0, 1.3) * K) for x, y in tips for _ in range(15)]
back = Image.new("RGBA", im.size, (0, 0, 0, 0))
for k, (x, y) in enumerate(sorted(leaves, key=lambda p: -p[1])):
    r, tone = rng.uniform(1.2, 1.9) * K, rng.choice([(28, 82, 44), (44, 112, 52), (70, 146, 60)])
    e = ImageDraw.Draw(back if k % 3 == 0 else im)
    e.ellipse((x - r, y - r * 0.75, x + r, y + r * 0.75), fill=(*tone, 255))
    e.ellipse((x - r * 0.7, y - r * 0.62, x + r * 0.15, y), fill=tuple(min(255, c + 38) for c in tone) + (255,))
back.alpha_composite(im)
d = ImageDraw.Draw(back)
for x, y in rng.sample(leaves, 13):                       # berries
    d.ellipse((x - 0.5 * K, y - 0.5 * K, x + 0.5 * K, y + 0.5 * K), fill=(236, 78, 40, 255))
small = back.convert("RGBa").resize((N, N), Image.BOX)    # colour multiplied by alpha, as the cells hold it
open(sys.argv[1], "wb").write(small.tobytes())
Image.frombytes("RGB", (N, N), bytes(v for i, v in enumerate(small.tobytes()) if i % 4 != 3)).resize((480, 480), Image.NEAREST).save(sys.argv[1] + ".png")
