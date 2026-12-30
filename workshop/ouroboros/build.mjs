// node build.mjs: grow the compiler from nothing, make sure it has closed the circle, test it, draw the snake, write index.html.
import fs from "node:fs";
import zlib from "node:zlib";
import { createHash } from "node:crypto";
import assert from "node:assert/strict";
const read = (f) => fs.readFileSync(new URL(f, import.meta.url), "utf8");
const write = (f, x) => fs.writeFileSync(new URL(f, import.meta.url), x);
const SOURCE = 1048576, OUTPUT = 2097152;

// Stage 0. Nothing can run the first compiler, so this one time JavaScript pretends to be it: the language is close enough
// to JavaScript that one replacement does it. Used once, then thrown away.
function stage0(text) {
  const ram = new ArrayBuffer(64 * 65536), v = new DataView(ram), kept = new Map();
  let free = 1024;
  const S = (s) => { if (!kept.has(s)) { kept.set(s, free); for (const c of s + "\0") v.setUint8(free++, c.charCodeAt(0)); } return kept.get(s); };
  const cells = (get, set) => new Proxy({}, { get: (_, p) => get(+p), set: (_, p, x) => (set(+p, +x), true) });
  const js = text.replace(/\/\/.*|"([^"]*)"|'(\\?.)'|:\s*(int|float)\b|\bfn\b/g, (all, str, chr) =>
    str !== undefined ? `S(${JSON.stringify(str)})` : chr ? chr.at(-1).charCodeAt(0) : all === "fn" ? "function" : "");
  const api = new Function("S", "mem8", "mem32", "memf", "int", "float", js + "\nreturn { compile, mistake, wanted };")(S, new Uint8Array(ram),
    cells((p) => v.getInt32(p, true), (p, x) => v.setInt32(p, x, true)), cells((p) => v.getFloat64(p, true), (p, x) => v.setFloat64(p, x, true)), Math.trunc, Number);
  return { ...api, memory: { buffer: ram } };
}
const load = (bytes) => new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
function compile(c, text) {
  const bytes = new TextEncoder().encode(text), ram = new Uint8Array(c.memory.buffer);
  ram.set(bytes, SOURCE);
  const n = c.compile(bytes.length);
  if (n) return ram.slice(OUTPUT, OUTPUT + n);
  const s = c.wanted(), line = new TextDecoder().decode(bytes.slice(0, c.mistake() - 1)).split("\n").length;
  throw new Error(`line ${line}: expected ${new TextDecoder().decode(ram.slice(s, ram.indexOf(0, s)))}`);
}

const self = read("compiler.ou");
const one = compile(stage0(self), self);       // JavaScript runs the compiler's source, on that same source
const two = compile(load(one), self);          // the compiler compiles itself
const three = compile(load(two), self);        // and again
const hash = (b) => createHash("sha256").update(b).digest("hex").slice(0, 16);
console.log(`stage 1 ${one.length} bytes ${hash(one)}\nstage 2 ${two.length} bytes ${hash(two)}\nstage 3 ${three.length} bytes ${hash(three)}`);
assert.deepEqual(two, one, "the compiler did not reproduce itself");
assert.deepEqual(three, two);

// the language, checked against answers worked out by JavaScript
const c = load(two), run = (text) => load(compile(c, text));
const t = run(`var g = 7; var h = 2.5;
fn fib(n: int): int { if (n < 2) return n; return fib(n - 1) + fib(n - 2); }
fn signs(a: int, b: int): int { return a + b * 3 - a / b % 5 << 2 ^ a & b | (a >> 1); }
fn logic(a: int, b: int): int { return a < b && b != 9 || a == 40; }
fn mixed(x: float): float { let y = -x; while (y < 10.0) { let y2 = y + h; y = y2; } g = g + int(y); return max(sqrt(y), float(g)); }
fn text(): int { let s = "a//b"; memf[64] = 0.1; return mem8[s + 3] + mem8['\\''] * 0 + mem32[1024] % 7; }
fn early(): int { while (1) { if (g > 0) return -g; } }`);
assert.equal(t.fib(20), 6765);
for (const [a, b] of [[17, 5], [-9, 4], [1000, 7]]) assert.equal(t.signs(a, b), a + b * 3 - Math.trunc(a / b) % 5 << 2 ^ a & b | (a >> 1));
assert.deepEqual([t.logic(1, 2), t.logic(1, 9), t.logic(40, 9)], [1, 0, 1]);
assert.equal(t.mixed(1.25), Math.max(Math.sqrt(11.25), 18));
assert.equal(t.text(), 98 + new DataView(new TextEncoder().encode("a//b").buffer).getInt32(0, true) % 7);
assert.equal(t.early(), -18);
for (const [bad, says] of [["fn a(): int { return b; }", "a name that exists"], ["fn a() { let x = 1 + 2.0; }", "an int"], ["fn a() {", "}"], ["fn a() {}\nfn a() {}", "line 2: expected a new name"],
  ["x", "fn"], ["fn a() { b(); }", "a function that exists"], ["fn a(): float { return 1; }", "a float"], ["fn a(x: float): float { return x % x; }", "works on floats"], ["fn a() { let x = \"open; }", ";"]])
  assert.throws(() => compile(c, bad), (e) => e.message.includes(says) || assert.fail(`${bad} said ${e.message}`));
console.log("language ok");
write("compiler.wasm", two);
export { load, compile, c, read, write, two, self, zlib };

// one file with everything in it: both sources, and the compiler as its own seed
const page = read("page.html").replace("/*FILES*/{}", () => JSON.stringify({ snake: read("snake.ou"), compiler: self }).replaceAll("<", "\\u003c")).replace("/*SEED*/", () => Buffer.from(two).toString("base64"));
write("index.html", page);
