// Where to put every speck, so that a cloud of dust shows a different picture from each of K directions.
// Each level of the cloud is on its own: a flat disc of dust, looked at from the side K ways. From one way the light at place s is the sum of
// the dust along a straight line, so K pictures give K sums through every speck's place. This finds the least surprising dust with those
// sums: start even, and wherever a line should be brighter, put more dust along it (the way a hospital scanner turns shadows into a body).
function* dust(pictures, W, H, K, haze, rounds, specks) {
  const R = W / 2, cells = [];
  for (let z = 0; z < W; z++) for (let x = 0; x < W; x++) { const u = x - R + 0.5, v = z - R + 0.5; if (u * u + v * v < (R - 1) ** 2) cells.push(u, v); }
  const n = cells.length / 2, at = new Uint8Array(n * K), part = new Float32Array(n * K), thick = new Float64Array(W); let full = 0;
  for (let i = 0; i < n; i++) for (let k = 0; k < K; k++) {
    const a = k * Math.PI / K, s = cells[i * 2] * Math.cos(a) + cells[i * 2 + 1] * Math.sin(a) + R - 0.5; at[i * K + k] = s; part[i * K + k] = s - Math.floor(s);
  }
  for (let s = 0; s < W; s++) full += thick[s] = Math.sqrt(Math.max(0, 1 - ((s - R + 0.5) / (R - 1)) ** 2));
  const rows = [], sums = []; let all = 0, good = 0, bad = 0, inside = 0, outside = 0;
  for (let y = 0; y < H; y++) {
    const p = new Float64Array(K * W), q = new Float64Array(K * W), d = new Float64Array(n).fill(1); let most = 0; const mass = [];
    for (let k = 0; k < K; k++) { let m = 0; for (let s = 0; s < W; s++) m += pictures[(k * H + y) * W + s] / 255; mass.push(m); most = Math.max(most, m); }
    if (!most) { rows.push(null); sums.push(0); yield y / H; continue; }                         // nothing at this height in any picture
    const need = most + haze * full; for (let k = 0; k < K; k++) for (let s = 0; s < W; s++) p[k * W + s] = pictures[(k * H + y) * W + s] / 255 + thick[s] * (need - mass[k]) / full;
    for (let r = 0; r <= rounds; r++) {
      q.fill(0); for (let i = 0; i < n; i++) for (let k = 0, j = i * K; k < K; k++, j++) { const s = k * W + at[j], f = part[j]; q[s] += d[i] * (1 - f); q[s + 1] += d[i] * f; }
      if (r === rounds) break;
      for (let j = 0; j < K * W; j++) q[j] = q[j] > 1e-9 ? p[j] / q[j] : 0;
      for (let i = 0; i < n; i++) { let m = 0; for (let k = 0, j = i * K; k < K; k++, j++) { const s = k * W + at[j], f = part[j]; m += q[s] * (1 - f) + q[s + 1] * f; } d[i] *= m / K; }
    }
    for (let k = 0; k < K; k++) for (let s = 0; s < W; s++) { const h = pictures[(k * H + y) * W + s] / 255, v = q[k * W + s]; if (h > 0.9) { inside += v; good++; } else if (h < 0.1 && thick[s] > 0.3) { outside += v; bad++; } }
    let sum = 0; for (const v of d) sum += v; rows.push(d); sums.push(sum); all += sum; yield y / H;
  }
  const out = new Float32Array(specks * 3); let o = 0, seed = 7; const chance = () => { seed = seed * 1664525 + 1013904223 >>> 0; return seed / 4294967296; };
  const tent = () => chance() + chance() - 1;
  for (let y = 0, owed = 0; y < H; y++) if (rows[y]) {                                           // the dust itself: as many specks as each cell's share, left over shares carried along
    for (let i = 0; i < n; i++) { owed += rows[y][i] * specks / all; while (owed >= 1 && o < specks) { owed--; out[o * 3] = (cells[i * 2] + tent() * 0.8) / R; out[o * 3 + 1] = 1 - (y + chance()) / H * 2; out[o * 3 + 2] = (cells[i * 2 + 1] + tent() * 0.8) / R; o++; } }
  }
  return { specks: out.subarray(0, o * 3), inside: inside / good, outside: outside / bad };
}
onmessage = ({ data: [pics, K] }) => { const g = dust(pics, 120, 80, K, 0.12, 40, 240000); let r, n = 0; while (!(r = g.next()).done) if (++n % 4 === 0) postMessage(r.value); postMessage(r.value.specks); };
