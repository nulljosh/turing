// The README's moving picture, docs/trailer.gif: the top of the landing page itself, filmed a frame at a time in Chrome with no window.
// The film (web/reel/hero-loop.mp4), her words (CUES in web/hero.js) and the look (web/landing.css) all come from the page, so after
// any of them changes, run this again. Needs Google Chrome and ffmpeg, Node 22 or later, and no packages.
//
//   node scripts/readme_gif.mjs                 # writes docs/trailer.gif
//   node scripts/readme_gif.mjs --still 9 a.png # one frame, 9 seconds in, to look at
import { spawn, execFileSync } from 'node:child_process';
import { createServer } from 'node:http';
import { createReadStream, existsSync, mkdtempSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { extname, join, normalize } from 'node:path';

const ROOT = join(import.meta.dirname, '..'), WEB = join(ROOT, 'web'), FPS = 10, W = 1080, H = 589, OUT_W = 760, ASK = 0.9, GREYS = 40, LOGO = 12;
const CHROME = process.env.CHROME || '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
// [the cue's second in the film, where to start, where to stop, seconds on screen, new film pictures a second (0 holds one)]
// In the page's own order, so the picture and the demo open on the same thing.
// Her chat moves at FPS; the film steps slower, because every new picture of it is what makes the file big.
const BEATS = [[0, 2.2, 4.8, 2.4, 5], [5, 7.4, 9.8, 1.8, 4], [25, 27.4, 29.8, 2.4, 10], [35, 35.4, 41.8, 4, 4], [42, 42.2, 45.8, 2.6, 2], [46, 46.2, 51.8, 3.8, 4],
  [52, 52.2, 54.8, 2.4, 4], [55, 55.6, 55.6, 1.5, 0], [56, 56.8, 56.8, 1.5, 0], [59, 59.2, 63.2, 3, 4], [65, 65.4, 70.6, 3.4, 4]];
const cues = new Function(readFileSync(join(WEB, 'hero.js'), 'utf8').match(/var CUES = \[[\s\S]*?\n  \];/)[0] + 'return CUES')();
const said = BEATS.map(([at]) => cues.find(c => c[0] === at) ?? (() => { throw Error(`web/hero.js has no cue at ${at}s any more: fix BEATS`); })());

// ---- the page, with byte ranges, or Chrome can't move around in the film ----
const TYPES = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.svg': 'image/svg+xml', '.mp4': 'video/mp4', '.json': 'application/json', '.woff2': 'font/woff2' };
const server = createServer((req, res) => {
  const path = decodeURIComponent(req.url.split('?')[0]), file = join(WEB, normalize(path.endsWith('/') ? path + 'index.html' : path));
  if (!file.startsWith(WEB) || !existsSync(file) || statSync(file).isDirectory()) { res.writeHead(404).end(); return; }
  const size = statSync(file).size, range = /bytes=(\d+)-(\d*)/.exec(req.headers.range || ''), from = range ? +range[1] : 0, to = range && range[2] ? +range[2] : size - 1;
  res.writeHead(range ? 206 : 200, { 'content-type': TYPES[extname(file)] || 'application/octet-stream', 'accept-ranges': 'bytes', 'content-length': to - from + 1,
    ...(range && { 'content-range': `bytes ${from}-${to}/${size}` }) });
  createReadStream(file, { start: from, end: to }).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));

// One GIF after another, each picture taking its own scene's colours along. ffmpeg can't do this in one go: once the colours
// change it stops storing only what moved, and the file is five times the size.
function joinGifs(parts) {
  const out = [parts[0].subarray(0, 13)];  // the size of the picture and the first scene's colours come from the first
  parts.forEach((g, n) => {
    const bits = g[10] & 7, colours = g.subarray(13, 13 + 3 * 2 ** (bits + 1));
    if (!n) out.push(colours);
    for (let i = 13 + colours.length; g[i] !== 0x3b;) {
      const from = i, picture = g[i] === 0x2c, own = picture && g[i + 9] & 0x80;
      let data = i + (picture ? 11 + (own ? 3 * 2 ** ((g[i + 9] & 7) + 1) : 0) : 2), end = data;
      while (g[end]) end += g[end] + 1;
      i = end + 1;
      if (picture && n && !own) { const head = Buffer.from(g.subarray(from, from + 10)); head[9] = head[9] & 0x40 | 0x80 | bits; out.push(head, colours, g.subarray(from + 10, i)); }
      else if (picture || g[from + 1] === 0xf9 || !n) out.push(g.subarray(from, i));  // timings always, the loop mark once
    }
  });
  return Buffer.concat([...out, Buffer.from([0x3b])]);
}

// ---- Chrome ----
const tmp = mkdtempSync(join(tmpdir(), 'readme-gif-')), wait = ms => new Promise(r => setTimeout(r, ms));
const chrome = spawn(CHROME, ['--headless=new', '--remote-debugging-port=0', `--user-data-dir=${tmp}/chrome`, '--hide-scrollbars', '--no-first-run',
  '--use-mock-keychain', '--disable-extensions', '--disable-sync', '--disable-background-networking', '--disable-component-update',  // none of it is in the picture, and it all takes time to start
  `--window-size=${W},${H}`, 'about:blank'], { stdio: 'ignore' });
try {
  const portFile = `${tmp}/chrome/DevToolsActivePort`;
  for (let i = 0; !existsSync(portFile); i++) { if (i > 3000 || chrome.exitCode !== null) throw Error('Chrome did not start'); await wait(100); }  // five minutes: the shared iMac is slow to start it
  await wait(200);
  const port = readFileSync(portFile, 'utf8').split('\n')[0];
  const tab = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(t => t.type === 'page');
  const ws = new WebSocket(tab.webSocketDebuggerUrl), waiting = new Map();
  await new Promise((ok, no) => { ws.onopen = ok; ws.onerror = no; });
  let n = 0;
  ws.onmessage = e => { const m = JSON.parse(e.data), w = waiting.get(m.id); if (w) { waiting.delete(m.id); m.error ? w[1](Error(m.error.message)) : w[0](m.result); } };
  const cdp = (method, params = {}) => new Promise((ok, no) => { waiting.set(++n, [ok, no]); ws.send(JSON.stringify({ id: n, method, params })); });
  const run = async expression => { const r = await cdp('Runtime.evaluate', { expression, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) throw Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
  await cdp('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  await cdp('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'dark' }, { name: 'prefers-reduced-motion', value: 'reduce' }] });  // still: the page leaves the film to us
  await cdp('Page.enable');
  await cdp('Page.navigate', { url: `http://127.0.0.1:${server.address().port}/` });
  await wait(1500);
  await run(`(async () => {
    document.head.insertAdjacentHTML('beforeend', \`<style>
      .nav, .cta, .tries, .desk-foot, .desk-right, .tape, .stage-art, .crt { display: none !important; }
      .wrap, .hero { padding: 0 !important; margin: 0 !important; max-width: none !important; } .hero { height: ${H}px !important; min-height: 0 !important; }
      .desk { grid-template: "space sam" minmax(0, 1fr) / minmax(0, 1fr) 316px !important; }
      .hero-copy { padding: 22px 20px 16px !important; } .hero-copy h1 { font-size: 58px !important; } .hero-film { margin-top: 18px !important; }
      #film-chat { justify-content: flex-end; } * { caret-color: transparent !important; animation: none !important; transition: none !important; }
    </style>\`);
    await document.fonts.ready;
    const v = document.querySelector('.hero-video'), chat = document.getElementById('film-chat'), field = document.getElementById('chat-input');
    v.pause(); v.preload = 'auto';
    document.addEventListener('timeupdate', e => e.stopImmediatePropagation(), true);  // hero.js writes the chat on this; here frame() does
    window.frame = async (t, lines, typed) => {
      chat.textContent = ''; for (const [who, text] of lines) { const p = document.createElement('p'); p.className = who; p.textContent = text; chat.append(p); }
      chat.scrollTop = 1e6; field.value = typed;
      if (Math.abs(v.currentTime - t) > .001) { const done = new Promise((ok, no) => { v.onseeked = ok; setTimeout(() => no(Error('the film would not move to ' + t)), 8000); }); v.currentTime = t; await done; }
      await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    };
  })()`);

  // ---- every frame: which beat, how much of the chat, and the next question being typed ----
  const shot = async (k) => {
    let t = k / FPS, i = 0;
    while (t >= BEATS[i][3] - 1e-9 && i < BEATS.length - 1) t -= BEATS[i++][3];
    const [, from, to, long, rate] = BEATS[i], at = rate ? Math.floor(t * rate + 1e-6) / rate : 0, left = long - t, next = said[i + 1]?.[1] ?? '';
    const lines = said.slice(Math.max(0, i - 2), i).flatMap(c => [['film-you', c[1]], ['film-she', c[2]]]);
    lines.push(['film-you', said[i][1]], ['film-she', said[i][2].slice(0, Math.round(t * 60))]);
    await run(`frame(${(from + (to - from) * Math.min(1, at / long)).toFixed(3)}, ${JSON.stringify(lines)}, ${JSON.stringify(next.slice(0, Math.round(next.length * Math.max(0, 1 - left / ASK) * 1.15)))})`);
    return Buffer.from((await cdp('Page.captureScreenshot', { format: 'png' })).data, 'base64');
  };
  const still = process.argv.indexOf('--still');
  if (still > 0) { writeFileSync(process.argv[still + 2], await shot(Math.round(+process.argv[still + 1] * FPS))); }
  else {
    const frames = Math.round(BEATS.reduce((s, b) => s + b[3], 0) * FPS), gif = join(ROOT, 'docs/trailer.gif'), ff = (...a) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...a]);
    for (let k = 0; k < frames; k++) writeFileSync(`${tmp}/${String(k).padStart(4, '0')}.png`, await shot(k));
    // One palette a scene: the film's own colours, and always the same greys and logo colours for the page around it, so her chat never changes.
    // No dither: what stands still then stays the same from frame to frame, and costs nothing.
    const box = q => run(`(() => { const r = document.querySelector('${q}').getBoundingClientRect(); return [r.width, r.height, r.x, r.y].map(Math.floor).join(':'); })()`);
    const film = await box('.hero-film .shot'), logo = await box('.sam-bar img'), parts = [];
    const colours = (from, crop, most) => { ff(...from, '-vf', `crop=${crop},palettegen=max_colors=${most}:reserve_transparent=0`, '-frames:v', '1', '-pix_fmt', 'rgba', '-f', 'rawvideo', `${tmp}/colours.raw`); return readFileSync(`${tmp}/colours.raw`).subarray(0, most * 4); };
    const page = Buffer.concat([...Array.from({ length: GREYS }, (_, i) => Buffer.from([...Array(3).fill(Math.round(i * 255 / (GREYS - 1))), 255])), colours(['-i', `${tmp}/0000.png`], logo, LOGO)]);
    let first = 0;
    BEATS.forEach(([, , , long, rate], b) => {
      const count = Math.round(long * FPS), pick = ['-framerate', `${FPS}`, '-start_number', `${first}`, '-t', `${count / FPS}`, '-i', `${tmp}/%04d.png`];
      const all = Buffer.alloc(1024);  // 16 x 16 colours, the last one see-through
      page.copy(all); colours(pick, film, rate ? 80 : 255 - GREYS - LOGO).copy(all, page.length);
      writeFileSync(`${tmp}/all-${b}.raw`, all);
      ff(...pick, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', '16x16', '-i', `${tmp}/all-${b}.raw`, '-filter_complex',
        `scale=${OUT_W}:-1:flags=lanczos[v];[v][1]paletteuse=dither=none:diff_mode=rectangle`, '-loop', '0', `${tmp}/${b}.gif`);
      parts.push(readFileSync(`${tmp}/${b}.gif`));
      first += count;
    });
    writeFileSync(gif, joinGifs(parts));
    console.log(`docs/trailer.gif: ${frames / FPS} s, ${(statSync(gif).size / 1e6).toFixed(1)} MB`);
  }
  ws.close();
} finally {
  chrome.kill(); server.close(); server.closeAllConnections();
  await wait(500); rmSync(tmp, { recursive: true, force: true, maxRetries: 5, retryDelay: 200 });
}
