// node build.mjs PICTURE.raw [SITE]: work out the glass for a 256 by 256 grey picture, check the solid by tracing light through it, and write the page.
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { N, M, want, shape, off, land, blur } from "./glass.js";
import { png } from "../ouroboros/picture.mjs";
const here = (f) => new URL(f, import.meta.url), read = (f) => fs.readFileSync(here(f), "utf8"), [raw, site] = process.argv.slice(2);
const soft = (a) => { const b = a.slice(); blur(b, 0.9); return b; }, right = (got, goal) => 1 - off(soft(got), soft(goal));
const goal = want(Float64Array.from(fs.readFileSync(raw), (v) => v / 255)); let p; for (p of shape(goal));
const LEVEL = Math.max(...p.map(Math.abs)) / 32000, short = Int16Array.from(p, (v) => Math.round(v / LEVEL)), good = right(land(Float64Array.from(short, (v) => v * LEVEL)), goal);

const solid = new DataView(new Function(read("stl.js") + "return stl;")()(short.map ? Float32Array.from(short, (v) => v * LEVEL) : p)), n = solid.getUint32(80, true), wall = new Float64Array(M);
const seen = new Map(); let volume = 0, bend = 0, spill = 0;       // a real solid: every edge is shared by exactly two faces, once each way, and it is not inside out
for (let f = 0; f < n; f++) {
  const v = [0, 1, 2].map((i) => [0, 1, 2].map((j) => solid.getFloat32(96 + f * 50 + i * 12 + j * 4, true))), [a, b, c] = v, id = v.map((q) => q.join());
  for (let i = 0; i < 3; i++) { const e = id[i] + "|" + id[(i + 1) % 3]; assert(!seen.has(e), "two faces share an edge the same way"); seen.set(e, 1); }
  volume += (a[0] * (b[1] * c[2] - b[2] * c[1]) - a[1] * (b[0] * c[2] - b[2] * c[0]) + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6;
  const u = b.map((q, i) => q - a[i]), w = c.map((q, i) => q - a[i]), m = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]], size = Math.hypot(...m), k = m.map((q) => q / size);
  if (k[2] < 0.5) continue;                                         // the rippled side only: straight up through the glass, bent by Snell's law on the way out, on to the wall
  const cos = k[2], out = Math.sqrt(1 - 1.49 ** 2 * (1 - cos * cos)), d = [0, 1, 2].map((i) => (i === 2 ? 1.49 : 0) + (out - 1.49 * cos) * k[i]);
  for (let j = 0; j < 8; j++) for (let i = 0; i < 8 - j; i++) {
    const s = (i + 0.33) / 8, t = (j + 0.33) / 8, q = [0, 1, 2].map((z) => a[z] + u[z] * s + w[z] * t), far = 303 - q[2], x = q[0] + d[0] / d[2] * far, y = q[1] + d[1] / d[2] * far;
    bend = Math.max(bend, Math.hypot(x - q[0], y - q[1])); const X = N - 1 - x * N / 100 + 0.5, Y = N - 1 - y * N / 100 + 0.5;
    if (X < 0 || Y < 0 || X >= N || Y >= N) spill++; else wall[(Y | 0) * N + (X | 0)] += M / ((N - 1) ** 2 * 2 * 36);
  }
}
for (const e of seen.keys()) { const [a, b] = e.split("|"); assert(seen.has(b + "|" + a), "a hole in the solid"); }
const traced = right(wall, goal); assert(volume > 0); console.log(`${n} faces, no holes, ${(volume / 1000).toFixed(1)} cm3; light moves up to ${bend.toFixed(1)} mm`);
console.log(`right spot: ${(good * 100).toFixed(1)}% on the page, ${(traced * 100).toFixed(1)}% traced through the solid with Snell's law, ${spill} rays off the picture`);
if (process.env.OUT) { const o = new Uint8Array(M * 4), m = Math.max(...goal) * 1.1; wall.forEach((q, i) => { o[i * 4] = o[i * 4 + 1] = o[i * 4 + 2] = Math.min(255, 255 * (q / m) ** (1 / 2.2)); o[i * 4 + 3] = 255; }); fs.writeFileSync(process.env.OUT, png(N, N, o)); }

const worker = read("glass.js").replace(/^export /gm, "") + `onmessage = ({ data }) => {
  const goal = want(data), soft = (a) => { blur(a, 0.9); return a; }; let p, r = 0;
  for (p of shape(goal)) postMessage({ p: Float32Array.from(p), part: ++r / 9 });
  postMessage({ p: Float32Array.from(p), done: true, right: 1 - off(soft(land(p)), soft(goal)) });
};
`;
const page = read("page.js").replace("/*STL*/", () => read("stl.js")).replace("/*WAVE*/", () => Buffer.from(short.buffer).toString("base64")).replace("/*LEVEL*/", LEVEL).replace("/*RIGHT*/", good);
const html = read("page.html");
fs.writeFileSync(here("index.html"), html.replace("/*PAGE*/", () => page.replace("/*SOLVER*/", () => worker.replace(/[\\`]|\$\{/g, "\\$&"))));
if (site) {
  const put = (f, x) => fs.writeFileSync(path.join(site, f), x);
  put("glass.html", html.replace("<title>", '<link rel="icon" href="../icon.svg">\n<title>').replace("<main>", '<main><a href="../#play" style="display:inline-block;min-height:44px;color:#a29c90">Back</a>').replace(/<script>[\s\S]*<\/script>/, '<script src="glass.js"></script>'));
  put("glass.js", page.replace('URL.createObjectURL(new Blob([`/*SOLVER*/`], { type: "text/javascript" }))', '"glass-worker.js"')); put("glass-worker.js", worker);
}
