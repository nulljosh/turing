// The snake as a PNG, drawn by the module the compiler made. node picture.mjs [width height time file smooth]
import fs from "node:fs";
import zlib from "node:zlib";
import { load, compile, c } from "./build.mjs";
const wasm = compile(c, fs.readFileSync(new URL("snake.ou", import.meta.url), "utf8"));
function pack(w, h, raw) {                      // the bytes of a PNG file
  const chunk = (name, data) => { const b = Buffer.concat([Buffer.from(name), data]), o = Buffer.alloc(b.length + 8); o.writeUInt32BE(data.length); b.copy(o, 4); o.writeUInt32BE(zlib.crc32(b), b.length + 4); return o; };
  const head = Buffer.alloc(13); head.writeUInt32BE(w); head.writeUInt32BE(h, 4); head[8] = 8; head[9] = 2;
  return Buffer.concat([Buffer.from("89504e470d0a1a0a", "hex"), chunk("IHDR", head), chunk("IDAT", zlib.deflateSync(raw)), chunk("IEND", Buffer.alloc(0))]);
}
export function png(w, h, rgba) {
  const raw = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0, o = 0, i = 0; y < h; y++) { o++; for (let x = 0; x < w; x++, i += 4) { raw[o++] = rgba[i]; raw[o++] = rgba[i + 1]; raw[o++] = rgba[i + 2]; } }
  return pack(w, h, raw);
}
export function draw(w, h, t, smooth = 1) {
  const m = load(wasm), ram = new Uint8Array(m.memory.buffer), W = w * smooth, sum = new Float64Array(w * 3), raw = Buffer.alloc((w * 3 + 1) * h);
  for (let y = 0; y < h; y++) {
    sum.fill(0);
    for (let s = 0; s < smooth; s++) {
      m.row(y * smooth + s, W, h * smooth, t);
      for (let x = 0; x < W; x++) for (let k = 0; k < 3; k++) sum[((x / smooth) | 0) * 3 + k] += ram[1048576 + x * 4 + k];
    }
    for (let i = 0; i < w * 3; i++) raw[y * (w * 3 + 1) + 1 + i] = sum[i] / smooth / smooth + 0.5;
  }
  return pack(w, h, raw);
}
if (process.argv[1]?.endsWith("picture.mjs")) {
  const [w = 960, h = 600, t = 0, file = "snake.png", smooth = 1] = process.argv.slice(2), began = Date.now();
  fs.writeFileSync(file, draw(+w, +h, +t, +smooth));
  console.log(`snake ${wasm.length} bytes, ${w}x${h} in ${Date.now() - began} ms`);
}
