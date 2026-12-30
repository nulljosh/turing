// node build.mjs [SITE]: compile grow.ou, prove the tree grows from any seed, grows back when pruned and then stays put, and write the page.
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
import { load, compile, c } from "../ouroboros/build.mjs";
import { png } from "../ouroboros/picture.mjs";
const here = (f) => new URL(f, import.meta.url), read = (f) => fs.readFileSync(here(f)), [site] = process.argv.slice(2);
const wasm = compile(c, read("grow.ou").toString()), file = read("weights.raw"), rule = new Float32Array(file.buffer.slice(file.byteOffset, file.byteOffset + 8320 * 4)), target = read("target.raw");
const SPOTS = [[42, 14, 11], [14, 16, 10], [28, 11, 9]];         // the right crown, the left crown, the top: [column, row, how wide]
const born = (luck) => { const m = load(wasm); new Float64Array(m.memory.buffer, 2686976, 8320).set(rule); m.seed(luck); return m; };
const go = (m, n) => { for (let i = 0; i < n; i++) m.step(); };
const miss = (m) => {                                            // how far from the tree it practised on, 0 to 1
  const s = new Float64Array(m.memory.buffer, 1048576, 50176); let e = 0;
  for (let y = 0; y < 48; y++) for (let x = 0; x < 48; x++) for (let q = 0; q < 4; q++) e += (s[((y + 4) * 56 + x + 4) * 16 + q] - target[(y * 48 + x) * 4 + q] / 255) ** 2;
  return Math.sqrt(e / 9216);
};
const grown = [], healed = [];
for (let luck = 1; luck <= 9; luck++) {
  const m = born(luck * 7919); go(m, 300); grown.push(miss(m));
  m.cut(...SPOTS[luck % SPOTS.length]); const hurt = miss(m); go(m, 300); healed.push(miss(m));
  assert.ok(hurt > grown.at(-1) + 0.01, "the cut did nothing");
}
console.log(`9 seeds: grown off by at most ${Math.max(...grown).toFixed(3)}, after a prune ${Math.max(...healed).toFixed(3)}`);
assert.ok(Math.max(...grown) < 0.15 && Math.max(...healed) < 0.15, "a seed did not grow, or did not grow back");
const m = born(1); go(m, 3000); console.log(`3,000 steps: off by ${miss(m).toFixed(3)}, ${m.alive()} cells`);
assert.ok(miss(m) < 0.15, "it does not stay put");

const code = read("page.js").toString().replace("/*SPOTS*/", SPOTS.map((s) => `[${s}]`).join()).replace("/*WASM*/", Buffer.from(wasm).toString("base64")).replace("/*RULE*/", () => Buffer.from(rule.buffer).toString("base64"));
const html = read("page.html").toString();
fs.writeFileSync(here("index.html"), html.replace("/*PAGE*/", () => code));
if (site) {
  const put = (f, x) => fs.writeFileSync(path.join(site, f), x);
  put("tree.html", html.replace("<title>", '<link rel="icon" href="../icon.svg">\n<title>').replace("<main>", '<main><a href="../#play" style="display:inline-block;min-height:44px;color:#a29c90">Back</a>').replace(/<script>[\s\S]*<\/script>/, '<script src="tree.js"></script>'));
  put("tree.js", code);
  const t = born(1); go(t, 400); t.paint(); put("tree-card.png", png(560, 560, new Uint8Array(t.memory.buffer, 2754560, 560 * 560 * 4)));
}
