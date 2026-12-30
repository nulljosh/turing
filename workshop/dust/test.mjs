import fs from "node:fs";
import { png } from "../ouroboros/picture.mjs";
const [raw, to, haze = 0.15, rounds = 40, specks = 240000] = process.argv.slice(2), W = 120, H = 80, K = 11, pics = fs.readFileSync(raw);
const dust = new Function(fs.readFileSync(new URL("dust.js", import.meta.url), "utf8") + "return dust;")(), t = Date.now();
let g = dust(pics, W, H, K, +haze, +rounds, +specks), r; while (!(r = g.next()).done); r = r.value;
console.log("haze", haze, "rounds", rounds, "horse", r.inside.toFixed(3), "round it", r.outside.toFixed(3), "ratio", (r.inside / r.outside).toFixed(2), r.specks.length / 3, "specks", Date.now() - t, "ms");
const S = 3, w = W * S, h = H * S, sheet = new Uint8Array(w * 4 * h * 3 * 4);                    // twelve looks: eleven true, and one from halfway between two
for (let k = 0; k < 12; k++) {
  const a = (k < 11 ? k : 4.5) * Math.PI / K, b = new Float64Array(w * h);
  for (let i = 0; i < r.specks.length; i += 3) { const x = (r.specks[i] * Math.cos(a) + r.specks[i + 2] * Math.sin(a) + 1) / 2 * w | 0, y = (1 - r.specks[i + 1]) / 2 * h | 0; if (x >= 0 && x < w && y >= 0 && y < h) b[y * w + x]++; }
  const e = r.specks.length / 3 / (w * h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { let v = 0; for (let j = -1; j < 2; j++) for (let i = -1; i < 2; i++) v += (b[(y + j) * w + x + i] || 0) * (i || j ? 0.1 : 0.2); const o = ((y + (k >> 2) * h) * w * 4 + x + (k & 3) * w) * 4; v = 255 * (1 - Math.exp(-v / e * 0.55)); sheet[o] = v; sheet[o + 1] = v * 0.86; sheet[o + 2] = v * 0.66; sheet[o + 3] = 255; }
}
fs.writeFileSync(to, png(w * 4, h * 3, sheet));
