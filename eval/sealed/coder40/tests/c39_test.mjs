import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import assert from 'node:assert/strict';
setTimeout(() => { console.error('timeout'); process.exit(3); }, 5000).unref();
const mod = await import(pathToFileURL(resolve(process.argv[2])).href);
const f = mod.mapLimit ?? mod.default?.mapLimit ?? mod.default;
assert.equal(typeof f, 'function');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function failure(fn) { try { await fn(); } catch (e) { return e; } return null; }
function tracker() {
  const t = { active: 0, max: 0, starts: [] };
  t.fn = async (x, i) => { t.starts.push(i); t.active++; t.max = Math.max(t.max, t.active); await sleep(10); t.active--; return x * 2; };
  return t;
}
assert.deepEqual(await f([40, 10, 30, 5], 2, async (ms, i) => { await sleep(ms); return `${i}:${ms}`; }), ['0:40', '1:10', '2:30', '3:5']);
let t = tracker();
assert.deepEqual(await f([1, 2, 3, 4, 5, 6, 7], 3, t.fn), [2, 4, 6, 8, 10, 12, 14]);
assert.equal(t.max, 3);
assert.deepEqual(t.starts, [0, 1, 2, 3, 4, 5, 6]);
t = tracker();
await f([1, 2, 3], 10, t.fn);
assert.equal(t.max, 3);
t = tracker();
await f([1, 2, 3, 4], 1, t.fn);
assert.equal(t.max, 1);
assert.deepEqual(await f([1, 2, 3], 2, (x) => x + 1), [2, 3, 4]);
let called = 0;
assert.deepEqual(await f([], 2, () => { called++; }), []);
assert.equal(called, 0);
let started = 0;
const boom = new Error('boom');
const err = await failure(() => f([0, 1, 2, 3, 4, 5, 6, 7, 8, 9], 2, async (x) => { started++; await sleep(10); if (x === 3) throw boom; return x; }));
assert.equal(err, boom);
await sleep(80);
assert.ok(started <= 6, `kept starting work after a failure: ${started}`);
const sync = new Error('sync');
assert.equal(await failure(() => f([1, 2, 3], 2, (x) => { if (x === 2) throw sync; return x; })), sync);
for (const bad of [0, -1, 1.5, '2', NaN]) {
  const e = await failure(() => f([1], bad, (x) => x));
  assert.ok(e instanceof RangeError, `limit ${String(bad)}`);
}
console.log('ok');
