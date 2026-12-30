import { N, M, want, shape, off, land, curve } from "./glass.js";
import { png } from "../ouroboros/picture.mjs";
import fs from "node:fs";
import assert from "node:assert/strict";
const w = new Float64Array(M).map((_, i) => Math.cos(Math.PI * 3 * (i % N + .5) / N) * Math.cos(Math.PI * 5 * ((i / N | 0) + .5) / N)), q = w.slice(); curve(q);
const lap = 2 * Math.cos(Math.PI * 3 / N) + 2 * Math.cos(Math.PI * 5 / N) - 4; assert(q.every((v, i) => Math.abs(v * lap - w[i]) < 1e-9), "curve");
const pic = process.argv[3] ? Float64Array.from(fs.readFileSync(process.argv[3]), (v) => v / 255) : new Float64Array(M);
if (!process.argv[3]) for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const u = x / N * 2 - 1, v = 1 - y / N * 2; pic[y * N + x] = u * u * 1.7 + (v * 1.25 - Math.sqrt(Math.abs(u)) * 0.75) ** 2 < 0.55 ? 1 : 0; }
const goal = want(pic), t = Date.now(); let p, r = 0;
console.log("plain glass", off(new Float64Array(M).fill(1), goal).toFixed(4));
for (p of shape(goal)) console.log(++r, off(land(p), goal).toFixed(4), Date.now() - t, "ms");
const save = (a, f) => { const o = new Uint8Array(M * 4), m = Math.max(...goal) * 1.1; a.forEach((q, i) => { o[i * 4] = o[i * 4 + 1] = o[i * 4 + 2] = Math.min(255, 255 * (q / m) ** (1 / 2.2)); o[i * 4 + 3] = 255; }); fs.writeFileSync(f, png(N, N, o)); };
save(land(p), process.argv[2] + "/lit.png"); save(goal, process.argv[2] + "/goal.png");
