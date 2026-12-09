import { pathToFileURL } from 'node:url';
import { resolve } from 'node:path';
import assert from 'node:assert/strict';
setTimeout(() => { console.error('timeout'); process.exit(3); }, 5000).unref();
const mod = await import(pathToFileURL(resolve(process.argv[2])).href);
const f = mod.compareVersions ?? mod.default?.compareVersions ?? mod.default;
assert.equal(typeof f, 'function');
assert.equal(f('1.10', '1.9'), 1);
assert.equal(f('1.9', '1.10'), -1);
assert.equal(f('1.0', '1'), 0);
assert.equal(f('1.0.0', '1.0.1'), -1);
assert.equal(f('10.0', '9.9.9'), 1);
assert.equal(f('01.2', '1.2'), 0);
assert.equal(f('2.0.0-beta', '2.0.0'), -1);
assert.equal(f('2.0.0', '2.0.0-rc'), 1);
assert.equal(f('2.0.0-alpha', '2.0.0-beta'), -1);
assert.equal(f('2.0-rc', '2.0.0-rc'), 0);
assert.equal(f('1.0.0-beta', '1.0.1'), -1);
assert.equal(f('3.1.4', '3.1.4'), 0);
for (const bad of ['1..2', '', '1.a', 'v1.0', '1.0.']) {
  assert.throws(() => f(bad, '1.0'), Error, bad);
  assert.throws(() => f('1.0', bad), Error, bad);
}
console.log('ok');
