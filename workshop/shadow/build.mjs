// node build.mjs [SITE]: prove the four blocks cast their three words exactly and each holds together, then write the page.
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
const read = (f) => fs.readFileSync(new URL(f, import.meta.url), "utf8"), [site] = process.argv.slice(2), source = read("solve.js");
const [solve, WIDE, H, S, PITCH, weights, turned] = new Function(source + "return [solve, WIDE, H, S, PITCH, weights, turned];")();
// read the three shadows of each block off the finished grid, not off the solver's own count
for (const words of [["DAWN", "NOON", "DUSK"], ["LOVE", "CODE", "HOPE"], ["GAME", "CODE", "BOOK"]]) {
  const r = solve(words);
  for (let k = 0; k < 4; k++) {
    const has = (x, y, z) => x >= 0 && x < S && y >= 0 && y < S && z >= 0 && z < S && r.v[((z + k * PITCH) * H + y) * WIDE + x + k * PITCH];
    const seen = [0, 1, 2].map(() => new Int32Array(S)), all = [];
    for (let z = 0; z < S; z++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) if (has(x, y, z)) { seen[0][y] |= 1 << x; seen[1][y] |= 1 << z; seen[2][z] |= 1 << x; all.push([x, y, z]); }
    seen.forEach((p, n) => { const c = words[r.order[n]][k], ok = weights(c).some((w) => String(n === 2 ? turned(w) : w) === String(p)); assert.ok(ok, `${words}: block ${k}, lamp ${n} does not cast ${c}`); });
    const got = new Set([String(all[0])]), walk = [all[0]];
    while (walk.length) { const [x, y, z] = walk.pop(); for (const q of [[x + 1, y, z], [x - 1, y, z], [x, y + 1, z], [x, y - 1, z], [x, y, z + 1], [x, y, z - 1]]) if (has(...q) && !got.has(String(q))) { got.add(String(q)); walk.push(q); } }
    assert.equal(got.size, all.length, `${words}: block ${k} is in pieces`);
  }
  console.log(`${words.join(" ")}: all twelve shadows are whole letters, four blocks, one piece each`);
}
assert.ok(solve(["KIND", "CALM", "WISE"]).kept < 0.95, "a trio that cannot fit must say so");
const code = read("page.js").replace("/*SOLVE*/", () => source), html = read("page.html");
new Function(code);                                           // the two files share one scope: a name used twice must fail here, not in the browser
fs.writeFileSync(new URL("index.html", import.meta.url), html.replace("/*PAGE*/", () => code));
if (site) {
  const put = (f, x) => fs.writeFileSync(path.join(site, f), x);
  put("shadow.html", html.replace("<title>", '<link rel="icon" href="../icon.svg">\n<title>').replace("<main>", '<main><a href="../#play" style="display:inline-block;min-height:44px;color:#a29c90">Back</a>').replace(/<script>[\s\S]*<\/script>/, '<script src="shadow.js"></script>'));
  put("shadow.js", code);
}
