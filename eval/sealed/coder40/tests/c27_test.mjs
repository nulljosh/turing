import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { resolve } from 'node:path';
const ans = resolve(process.argv[2]);
const run = (input) => {
  const p = spawnSync(process.execPath, [ans], { input, encoding: 'utf8', timeout: 4000 });
  assert.equal(p.status, 0, p.stderr);
  return p.stdout.replace(/\n$/, '');
};
assert.equal(run('b\na\nb\nc\na\nb\n'), '3 b\n2 a\n1 c');
assert.equal(run('b\r\na\r\nb\r\n'), '2 b\n1 a');
assert.equal(run(''), '');
assert.equal(run('x\ny\nx'), '2 x\n1 y');
assert.equal(run('z\ny\nx\n'), '1 x\n1 y\n1 z');
assert.equal(run('a\nB\n'), '1 B\n1 a');
assert.equal(run('  x\nx\n  x\n\n\n'), '2   x\n1 x');
assert.equal(run('hello world\nhello world\nhello\n'), '2 hello world\n1 hello');
console.log('ok');
