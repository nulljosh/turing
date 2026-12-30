// node build.mjs FRAMES.raw [SITE]: freeze the eleven photographs into dust, check that every one of them can be seen again, and write the page.
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
const here = (f) => new URL(f, import.meta.url), read = (f) => fs.readFileSync(here(f), "utf8"), [from, site] = process.argv.slice(2), W = 120, H = 80, K = 11, pics = fs.readFileSync(from);
const g = new Function(read("dust.js") + "return dust;")()(pics, W, H, K, 0.15, 40, 240000); let r; while (!(r = g.next()).done); const { specks } = r.value, n = specks.length / 3;
const counts = new Array(H).fill(0), two = new Uint8Array(n * 2), byte = (v) => Math.min(255, Math.max(0, Math.round((v + 1) * 127.5)));
for (let i = 0; i < n; i++) { counts[Math.min(H - 1, (1 - specks[i * 3 + 1]) / 2 * H | 0)]++; two[i * 2] = byte(specks[i * 3]); two[i * 2 + 1] = byte(specks[i * 3 + 2]); }
const looks = (a) => {                                             // which photograph the cloud looks most like from the angle a, and how much
  const b = new Float64Array(W * H); let y = 0, left = counts[0]; for (let i = 0; i < n; i++) { while (!left) left = counts[++y]; left--; const x = ((two[i * 2] / 127.5 - 1) * Math.cos(a) + (two[i * 2 + 1] / 127.5 - 1) * Math.sin(a) + 1) / 2 * W | 0; if (x >= 0 && x < W) b[y * W + x]++; }
  const like = [...Array(K).keys()].map((k) => { const p = pics.subarray(k * W * H, (k + 1) * W * H); let sa = 0, sb = 0, aa = 0, bb = 0, ab = 0; const m = W * H; for (let i = 0; i < m; i++) { sa += p[i]; sb += b[i]; aa += p[i] ** 2; bb += b[i] ** 2; ab += p[i] * b[i]; } return (ab - sa * sb / m) / Math.sqrt((aa - sa * sa / m) * (bb - sb * sb / m)); });
  const best = like.indexOf(Math.max(...like)); return [best, like[best]];
};
const seen = [...Array(K).keys()].map((k) => looks(k * Math.PI / K)); seen.forEach(([b], k) => assert.equal(b, k, `photograph ${k + 1} cannot be told apart`));
console.log(`${n} specks. Each photograph comes back from its own angle, alike by ${Math.min(...seen.map((s) => s[1])).toFixed(3)} at worst; halfway between, ${looks(4.5 * Math.PI / K)[1].toFixed(3)}`);
const worker = read("dust.js") + `onmessage = ({ data: [pics, K] }) => { const g = dust(pics, ${W}, ${H}, K, 0.12, 40, 240000); let r, n = 0; while (!(r = g.next()).done) if (++n % 4 === 0) postMessage(r.value); postMessage(r.value.specks); };\n`;
const page = read("page.js").replace("/*COUNTS*/", counts.join()).replace("/*SPECKS*/", () => Buffer.from(two).toString("base64")), html = read("page.html");
fs.writeFileSync(here("index.html"), html.replace("/*PAGE*/", () => page.replace("/*SOLVER*/", () => worker.replace(/[\\`]|\$\{/g, "\\$&"))));
if (site) {
  const put = (f, x) => fs.writeFileSync(path.join(site, f), x);
  put("dust.html", html.replace("<title>", '<link rel="icon" href="../icon.svg">\n<title>').replace("<main>", '<main><a href="../#play" style="display:inline-block;min-height:44px;color:#a29c90">Back</a>').replace(/<script>[\s\S]*<\/script>/, '<script src="dust.js"></script>'));
  put("dust.js", page.replace('URL.createObjectURL(new Blob([`/*SOLVER*/`], { type: "text/javascript" }))', '"dust-worker.js"')); put("dust-worker.js", worker);
}
