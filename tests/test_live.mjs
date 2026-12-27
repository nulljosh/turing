// The landing page runs her programs live: web/live/run.js in a browser thread. Here her cube runs through it in a bare
// context with a clock we turn by hand, and the pixels it posts are looked at.
//   node tests/test_live.mjs
import assert from 'node:assert';
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import vm from 'node:vm';

const web = join(import.meta.dirname, '..', 'web'), read = p => readFileSync(join(web, p), 'utf8');
let clock = 0, tick = null, closed = false;
const posts = [];
const box = vm.createContext({ postMessage: m => posts.push(m), setInterval: f => { tick = f; }, close: () => { closed = true; }, Date: { now: () => clock }, TextDecoder });
box.self = box;
box.importScripts = name => vm.runInContext(read(join('live', name)), box, { filename: name });
vm.runInContext(read('live/run.js'), box, { filename: 'run.js' });

box.onmessage({ data: { js: '../built/cube.js', args: ['12'] } });
assert.ok(tick, 'her cube never started its clock');
for (let i = 0; i < 100; i++) { clock += 50; tick(); }
const frames = posts.filter(p => p.frame);
assert.ok(frames.length >= 100, `only ${frames.length} pictures from 100 ticks`);
const px = new Uint8ClampedArray(frames.at(-1).frame);
assert.strictEqual(px.length, 160 * 90 * 4);
let lit = 0; const colours = new Set();
for (let i = 0; i < px.length; i += 4) if (px[i] + px[i + 1] + px[i + 2] > 120) { lit++; colours.add(`${px[i] >> 6},${px[i + 1] >> 6},${px[i + 2] >> 6}`); }
assert.ok(lit > 800 && colours.size >= 3, `the cube is not on the screen: ${lit} lit pixels, ${colours.size} colours`);
clock += 60000;
try { tick(); } catch { /* close() does not stop the script here as it does in a browser */ }
assert.ok(closed && posts.some(p => p.done), 'it did not finish when its time was up');
console.log(`test_live ok: ${frames.length} pictures, ${lit} lit pixels`);
