// The footer's Turing machine and the FAQ, used the way a person would, in Chrome with no window: a phone's finger and a mouse.
// Needs Google Chrome and Node 22 or later, no packages.   node tests/test_footer.mjs            (--shots <folder> keeps pictures)
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { extname, join, normalize } from 'node:path';

const WEB = join(import.meta.dirname, '..', 'web'), SHOTS = process.argv.includes('--shots') ? process.argv[process.argv.indexOf('--shots') + 1] : '';
const CHROME = process.env.CHROME || ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].find(existsSync);
let bad = 0;
function check(name, ok, got = '') { console.log(`${ok ? 'ok  ' : 'FAIL'} ${name}${ok ? '' : '  ' + JSON.stringify(got)}`); if (!ok) bad++; }

// the machine itself, from the page's own table: a wrong sign in it once stopped after 19 steps
{
  const rules = readFileSync(join(WEB, 'footer.js'), 'utf8').match(/var WRITE = .*?;/)[0], { WRITE, MOVE, NEXT } = new Function(rules + 'return { WRITE, MOVE, NEXT }')();
  const tape = new Uint8Array(1 << 15); let pos = 1 << 14, state = 0, steps = 0, low = pos, high = pos;
  while (state < 5 && steps < 5e7) { const r = state * 2 + tape[pos]; tape[pos] = WRITE[r]; pos += MOVE[r]; state = NEXT[r]; steps++; if (pos < low) low = pos; if (pos > high) high = pos; }
  check('it stops after 47,176,870 steps with 4,098 ones, on a tape that fits', steps === 47176870 && tape.reduce((a, b) => a + b) === 4098 && high - low < 16384, [steps, high - low]);
}
if (!CHROME) { console.log(`skipped the page: no Chrome here`); process.exit(bad ? 1 : 0); }
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.json': 'application/json', '.woff2': 'font/woff2', '.webp': 'image/webp', '.png': 'image/png', '.jpg': 'image/jpeg' };
const server = createServer((req, res) => {
  const path = decodeURIComponent(req.url.split('?')[0]), file = join(WEB, normalize(path.endsWith('/') ? path + 'index.html' : path));
  if (!file.startsWith(WEB) || !existsSync(file) || statSync(file).isDirectory() || extname(file) === '.mp4') { res.writeHead(404).end(); return; }
  res.writeHead(200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream' }).end(readFileSync(file));
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const home = mkdtempSync(join(tmpdir(), 'footer-')), wait = ms => new Promise(r => setTimeout(r, ms));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${home}`, '--no-first-run', '--mute-audio', '--hide-scrollbars', ...(process.platform === 'linux' ? ['--no-sandbox', '--enable-unsafe-swiftshader', '--use-angle=swiftshader'] : []), 'about:blank'], { stdio: 'ignore' });
const port = join(home, 'DevToolsActivePort');
for (let i = 0; !existsSync(port); i++) { if (i > 900) { chrome.kill(); throw Error('Chrome did not start'); } await wait(100); }  // the shared iMac is slow to start it
await wait(200);
const tabs = await (await fetch(`http://127.0.0.1:${readFileSync(port, 'utf8').split('\n')[0]}/json`)).json(), ws = new WebSocket(tabs.find(t => t.type === 'page').webSocketDebuggerUrl);
await new Promise((yes, no) => { ws.onopen = yes; ws.onerror = no; });
let n = 0; const waiting = new Map(), errors = [];
ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id) { const [yes, no] = waiting.get(m.id); waiting.delete(m.id); m.error ? no(Error(m.error.message)) : yes(m.result); }
  if (m.method === 'Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  if (m.method === 'Runtime.consoleAPICalled' && /^footer/.test(m.params.args[0]?.value || '')) errors.push(m.params.args[0].value);
};
const cdp = (method, params = {}) => new Promise((yes, no) => { waiting.set(++n, [yes, no]); ws.send(JSON.stringify({ id: n, method, params })); });
const js = async code => { const r = await cdp('Runtime.evaluate', { expression: `(async () => (${code}))()`, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description); return r.result.value; };
await cdp('Page.enable'); await cdp('Runtime.enable');

const machine = () => js('(({ cell, ...m }) => ({ ...m, scroll: scrollY, says: document.querySelector(".foot-scene b").textContent }))(TapeMachine.get())');
const cell = c => js(`TapeMachine.get().cell(${c})`);
async function shot(name) { if (SHOTS) writeFileSync(join(SHOTS, name + '.png'), Buffer.from((await cdp('Page.captureScreenshot', { format: 'png' })).data, 'base64')); }

async function open(width, height, mobile, dark, still) {
  await cdp('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: mobile ? 2 : 1, mobile });
  await cdp('Emulation.setTouchEmulationEnabled', { enabled: mobile });
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: dark ? 'dark' : 'light' }, { name: 'prefers-reduced-motion', value: still ? 'reduce' : 'no-preference' }] });
  await cdp('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/` });
  for (let i = 0; i < 300 && !(await js('document.readyState === "complete" && !!window.TapeMachine').catch(() => false)); i++) await wait(200);
  await js('document.documentElement.style.scrollBehavior = "auto", document.querySelector(".foot-scene").scrollIntoView({ block: "end" })'); await wait(2500);
  return js('(r => ({ x: r.x, y: r.y, w: r.width, h: r.height }))(document.querySelector(".foot-scene").getBoundingClientRect())');
}
const finger = (type, x, y) => cdp('Input.dispatchTouchEvent', { type, touchPoints: type === 'touchEnd' ? [] : [{ x, y }] });
async function swipe(x, y, dx, dy, ms = 200) { await finger('touchStart', x, y); for (let i = 1; i <= 10; i++) { await finger('touchMove', x + dx * i / 10, y + dy * i / 10); await wait(ms / 10); } await finger('touchEnd'); }

try {
  // a phone
  let r = await open(390, 844, true, true), head = [r.x + r.w / 2, r.y + r.h * 0.4], a = await machine(), step = 0.285 * r.h;
  const due = Math.floor((Date.now() - Date.UTC(2026, 11, 28, 8)) / 1000 * 3) % 47176870;
  check('it is at the step the clock says', Math.abs(a.steps - due) < 30, [a.steps, due]);
  await shot('phone'); await wait(1200); let b = await machine();
  check('it runs by itself, about three steps a second', b.steps > a.steps && b.steps - a.steps < 12 && !b.yours, [a.steps, b.steps]);
  await swipe(head[0], head[1], 0, 120); await wait(700); b = await machine();
  check('a finger going down the page scrolls it and leaves the tape alone', b.scroll < a.scroll - 40 && !b.yours, b);
  await js('document.querySelector(".foot-scene").scrollIntoView({ block: "end" })'); await wait(300);
  a = await machine(); const c = Math.round(a.at) + 1, near = () => Promise.all([c - 1, c, c + 1].map(cell)), was = await near(), x = head[0] + (c - a.at) * step;   // the machine may take a step before the finger lands
  await finger('touchStart', x, head[1]); await finger('touchEnd'); await wait(120); await shot('phone-tap'); b = await machine();
  check('a tap flips the square under it', String(await near()) !== String(was) && b.bent, [was, await near(), b]);
  await finger('touchStart', ...head); await finger('touchEnd'); await wait(120);
  check('and it says so', /^Step [\d,]+$/.test(b.says), b.says);
  a = await machine(); await swipe(head[0] + 80, head[1], -170, 4, 260); b = await machine();
  // 170 points is a square and a half, less what a step of its own takes back as the finger lands
  check('a swipe pulls the tape the way it went', b.at > a.at + 0.2 && Math.abs(b.scroll - a.scroll) < 3, [a, b]);
  let d = b, far = b.at;   // how far the push took it: once it carries on, the machine itself may walk back
  for (let i = 0; i < 100 && d.steps === b.steps; i++) { await wait(60); d = await machine(); if (d.steps === b.steps) far = Math.max(far, d.at); }
  check('it coasts, clicks onto a square and carries on', far > b.at + 0.05 && d.steps > b.steps, [b, far, d]);
  a = await machine(); await finger('touchStart', ...head);
  for (let i = 0; i < 20 && (b = await machine()).steps - a.steps < 250; i++) await wait(500);   // a slow machine draws few frames, and each one moves it only so far
  await shot('phone-hold'); await finger('touchEnd');
  check('holding the head hurries it', b.steps - a.steps >= 250, [a.steps, b.steps]);
  check('nothing sticks out sideways on a phone', await js('document.documentElement.scrollWidth <= innerWidth'), await js('document.documentElement.scrollWidth'));
  // a mouse
  r = await open(1280, 860, false, false); head = [r.x + r.w / 2, r.y + r.h * 0.4]; await shot('desktop');
  const mouse = (type, mx, my, buttons = 0) => cdp('Input.dispatchMouseEvent', { type, x: mx, y: my, button: buttons || type === 'mouseReleased' ? 'left' : 'none', buttons, clickCount: 1 });
  a = await machine(); await mouse('mousePressed', head[0] + 300, head[1], 1); for (let i = 1; i <= 8; i++) { await mouse('mouseMoved', head[0] + 300 + i * 40, head[1], 1); await wait(16); }
  await mouse('mouseReleased', head[0] + 620, head[1]); b = await machine();
  check('a mouse drags it too', b.at < a.at - 1, [a.at, b.at]); await wait(1500); await shot('desktop-after');
  // the questions
  const asked = await js(`(async () => { const d = [...document.querySelectorAll('#faq details')]; d[1].open = true; const want = d[1].querySelector('p').textContent; d[1].querySelector('.say').click();
    for (let i = 0; i < 60; i++) { await new Promise(r => setTimeout(r, 100)); if (document.querySelector('#try').textContent.includes(want)) return [d.length, true]; } return [d.length, document.querySelector('#try').textContent.slice(-300)]; })()`);
  check('"Ask her this" gets the answer on the page from her', asked[0] >= 6 && asked[1] === true, asked);
  await js('document.querySelector("#faq").scrollIntoView()'); await wait(700); await shot('faq');
  // no motion wanted
  await open(1280, 860, false, true, true); a = await machine(); await shot('still'); await wait(1000); b = await machine();
  check('with reduced motion it is one still picture of the present', a.steps > 1000 && a.steps === b.steps, [a, b]);
  check('no errors on the page', !errors.length, errors);
} finally { ws.close(); chrome.kill(); server.close(); await wait(300); try { rmSync(home, { recursive: true, force: true, maxRetries: 5 }); } catch {} }
console.log(bad ? `${bad} failed` : 'all good'); process.exit(bad ? 1 : 0);
