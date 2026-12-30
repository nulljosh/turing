// Reads a program off the snake's back. It knows where the scales are and how to fill in missing ones; it cannot draw.
const ROWS = 561, ACROSS = 40, BLOCKS = 11, N = 255, K = 140;       // 11 blocks of 255 bytes, any 140 of which are enough
const EXP = new Uint8Array(512), LOG = new Uint8Array(256);
for (let i = 0, x = 1; i < 255; i++) { EXP[i] = EXP[i + 255] = x; LOG[x] = i; x = x << 1 ^ (x > 127 ? 0x11d : 0); }
const mul = (a, b) => a && b ? EXP[LOG[a] + LOG[b]] : 0, inv = (a) => EXP[255 - LOG[a]];
const at = (p, x) => { let y = 0; for (let i = p.length; i--;) y = mul(y, x) ^ p[i]; return y; };   // lowest power first

function guard(data) {                                              // 140 bytes in, 255 out (Reed-Solomon)
  let gen = [1];
  for (let i = 0; i < N - K; i++) gen = [...gen, 0].map((c, j) => c ^ mul(gen[j - 1] || 0, EXP[i]));
  const out = new Uint8Array(N); out.set(data);
  for (let i = 0; i < K; i++) { const c = out[i]; if (c) for (let j = 1; j < gen.length; j++) out[i + j] ^= mul(gen[j], c); }
  out.set(data);
  return out;
}
function mend(word, lost) {                                         // put back what is lost, and what is wrong without saying so
  const np = N - K, S = Array.from({ length: np }, (_, i) => { let y = 0; for (const b of word) y = mul(y, EXP[i]) ^ b; return y; });
  if (lost.length > np) return null;
  if (S.every((s) => !s)) return word;
  let L = [1];
  for (const p of lost) { const X = EXP[N - 1 - p]; L = [...L, 0].map((c, j) => c ^ mul(L[j - 1] || 0, X)); }
  let B = [...L], el = lost.length;
  for (let r = el + 1; r <= np; r++) {
    let d = 0;
    for (let i = 0; i < r; i++) d ^= mul(L[i] || 0, S[r - i - 1]);
    B = [0, ...B];
    if (!d) continue;
    const T = Array.from({ length: Math.max(L.length, B.length) }, (_, i) => (L[i] || 0) ^ mul(d, B[i] || 0));
    if (2 * el <= r + lost.length - 1) { el = r + lost.length - el; const k = inv(d); B = L.map((c) => mul(c, k)); }
    L = T;
  }
  while (L.length && !L.at(-1)) L.pop();
  const W = Array.from({ length: np }, (_, i) => { let y = 0; for (let j = 0; j <= i; j++) y ^= mul(S[i - j], L[j] || 0); return y; });
  const D = L.map((_, i) => i % 2 ? 0 : L[i + 1] || 0), out = Uint8Array.from(word);
  let found = 0;
  for (let p = 0; p < N; p++) {
    const X = EXP[N - 1 - p], back = inv(X);
    if (at(L, back)) continue;
    found++;
    out[p] ^= mul(X, mul(at(W, back), inv(at(D, back))));
  }
  if (found !== L.length - 1) return null;
  for (let i = 0; i < np; i++) { let y = 0; for (const b of out) y = mul(y, EXP[i]) ^ b; if (y) return null; }
  return out;
}
function pack(program) {                                            // a program, as the bits of the scales
  const all = new Uint8Array(BLOCKS * K), out = new Uint8Array(BLOCKS * N);
  if (program.length + 2 > all.length) throw new Error(`${program.length} bytes will not fit in ${all.length - 2}`);
  all[0] = program.length & 255; all[1] = program.length >> 8; all.set(program, 2);
  for (let k = 0; k < BLOCKS; k++) guard(all.subarray(k * K, k * K + K)).forEach((b, p) => out[p * BLOCKS + k] = b ^ (p * 73 + k * 151 & 255));
  return out;
}
function read(px, n) {                                              // the pixels of an n by n picture; what was on the scales
  const bits = new Uint8Array(ROWS * 5), lost = new Uint8Array(ROWS * 5), ease = (a, b, x) => (x = Math.min(Math.max((x - a) / (b - a), 0), 1), x * x * (3 - 2 * x));
  let gone = 0;
  for (let k = 0; k < ROWS; k++) for (let j = 0; j < ACROSS; j++) {
    const a = 1.15 + (k + 0.5 - 0.5 * (j & 1)) * 4.45 / ROWS, w = 0.145 * ease(-0.5, 1.7, a) - 0.02 * ease(4.6, 5.7, a), q = 0.7 + w * 1.8 * ((j + 0.5) / ACROSS - 0.5);
    const x = (1 - Math.sin(a) * q) * n / 2 - 0.5, y = (1 - Math.cos(a) * q) * n / 2 - 0.5;
    let r = 0, g = 0;
    const X = Math.floor(x), Y = Math.floor(y), fx = x - X, fy = y - Y;
    for (const [dx, dy, f] of [[0, 0, (1 - fx) * (1 - fy)], [1, 0, fx * (1 - fy)], [0, 1, (1 - fx) * fy], [1, 1, fx * fy]]) { const i = ((Y + dy) * n + X + dx) * 4; r += px[i] * f; g += px[i + 1] * f; }
    const byte = k * 5 + (j >> 3);
    if (Math.max(r, g) < 22) { lost[byte] = 1; gone++; } else if (r > g * 0.9) bits[byte] |= 1 << (j & 7);
  }
  const all = new Uint8Array(BLOCKS * K);
  for (let k = 0; k < BLOCKS; k++) {
    const holes = [], word = Uint8Array.from({ length: N }, (_, p) => { if (lost[p * BLOCKS + k]) { holes.push(p); return 0; } return bits[p * BLOCKS + k] ^ (p * 73 + k * 151 & 255); });
    const whole = mend(word, holes);
    if (!whole) return { gone: gone / ROWS / ACROSS, program: null };
    all.set(whole.subarray(0, K), k * K);
  }
  return { gone: gone / ROWS / ACROSS, program: all.slice(2, 2 + all[0] + all[1] * 256) };
}
