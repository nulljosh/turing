// node site.mjs FOLDER: both pages for a website that allows no script inside a page, as separate files.
import fs from "node:fs";
import path from "node:path";
import "./bite.mjs";
const to = process.argv[2], here = (f) => new URL(f, import.meta.url), put = (f, x) => fs.writeFileSync(path.join(to, f), x);
fs.mkdirSync(to, { recursive: true });
for (const [name, from] of [["ouroboros", "index.html"], ["snake", "bite.out.html"]]) {
  let [, head, js] = fs.readFileSync(here(from), "utf8").match(/^([\s\S]*)<script>\n([\s\S]*)<\/script>\n$/);
  if (name === "snake") js = js.replace(/"data:image\/jpeg;base64,[^"]*"/, '"snake.jpg"');
  else js = js.replace(/URL\.createObjectURL\(new Blob\(\[`([\s\S]*?)`\], \{ type: "text\/javascript" \}\)\)/, (_, w) => { put("ouroboros-worker.js", w.replaceAll("${SOURCE}", 1048576) + "\n"); return '"ouroboros-worker.js"'; });
  put(name + ".html", head.replace("<title>", '<link rel="icon" href="../icon.svg">\n<title>').replace("<main>", '<main><a href="../#play" style="display:inline-block;min-height:44px;color:#a29c90">Back</a>') + `<script src="${name}.js"></script>\n`);
  put(name + ".js", js);
}
fs.copyFileSync(here("bite.jpg"), path.join(to, "snake.jpg"));
console.log("written to", to);
