// node build.mjs [SITE]: prove both pictures are really in the samples, then write the page.
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
const read = (f) => fs.readFileSync(new URL(f, import.meta.url), "utf8"), [site] = process.argv.slice(2), source = read("sound.js");
const [sound, trace, FRAME, TOP, LOW, STEP, RATE] = new Function(source + "return [sound, trace, FRAME, TOP, LOW, STEP, RATE];")();
const { left, right, cells, slice } = sound("I CAN HEAR");
// picture one: the loudness of every row's pitch in every slice must split cleanly into lit and dark
let dimmest = Infinity, loudest = 0;
cells.forEach((row, r) => row.forEach((lit, c) => {
  const f = LOW + (TOP - 1 - r) * STEP, from = (c + 2) * slice + FRAME; let cs = 0, sn = 0;
  for (let n = from; n < from + 2 * FRAME; n++) { const w = 2 * Math.PI * f * n / RATE; cs += left[n] * Math.cos(w); sn += left[n] * Math.sin(w); }
  const a = Math.hypot(cs, sn) / FRAME; if (lit) dimmest = Math.min(dimmest, a); else loudest = Math.max(loudest, a);
}));
console.log(`words: the faintest lit pitch is ${(dimmest / Math.max(loudest, 1e-9)).toFixed(0)} times the loudest dark one`);
assert.ok(dimmest > 20 * loudest, "the words do not stand out");
// picture two: take only what is below 3 kHz in one frame of the finished sound, and it must be the outline
const want = trace();
let worst = 0;
[left, right].forEach((ch, ax) => {
  const from = 40 * FRAME, got = new Float64Array(FRAME);
  for (let h = 1; h <= 50; h++) { let c = 0, s = 0; for (let n = 0; n < FRAME; n++) { const w = 2 * Math.PI * h * n / FRAME; c += ch[from + n] * Math.cos(w); s += ch[from + n] * Math.sin(w); } for (let n = 0; n < FRAME; n++) { const w = 2 * Math.PI * h * n / FRAME; got[n] += 2 / FRAME * (c * Math.cos(w) + s * Math.sin(w)); } }
  for (let n = 0; n < FRAME; n++) worst = Math.max(worst, Math.abs(got[n] - .55 * want[ax][n]));
});
console.log(`snake: the sound below 3 kHz is never more than ${(worst / .55 * 100).toFixed(2)}% of its radius off the outline`);
assert.ok(worst < .02, "the outline is not in the sound");
assert.ok(left.every((v) => Math.abs(v) < 1) && right.every((v) => Math.abs(v) < 1), "it clips");
const code = read("page.js").replace("/*SOUND*/", () => source);
new Function(code);
const html = read("page.html");
fs.writeFileSync(new URL("index.html", import.meta.url), html.replace("/*PAGE*/", () => code));
if (site) {
  const put = (f, x) => fs.writeFileSync(path.join(site, f), x);
  put("sound.html", html.replace("<title>", '<link rel="icon" href="../icon.svg">\n<title>').replace("<main>", '<main><a href="../#play" style="display:inline-block;min-height:44px;color:#a29c90">Back</a>').replace(/<script>[\s\S]*<\/script>/, '<script src="sound.js"></script>'));
  put("sound.js", code);
}
