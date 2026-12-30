// Three four-letter words from one set of four blocks. Block k casts letter k of each word: front(x,y) from one lamp, side(z,y)
// from the second, top(x,z) from the third. A voxel is kept where all three need it. The blocks stand on a diagonal, so no lamp
// sees one behind another. Not every trio of letters can be cast exactly. Each lamp's letter may be drawn lighter or heavier,
// but only as heavy as leaves daylight in every blank square of it, so it still reads.
const FONT = "A:01110,10001,10001,11111,10001,10001,10001 B:11110,10001,10001,11110,10001,10001,11110 C:01111,10000,10000,10000,10000,10000,01111 D:11100,10010,10001,10001,10001,10010,11100 E:11111,10000,10000,11110,10000,10000,11111 F:11111,10000,10000,11110,10000,10000,10000 G:01111,10000,10000,10011,10001,10001,01111 H:10001,10001,10001,11111,10001,10001,10001 I:11111,00100,00100,00100,00100,00100,11111 J:00111,00010,00010,00010,00010,10010,01100 K:10001,10010,10100,11000,10100,10010,10001 L:10000,10000,10000,10000,10000,10000,11111 M:10001,11011,10101,10101,10001,10001,10001 N:10001,11001,10101,10101,10101,10011,10001 O:01110,10001,10001,10001,10001,10001,01110 P:11110,10001,10001,11110,10000,10000,10000 Q:01110,10001,10001,10001,10101,10010,01101 R:11110,10001,10001,11110,10100,10010,10001 S:01111,10000,10000,01110,00001,00001,11110 T:11111,00100,00100,00100,00100,00100,00100 U:10001,10001,10001,10001,10001,10001,01110 V:10001,10001,10001,10001,10001,01010,00100 W:10001,10001,10001,10101,10101,11011,10001 X:10001,10001,01010,00100,01010,10001,10001 Y:10001,10001,01010,00100,00100,00100,00100 Z:11111,00001,00010,00100,01000,10000,11111".split(" ").reduce((o, s) => (o[s[0]] = s.slice(2).split(","), o), {});
const S = 20, PITCH = 22, H = S, WIDE = 3 * PITCH + S;
// a picture is S rows of S bits
function letter(c, bx, by) {                                  // the letter, its strokes fattened by bx cells across and by cells down
  const p = new Int32Array(S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) if (FONT[c][y * 7 / S | 0][x * 5 / S | 0] === "1")
    for (let j = -by; j <= by; j++) for (let i = -bx; i <= bx; i++) if (x + i >= 0 && x + i < S && y + j >= 0 && y + j < S) p[y + j] |= 1 << (x + i);
  return p;
}
const daylight = (c, p) => FONT[c].every((line, r) => [...line].every((q, k) => q === "1" || p.some((row, y) => (y * 7 / S | 0) === r && [0, 1, 2, 3].some((i) => !(row >> (k * S / 5 + i) & 1)))));
const known = {}, weights = (c) => known[c] ??= [0, 1, 2, 3].flatMap((bx) => [0, 1, 2].map((by) => [bx + by, letter(c, bx, by)])).filter(([, p]) => daylight(c, p)).sort((a, b) => a[0] - b[0]).map(([, p]) => p);
const turned = (p) => p.slice().reverse();                    // the top lamp reads its rows the other way up
const count = (p) => p.reduce((n, v) => { for (; v; v &= v - 1) n++; return n; }, 0);
function cast(f, s, t) {                                      // the three shadows the biggest solid inside these pictures throws
  const a = new Int32Array(S), b = new Int32Array(S), c = new Int32Array(S);
  for (let y = 0; y < S; y++) for (let z = 0; z < S; z++) if (s[y] >> z & 1) { const both = f[y] & t[z]; if (both) { a[y] |= both; b[y] |= 1 << z; c[z] |= both; } }
  return [a, b, c];
}
function solid(f, s, t) {
  const v = new Uint8Array(S * S * S);
  for (let z = 0; z < S; z++) for (let y = 0; y < S; y++) if (s[y] >> z & 1) for (let x = 0; x < S; x++) v[(z * S + y) * S + x] = f[y] & t[z] & 1 << x ? 1 : 0;
  return v;
}
function lump(v) {                                            // the biggest piece (voxels touching by a face). Crumbs fall away
  const seen = new Uint8Array(v.length), walk = new Int32Array(v.length), out = new Uint8Array(v.length); let most = 0;
  for (let s = 0; s < v.length; s++) { if (!v[s] || seen[s]) continue; let head = 0, tail = 0; walk[tail++] = s; seen[s] = 1;
    const step = (j) => { if (v[j] && !seen[j]) { seen[j] = 1; walk[tail++] = j; } };
    while (head < tail) { const i = walk[head++], x = i % S, y = (i / S | 0) % S;
      if (x < S - 1) step(i + 1); if (x > 0) step(i - 1); if (y < S - 1) step(i + S); if (y > 0) step(i - S); if (i < v.length - S * S) step(i + S * S); if (i >= S * S) step(i - S * S); }
    if (tail > most) { most = tail; out.fill(0); for (let k = 0; k < tail; k++) out[walk[k]] = 1; } }
  return out;
}
function shadows(v) {
  const a = new Int32Array(S), b = new Int32Array(S), c = new Int32Array(S);
  for (let z = 0; z < S; z++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) if (v[(z * S + y) * S + x]) { a[y] |= 1 << x; b[y] |= 1 << z; c[z] |= 1 << x; }
  return [a, b, c];
}
function block(a, b, c) {                                     // the lightest weights that cast all three exactly, else the closest
  const A = weights(a), B = weights(b), C = weights(c).map(turned); let best = { kept: -1 };
  for (let sum = 0; sum < A.length + B.length + C.length - 2; sum++) for (let i = 0; i < A.length; i++) for (let j = 0; j < B.length; j++) {
    const k = sum - i - j; if (k < 0 || k >= C.length) continue;
    const want = [A[i], B[j], C[k]], most = (seen) => Math.min(...seen.map((p, n) => count(p) / count(want[n])));
    if (most(cast(...want)) <= best.kept) continue;            // dropping crumbs can only lose ground
    const v = lump(solid(...want)), kept = most(shadows(v));
    if (kept > best.kept) best = { v, kept };
    if (kept === 1) return best;
  }
  return best;
}
function solve(words) {                                       // which word goes to which lamp is free: take the choice that keeps the most
  let top = { kept: -1 };
  for (const order of [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]]) {
    const blocks = [0, 1, 2, 3].map((k) => block(...order.map((i) => words[i][k]))), kept = Math.min(...blocks.map((b) => b.kept));
    if (kept > top.kept) top = { blocks, order, kept };
    if (kept === 1) break;
  }
  const v = new Uint8Array(WIDE * H * WIDE);                   // index (z * H + y) * WIDE + x: block k sits k steps along x and along z
  top.blocks.forEach((b, k) => { for (let z = 0; z < S; z++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) v[((z + k * PITCH) * H + y) * WIDE + x + k * PITCH] = b.v[(z * S + y) * S + x]; });
  return { v, order: top.order, kept: top.kept };
}
