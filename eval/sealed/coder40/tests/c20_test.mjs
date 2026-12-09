import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import assert from 'node:assert/strict';
setTimeout(() => { console.error('timeout'); process.exit(3); }, 5000).unref();
const mod = await import(pathToFileURL(resolve(process.argv[2])).href);
const EventEmitter = mod.EventEmitter ?? mod.default?.EventEmitter ?? mod.default;
assert.equal(typeof EventEmitter, 'function');
const e = new EventEmitter();
const log = [];
const a = (...args) => log.push(['a', ...args]);
const b = (x) => log.push(['b', x]);
assert.equal(e.on('x', a), e);
e.on('x', b);
assert.equal(e.emit('x', 1, 2), true);
assert.deepEqual(log, [['a', 1, 2], ['b', 1]]);
assert.equal(e.emit('nothing'), false);
log.length = 0;
assert.equal(e.off('x', a), e);
e.emit('x', 3);
assert.deepEqual(log, [['b', 3]]);
// once
log.length = 0;
const o = (v) => log.push(['o', v]);
assert.equal(e.once('y', o), e);
e.emit('y', 1); e.emit('y', 2);
assert.deepEqual(log, [['o', 1]]);
assert.equal(e.emit('y', 3), false);
// off on a once listener
log.length = 0;
e.once('z', o); e.off('z', o);
assert.equal(e.emit('z', 9), false);
assert.deepEqual(log, []);
// removing during emit does not affect current emit
const e2 = new EventEmitter();
const seen = [];
const second = () => seen.push('second');
const first = () => { seen.push('first'); e2.off('t', second); e2.on('t', () => seen.push('late')); };
e2.on('t', first); e2.on('t', second);
e2.emit('t');
assert.deepEqual(seen, ['first', 'second']);
seen.length = 0;
e2.off('t', first);
e2.emit('t');
assert.deepEqual(seen, ['late']);
// same fn twice; off removes one
const e3 = new EventEmitter();
let n = 0; const inc = () => n++;
e3.on('p', inc); e3.on('p', inc);
e3.emit('p'); assert.equal(n, 2);
e3.off('p', inc); e3.emit('p'); assert.equal(n, 3);
// instances independent
const e4 = new EventEmitter();
assert.equal(e4.emit('x', 1), false);
console.log('ok');
