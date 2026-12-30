// The glass as a solid for a 3D printer or a mill, in millimetres: 10 cm square, flat on the side the sun comes from, made for a wall 30 cm away.
function stl(p) {
  const N = 256, WIDE = 100, AWAY = 300, BEND = 1.49, k = WIDE * WIDE / (N * N * AWAY * (BEND - 1)); let top = -1e9; for (const v of p) top = Math.max(top, v);
  const tris = 2 * (N - 1) ** 2 + 12 * (N - 1), out = new DataView(new ArrayBuffer(84 + 50 * tris)); let at = 84; out.setUint32(80, tris, true);
  const high = (i) => { const x = i % N, y = i / N | 0; return [(N - 1 - x) * WIDE / N, (N - 1 - y) * WIDE / N, 3 + (top - p[i]) * k]; }, low = (i) => { const v = high(i); v[2] = 0; return v; };   // mirrored left to right, so the picture reads the right way for someone facing the wall
  const face = (a, b, c) => { at += 12; for (const v of [a, b, c]) for (const q of v) { out.setFloat32(at, q, true); at += 4; } at += 2; };
  for (let y = 0; y < N - 1; y++) for (let x = 0; x < N - 1; x++) { const i = y * N + x, a = high(i), b = high(i + 1), c = high(i + N), d = high(i + N + 1); face(a, b, c); face(b, d, c); }
  const edge = []; for (let x = 0; x < N - 1; x++) edge.push(x); for (let y = 0; y < N - 1; y++) edge.push(y * N + N - 1); for (let x = N - 1; x > 0; x--) edge.push((N - 1) * N + x); for (let y = N - 1; y > 0; y--) edge.push(y * N);
  const mid = [WIDE / 2, WIDE / 2, 0];
  edge.forEach((i, n) => { const j = edge[(n + 1) % edge.length]; face(high(j), high(i), low(i)); face(high(j), low(i), low(j)); face(low(j), low(i), mid); });
  return out.buffer;
}
