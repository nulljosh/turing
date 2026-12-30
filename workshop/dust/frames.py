"""Cut the eleven galloping frames out of Muybridge's "The Horse in Motion" (1878, Library of Congress, public domain).

    python frames.py horse.jpg OUT.raw     # 11 pictures of 120 by 80, one byte a pixel, 255 where the horse is
"""
import sys
import numpy as np
from PIL import Image

W, H, SCALE = 120, 80, 2.75
im = np.asarray(Image.open(sys.argv[1]).convert("L")).astype(int)
out = []
for k in range(11):
    x0, y0 = (30, 402, 775, 1148)[k % 4], (34, 277, 520)[k // 4]
    cell = im[y0:y0 + 224, x0:x0 + 354] < 78
    seen, todo = np.zeros_like(cell), [(100, 200)]                    # the horse is everything dark that touches its middle
    while todo:
        y, x = todo.pop()
        if 0 <= y < cell.shape[0] and 0 <= x < cell.shape[1] and cell[y, x] and not seen[y, x]:
            seen[y, x] = True
            todo += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    low = 195 + int(seen[195:].sum(1).argmax())                       # the painted ground: keep only what stands under a leg
    if seen[low].sum() > 55:
        for y in range(low - 4, 224):
            leg = seen[low - 9:low - 5].any(0)
            seen[y] &= np.convolve(leg, np.ones(7), "same") > 0
        seen[low + 3:] = False
    head = seen[:40].nonzero()                                        # the rider hardly moves in the saddle: line the frames up on the cap
    top, cap = head[0].min(), head[1][head[0] < head[0].min() + 8].mean()
    out.append((seen, cap, top))
pics = []
for seen, cap, top in out:
    page = np.zeros((int(H * SCALE), int(W * SCALE)), np.uint8)
    dx, dy = int(W * SCALE * 0.605 - cap), int(17 - top)
    ys, xs = seen.nonzero()
    ok = (ys + dy >= 0) & (ys + dy < page.shape[0]) & (xs + dx >= 0) & (xs + dx < page.shape[1])
    page[ys[ok] + dy, xs[ok] + dx] = 255
    pics.append(np.asarray(Image.fromarray(page).resize((W, H), Image.BOX)))
np.stack(pics).tofile(sys.argv[2])
sheet = np.vstack([np.hstack([pics[r * 4 + c] if r * 4 + c < 11 else np.zeros((H, W), np.uint8) for c in range(4)]) for r in range(3)])
Image.fromarray(sheet).resize((1440, 720), Image.NEAREST).save(sys.argv[2] + ".png")
