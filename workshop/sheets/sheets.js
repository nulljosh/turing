// Two sheets and three words. Each sheet reads as one word on its own; laid on top of each other they read as a third.
// Every picture dot is 2x2 ink spots. On one sheet paper is 2 spots and letter is 3. Stacked, paper is 3 and letter is 4.
const WIDE = 100, TALL = 36, ZOOM = 4;
const bits = (m) => (m & 1) + (m >> 1 & 1) + (m >> 2 & 1) + (m >> 3 & 1);
const CHOICES = Array.from({ length: 8 }, (_, k) => {             // k = sheet one, sheet two, stacked (1 means letter)
  const out = [];
  for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) if (bits(a) === 2 + (k & 1) && bits(b) === 2 + (k >> 1 & 1) && bits(a | b) === 3 + (k >> 2)) out.push([a, b]);
  return out;
});
function word(text) {                                             // a WIDE x TALL picture, 1 where a letter is
  const px = new Uint8Array(WIDE * TALL), wide = text.length * 6 - 1, left = (WIDE - wide * ZOOM) >> 1, top = (TALL - 7 * ZOOM) >> 1;
  [...text].forEach((c, i) => GLYPH[c]?.forEach((row, y) => [...row].forEach((d, x) => { if (+d) for (let v = 0; v < ZOOM; v++) for (let u = 0; u < ZOOM; u++) px[(top + y * ZOOM + v) * WIDE + left + (i * 6 + x) * ZOOM + u] = 1; })));
  return px;
}
function sheets(one, two, both, random = Math.random) {
  const want = [word(one), word(two), word(both)], out = [new Uint8Array(WIDE * TALL * 4), new Uint8Array(WIDE * TALL * 4)];
  for (let i = 0; i < WIDE * TALL; i++) {
    const c = CHOICES[want[0][i] | want[1][i] << 1 | want[2][i] << 2], pair = c[Math.floor(random() * c.length)], x = i % WIDE, y = Math.floor(i / WIDE);
    for (let s = 0; s < 2; s++) for (let q = 0; q < 4; q++) out[s][(2 * y + (q >> 1)) * 2 * WIDE + 2 * x + (q & 1)] = pair[s] >> q & 1;
  }
  return { a: out[0], b: out[1], want };
}
