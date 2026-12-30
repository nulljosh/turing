// One stereo sound, two pictures. Below 3 kHz, left against right traces a snake biting its tail, 60 times a second.
// Above 5 kHz, the same sound spells words in its pitches. The two never meet, so neither spoils the other.
const RATE = 44100, FRAME = 735, BASE = 60, ROW = 40, TOP = 14, LOW = 5040, STEP = 600;   // row frequencies are whole multiples of 60 Hz
const FONT = "A:01110,10001,10001,11111,10001,10001,10001 B:11110,10001,10001,11110,10001,10001,11110 C:01111,10000,10000,10000,10000,10000,01111 D:11100,10010,10001,10001,10001,10010,11100 E:11111,10000,10000,11110,10000,10000,11111 F:11111,10000,10000,11110,10000,10000,10000 G:01111,10000,10000,10111,10001,10001,01111 H:10001,10001,10001,11111,10001,10001,10001 I:11111,00100,00100,00100,00100,00100,11111 J:00111,00010,00010,00010,00010,10010,01100 K:10001,10010,10100,11000,10100,10010,10001 L:10000,10000,10000,10000,10000,10000,11111 M:10001,11011,10101,10101,10001,10001,10001 N:10001,11001,10101,10011,10001,10001,10001 O:01110,10001,10001,10001,10001,10001,01110 P:11110,10001,10001,11110,10000,10000,10000 Q:01110,10001,10001,10001,10101,10010,01101 R:11110,10001,10001,11110,10100,10010,10001 S:01111,10000,10000,01110,00001,00001,11110 T:11111,00100,00100,00100,00100,00100,00100 U:10001,10001,10001,10001,10001,10001,01110 V:10001,10001,10001,10001,10001,01010,00100 W:10001,10001,10001,10101,10101,11011,10001 X:10001,10001,01010,00100,01010,10001,10001 Y:10001,10001,01010,00100,00100,00100,00100 Z:11111,00001,00010,00100,01000,10000,11111";
const GLYPH = Object.fromEntries(FONT.split(" ").map((g) => [g[0], g.slice(2).split(",")]));
function cells(text) {                                        // TOP rows by some columns, each font dot two rows tall and two slices wide
  const rows = Array.from({ length: 7 }, (_, r) => [...text].map((c) => GLYPH[c]?.[r] ?? "000").join("0"));
  return Array.from({ length: TOP }, (_, y) => [...rows[y >> 1]].flatMap((d) => [+d, +d]));
}
function snake() {                                            // the outline, as points around: a ring body that thins to a tail, and a head that takes it
  const p = [], at = (a, r) => [r * Math.cos(a), r * Math.sin(a)], lerp = (a, b, k) => a + (b - a) * k;
  for (let i = 0; i <= 200; i++) { const k = i / 200; p.push(at(lerp(1.9, 7.75, k), lerp(.93, .76, k))); }            // outer edge, head to tail
  for (let i = 0; i <= 200; i++) { const k = i / 200; p.push(at(lerp(7.75, 1.9, k), lerp(.72, .52, k))); }            // inner edge, back again
  for (const [a, r] of [[1.72, .40], [1.38, .50], [1.18, .66], [1.30, .80], [1.24, .74], [1.36, .72], [1.24, .70], [1.32, .86], [1.40, .98], [1.62, 1.04], [1.66, .86], [1.58, .84], [1.66, .82], [1.74, .99]]) p.push(at(a, r));   // head and eye
  return p;
}
function trace() {                                            // one turn of the outline as FRAME samples with nothing above 60 * 45 Hz
  const p = snake(), len = p.map((a, i) => Math.hypot(p[(i + 1) % p.length][0] - a[0], p[(i + 1) % p.length][1] - a[1])), all = len.reduce((a, b) => a + b);
  let i = 0, done = 0;
  const even = Array.from({ length: FRAME }, (_, n) => { const want = all * n / FRAME; while (done + len[i] < want) done += len[i++]; const k = (want - done) / len[i] || 0, a = p[i], b = p[(i + 1) % p.length]; return [a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k]; });
  return [0, 1].map((ax) => { const out = new Float64Array(FRAME);
    for (let h = 1; h <= 45; h++) { let c = 0, s = 0; for (let n = 0; n < FRAME; n++) { const w = 2 * Math.PI * h * n / FRAME; c += even[n][ax] * Math.cos(w); s += even[n][ax] * Math.sin(w); }
      for (let n = 0; n < FRAME; n++) { const w = 2 * Math.PI * h * n / FRAME; out[n] += 2 / FRAME * (c * Math.cos(w) + s * Math.sin(w)); } }
    return out; });
}
function sound(text) {
  const g = cells(text), cols = g[0].length, slice = 4 * FRAME, total = (cols + 4) * slice, [x, y] = trace();
  const tone = g.map((_, r) => Float32Array.from({ length: FRAME }, (_, n) => Math.sin(2 * Math.PI * (LOW + (TOP - 1 - r) * STEP) / RATE * n + r * r)));   // row 0 is the highest pitch
  const left = new Float32Array(total), right = new Float32Array(total);
  for (let n = 0; n < total; n++) {
    const c = Math.floor(n / slice) - 2, into = n % slice, fade = Math.min(1, into / 200, (slice - into) / 200);
    let words = 0; if (c >= 0 && c < cols) for (let r = 0; r < TOP; r++) if (g[r][c]) words += tone[r][n % FRAME];
    left[n] = .55 * x[n % FRAME] + .022 * words * fade; right[n] = .55 * y[n % FRAME] + .022 * words * fade;
  }
  return { left, right, cells: g, slice };
}
