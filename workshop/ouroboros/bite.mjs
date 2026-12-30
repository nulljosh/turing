// node bite.mjs: compile the snake that carries itself, draw it, bite it, and check that what is left still draws the whole of it.
import fs from "node:fs";
import zlib from "node:zlib";
import assert from "node:assert/strict";
import { load, compile, c, read as text, write } from "./build.mjs";
import { png } from "./picture.mjs";
const { pack, read } = new Function(text("reader.js") + "\nreturn { pack, read };")();
const SIZE = 2048;
const wasm = compile(c, text("bite.ou")), small = zlib.deflateRawSync(wasm, { level: 9 });
console.log(`the drawing program: ${wasm.length} bytes, ${small.length} squeezed, on ${561 * 40} scales`);
export function draw(program, n = SIZE) {      // unpack the program, give it itself, let it draw
  const m = load(zlib.inflateRawSync(program)), ram = new Uint8Array(m.memory.buffer), out = new Uint8Array(n * n * 4);
  ram.set(pack(program), 2097152);
  for (let y = 0; y < n; y++) { m.row(y, n); out.set(ram.subarray(1048576, 1048576 + n * 4), y * n * 4); }
  return out;
}
const picture = draw(small);
write("bite.png", png(SIZE, SIZE, picture));
const back = read(picture, SIZE);
assert.deepEqual(Buffer.from(back.program), small, "the scales do not read back");
assert.equal(back.gone, 0);
assert.deepEqual(draw(back.program), picture, "the program on the scales draws something else");
console.log("read off its own back, it draws the same picture, pixel for pixel");
for (const [from, to] of [[0.2, 0.5], [0.58, 0.9], [0.35, 0.65]]) {
  const hurt = Uint8Array.from(picture);
  for (let y = 0; y < SIZE; y++) for (let x = 0; x < SIZE; x++) { const a = (Math.atan2(-(x - SIZE / 2), -(y - SIZE / 2)) / 2 / Math.PI + 1) % 1; if (a > from && a < to) hurt.fill(0, (y * SIZE + x) * 4, (y * SIZE + x) * 4 + 3); }
  const left = read(hurt, SIZE);
  assert.ok(left.program, `${(left.gone * 100).toFixed(0)}% gone was too much`);
  assert.deepEqual(draw(left.program), picture);
  console.log(`${(left.gone * 100).toFixed(0)}% of the scales rubbed out: still draws all of it`);
}
let seed = 7;
const noisy = Uint8Array.from(picture, (v) => (seed = seed * 48271 % 2147483647, Math.max(0, Math.min(255, v + (seed % 81) - 40))));
assert.deepEqual(Buffer.from(read(noisy, SIZE).program), small, "noise");
assert.equal(read(new Uint8Array(SIZE * SIZE * 4), SIZE).program, null);
console.log("bite ok");
// the page: a reader, and the picture as an ordinary JPEG. No drawing program anywhere in it but on the snake.
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
const here = (f) => fileURLToPath(new URL(f, import.meta.url));
execFileSync("sips", ["-s", "format", "jpeg", "-s", "formatOptions", "82", here("bite.png"), "--out", here("bite.jpg")], { stdio: "ignore" });
write("bite.out.html", text("bite.html").replace("/*READER*/", () => text("reader.js")).replace("/*PICTURE*/", () => fs.readFileSync(here("bite.jpg")).toString("base64")));
