// node build.mjs [SITE]: read all three words back off the ink spots, then write the page.
import fs from "node:fs";
import path from "node:path";
import assert from "node:assert/strict";
const read = (f) => fs.readFileSync(new URL(f, import.meta.url), "utf8"), [site] = process.argv.slice(2);
const font = read("../sound/sound.js").split("\n").filter((l) => /^const (FONT|GLYPH) =/.test(l)).join("\n"), source = font + "\n" + read("sheets.js");
const [sheets, WIDE, TALL, CHOICES] = new Function(source + "return [sheets, WIDE, TALL, CHOICES];")();
assert.ok(CHOICES.every((c) => c.length), "some mix of the three words has no spots that fit");
for (const words of [["DAWN", "DUSK", "NOON"], ["LOVE", "HOPE", "CODE"], ["WWWW", "IIII", "MMMM"]]) {
  const { a, b, want } = sheets(...words);
  const count = (s, i) => [0, 1, 2 * WIDE, 2 * WIDE + 1].reduce((n, d) => n + s[4 * WIDE * Math.floor(i / WIDE) + 2 * (i % WIDE) + d], 0);
  const both = a.map((v, i) => v | b[i]);
  let wrong = 0;
  for (let i = 0; i < WIDE * TALL; i++) wrong += (count(a, i) - 2 !== want[0][i]) + (count(b, i) - 2 !== want[1][i]) + (count(both, i) - 3 !== want[2][i]);
  console.log(`${words.join(" + ")}: ${wrong} of ${3 * WIDE * TALL} dots read wrong`);
  assert.equal(wrong, 0);
}
const code = read("page.js").replace("/*SHEETS*/", () => source);
new Function(code);
const html = read("page.html");
fs.writeFileSync(new URL("index.html", import.meta.url), html.replace("/*PAGE*/", () => code));
if (site) {
  const put = (f, x) => fs.writeFileSync(path.join(site, f), x);
  put("sheets.html", html.replace("<title>", '<link rel="icon" href="../icon.svg">\n<title>').replace("<h1>", '<a href="../#play" style="min-height:44px;color:#a29c90">Back</a><h1>').replace(/<script>[\s\S]*<\/script>/, '<script src="sheets.js"></script>'));
  put("sheets.js", code);
}
