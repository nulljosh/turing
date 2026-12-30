// The shape of a piece of clear glass that bends plain sunlight into a picture.
// Light can be moved but not made, so this is the moving-dirt problem: carry an even sheet of light to where the picture is bright, by the
// shortest total way (optimal transport). The answer comes as one smooth height p, and that height is the glass: the light over a point x
// lands at x - (slope of p). It is right when (how much that map stretches at x) times (the light wanted where x lands) is 1 everywhere,
// the Monge-Ampere equation, solved here by Newton's method. Lengths are in pixels of an N by N picture.
const N = 256, M = N * N;
const COS = new Float64Array(N), SIN = new Float64Array(N), TURN = new Float64Array(N), LEAN = new Float64Array(N), SWAP = new Uint16Array(N);
for (let i = 0; i < N; i++) {
  COS[i] = Math.cos(2 * Math.PI * i / N); SIN[i] = -Math.sin(2 * Math.PI * i / N); TURN[i] = Math.cos(Math.PI * i / (2 * N)); LEAN[i] = -Math.sin(Math.PI * i / (2 * N));
  for (let b = 1, r = i; b < N; b <<= 1, r >>= 1) SWAP[i] = SWAP[i] << 1 | r & 1;
}
const re = new Float64Array(N), im = new Float64Array(N), a1 = new Float64Array(N), b1 = new Float64Array(N);
function fft(sign) {
  for (let i = 0; i < N; i++) { const j = SWAP[i]; if (i < j) { let t = re[i]; re[i] = re[j]; re[j] = t; t = im[i]; im[i] = im[j]; im[j] = t; } }
  for (let h = 1, w = N >> 1; h < N; h <<= 1, w >>= 1) for (let k = 0; k < h; k++) {
    const c = COS[k * w], s = sign * SIN[k * w];
    for (let i = k; i < N; i += 2 * h) { const j = i + h, x = re[j] * c - im[j] * s, y = re[j] * s + im[j] * c; re[j] = re[i] - x; im[j] = im[i] - y; re[i] += x; im[i] += y; }
  }
}
function lines(d, step, next, back) {                      // the cosine transform of every line of d, two lines to an FFT
  for (let l = 0; l < N; l += 2) {
    const p = l * next, q = p + next;
    if (!back) {
      for (let i = 0; i < N; i++) { const j = i & 1 ? N - 1 - (i >> 1) : i >> 1; re[j] = d[p + i * step]; im[j] = d[q + i * step]; }
      fft(1);
      for (let k = 0; k < N; k++) {
        const m = (N - k) & (N - 1), ar = (re[k] + re[m]) / 2, ai = (im[k] - im[m]) / 2, br = (im[k] + im[m]) / 2, bi = (re[m] - re[k]) / 2;
        a1[k] = ar * TURN[k] - ai * LEAN[k]; b1[k] = br * TURN[k] - bi * LEAN[k];
      }
      for (let k = 0; k < N; k++) { d[p + k * step] = a1[k]; d[q + k * step] = b1[k]; }
    } else {
      for (let k = 0; k < N; k++) {
        const ar = d[p + k * step], ai = k ? -d[p + (N - k) * step] : 0, br = d[q + k * step], bi = k ? -d[q + (N - k) * step] : 0, c = TURN[k], s = -LEAN[k];
        const xr = ar * c - ai * s, xi = ar * s + ai * c, yr = br * c - bi * s, yi = br * s + bi * c;
        re[k] = xr - yi; im[k] = xi + yr;
      }
      fft(-1);
      for (let i = 0; i < N; i++) { const j = i & 1 ? N - 1 - (i >> 1) : i >> 1; d[p + i * step] = re[j] / N; d[q + i * step] = im[j] / N; }
    }
  }
}
const both = (d, back) => { lines(d, 1, N, back); lines(d, N, 1, back); };
function curve(d) {                                 // in place: the height whose curvature is d
  both(d, false);
  for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) d[i] = i ? d[i] / (2 * Math.cos(Math.PI * x / N) + 2 * Math.cos(Math.PI * y / N) - 4) : 0;
  both(d, true);
}
function blur(d, r) {                               // in place, a soft blur of r pixels
  both(d, false);
  for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) d[i] *= Math.exp(-(x * x + y * y) * (Math.PI * r / N) ** 2 / 2);
  both(d, true);
}
const field = () => new Float64Array(M), dot = (a, b) => { let s = 0; for (let i = 0; i < M; i++) s += a[i] * b[i]; return s; };
function each(p, f) {                                      // f(i, slope x, slope y, curvature xx, yy, xy) at every pixel; the edges mirror
  for (let y = 0, i = 0; y < N; y++) {
    const u = y ? -N : 0, w = y < N - 1 ? N : 0;
    for (let x = 0; x < N; x++, i++) {
      const l = x ? -1 : 0, r = x < N - 1 ? 1 : 0, c = p[i], a = p[i + l], b = p[i + r], e = p[i + u], g = p[i + w];
      f(i, (b - a) / 2, (g - e) / 2, a + b - 2 * c, e + g - 2 * c, (p[i + w + r] - p[i + w + l] - p[i + u + r] + p[i + u + l]) / 4, x, y);
    }
  }
}
function* shape(goal, steps = 8, tol = 0.02) {       // yields the height, for a picture that sharpens from a blur
  const p = field(), A = field(), B = field(), C = field(); let g;
  const wrong = (q, keep) => {                              // how much too bright every pixel of the glass is, 0 when it is right; null if the light would fold over
    const e = field(); let sum = 0, bad = false;
    each(q, (i, sx, sy, xx, yy, xy, x, y) => {
      const a = 1 - xx, c = 1 - yy, det = a * c - xy * xy; if (a <= 0 || det <= 1e-3) { bad = true; return; }
      const X = Math.min(Math.max(x - sx, 0), N - 1.001), Y = Math.min(Math.max(y - sy, 0), N - 1.001), x0 = X | 0, y0 = Y | 0, s = X - x0, t = Y - y0, j = y0 * N + x0;
      const l = (g[j] * (1 - s) + g[j + 1] * s) * (1 - t) + (g[j + N] * (1 - s) + g[j + N + 1] * s) * t;
      sum += e[i] = det * l - 1; if (keep) { A[i] = c * l; C[i] = a * l; B[i] = xy * l; }
    });
    if (bad) return null;
    for (let i = 0; i < M; i++) e[i] -= sum / M;
    return e;
  };
  const act = (d) => {                                      // a flow down the slopes of d, through a stuff that carries A, B, B, C; what piles up where
    const o = field();
    for (let y = 0, i = 0; y < N; y++) for (let x = 0; x < N; x++, i++) {
      if (x < N - 1) { const f = (A[i] + A[i + 1]) / 2 * (d[i + 1] - d[i]); o[i] -= f; o[i + 1] += f; }
      if (y < N - 1) { const f = (C[i] + C[i + N]) / 2 * (d[i + N] - d[i]); o[i] -= f; o[i + N] += f; }
      const l = x ? i - 1 : i, r = x < N - 1 ? i + 1 : i, u = y ? i - N : i, w = y < N - 1 ? i + N : i, fx = B[i] * (d[w] - d[u]) / 4, fy = B[i] * (d[r] - d[l]) / 4;
      o[r] += fx; o[l] -= fx; o[w] += fy; o[u] -= fy;
    }
    return o;
  };
  const mend = (e) => {                                     // the change of height that would put e right: conjugate gradients, with `curve` as a first guess
    const x = field(), r = e.map((v) => -v), z = r.slice(); curve(z); for (let i = 0; i < M; i++) z[i] = -z[i];
    const d = z.slice(), size = dot(r, r); let rz = dot(r, z);
    for (let k = 0; k < 60; k++) {
      const q = act(d), al = rz / dot(d, q);
      for (let i = 0; i < M; i++) { x[i] += al * d[i]; r[i] -= al * q[i]; }
      if (dot(r, r) < 0.004 * size) break;
      z.set(r); curve(z); let next = 0; for (let i = 0; i < M; i++) next -= r[i] * z[i];
      for (let i = 0; i < M; i++) d[i] = next / rz * d[i] - z[i];
      rz = next;
    }
    return x;
  };
  for (let k = 1; k <= steps; k++) {
    g = goal.slice(); blur(g, 0.9 + 12 * (1 - k / steps) ** 2); for (let i = 0; i < M; i++) g[i] = 1 + (Math.max(g[i], 0.02) - 1) * Math.min(1, k / steps * 1.6);
    for (let turn = 0; turn < (k === steps ? 16 : 2); turn++) {
      const e = wrong(p, true), now = Math.sqrt(dot(e, e) / M); if (now < tol) break;
      const d = mend(e); let part = 1, ok = false;
      for (; part > 0.02; part /= 2) { const q = p.map((h, i) => h + part * d[i]), f = wrong(q, false); if (f && Math.sqrt(dot(f, f) / M) < now) { p.set(q); ok = true; break; } }
      if (!ok) break;
    }
    yield p;
  }
}
function slope(p, x, y) {                            // at the corner (x, y) of the pixels; 0 across the edges
  const X = Math.min(Math.max(x, 1), N - 1), Y = Math.min(Math.max(y, 1), N - 1), i = Y * N + X, a = p[i - N - 1], b = p[i - N], c = p[i - 1], d = p[i];
  return [x === 0 || x === N ? 0 : (b - a + d - c) / 2, y === 0 || y === N ? 0 : (c - a + d - b) / 2];
}
function land(p) {                                   // send even light where the height p sends it, and add up what arrives in each pixel
  const out = field(), W = N + 1, px = new Float64Array(W * W), py = new Float64Array(W * W);
  for (let y = 0; y <= N; y++) for (let x = 0; x <= N; x++) { const [a, b] = slope(p, x, y); px[y * W + x] = x - a; py[y * W + x] = y - b; }
  const n = 6;
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) for (let j = 0; j < n; j++) for (let k = 0; k < n; k++) {
    const i = y * W + x, s = (k + 0.5) / n, t = (j + 0.5) / n, e = (1 - s) * (1 - t), f = s * (1 - t), g = (1 - s) * t, h = s * t;
    const X = px[i] * e + px[i + 1] * f + px[i + W] * g + px[i + W + 1] * h, Y = py[i] * e + py[i + 1] * f + py[i + W] * g + py[i + W + 1] * h;
    out[Math.min(Y | 0, N - 1) * N + Math.min(X | 0, N - 1)] += 1 / (n * n);
  }
  return out;
}
function want(picture, dark = 0.07) {                // brightness 0 to 1, to light that adds up to what falls on the glass
  let sum = 0; const g = field();
  for (let i = 0; i < M; i++) sum += g[i] = dark + (1 - dark) * picture[i];
  for (let i = 0; i < M; i++) g[i] *= M / sum;
  return g;
}
const off = (got, goal) => { let e = 0; for (let i = 0; i < M; i++) e += Math.abs(got[i] - goal[i]); return e / M / 2; };   // the share of the light in the wrong pixel
onmessage = ({ data }) => {
  const goal = want(data), soft = (a) => { blur(a, 0.9); return a; }; let p, r = 0;
  for (p of shape(goal)) postMessage({ p: Float32Array.from(p), part: ++r / 9 });
  postMessage({ p: Float32Array.from(p), done: true, right: 1 - off(soft(land(p)), soft(goal)) });
};
