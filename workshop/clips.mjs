// node workshop/clips.mjs SCRATCH BASE OUT [NAME]: record a short wide clip of each experiment for the display at the top of the landing page (web/reel/play).
import { spawn, execFileSync } from "node:child_process"; import fs from "node:fs";
const [S, base, out, only] = process.argv.slice(2), W = 960, H = 540;
const p = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", "--mute-audio", "--autoplay-policy=no-user-gesture-required", "--remote-debugging-port=9379", "--user-data-dir=" + S + "/chrome-clips", "--no-first-run", `--window-size=${W},${H}`, "about:blank"], { stdio: "ignore" });
const zz = (n) => new Promise((r) => setTimeout(r, n)); let tab;
for (let i = 0; i < 80 && !tab; i++) { await zz(250); try { tab = (await (await fetch("http://127.0.0.1:9379/json")).json()).find((t) => t.type === "page"); } catch {} }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => ws.onopen = r);
let id = 0, dir = "", n = 0, times = []; const wait = new Map(), wrong = [];
const send = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.id) return wait.get(m.id)(m.result ?? m);
  if (m.method === "Page.screencastFrame" && dir) { fs.writeFileSync(`${dir}/f${String(++n).padStart(4, "0")}.jpg`, Buffer.from(m.params.data, "base64")); times.push(m.params.metadata.timestamp); }
  if (m.method === "Page.screencastFrame") send("Page.screencastFrameAck", { sessionId: m.params.sessionId });
  if (m.method === "Runtime.exceptionThrown") wrong.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text); };
const js = async (e) => { const r = await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true }); if (r.exceptionDetails) wrong.push(r.exceptionDetails.exception?.description?.slice(0, 200)); return r.result?.value; };
const glide = (ms, body) => js(`new Promise((r) => { const t0 = performance.now(); (function f(t) { const k = Math.min(1, (t - t0) / ${ms}), e = k * k * (3 - 2 * k); ${body}; k < 1 ? requestAnimationFrame(f) : r(); })(t0); })`);
const full = "document.body.style.cssText='display:block;padding:0;min-height:0;overflow:hidden;background:#000'; document.querySelector('main').style.display='none';";
const acts = {
  sheets: [`document.querySelectorAll('h1,p,form,a').forEach((e) => e.style.display='none'); document.body.style.cssText='padding:0;height:540px;min-height:0;justify-content:center;overflow:hidden'; $('table').style.width='710px'; 1`,
    async () => { await zz(1800); await js("$('stack').click()"); await zz(3200); await js("$('stack').click()"); await zz(1600); }],
  sound: [`document.querySelector('main').style.display='none'; document.body.style.cssText='display:flex;flex-direction:column;flex-wrap:nowrap;gap:6px;padding:0;height:540px;min-height:0;overflow:hidden'; $('xy').style.cssText='width:330px;height:330px'; $('spec').style.cssText='width:864px;height:200px;border:0'; 1`,
    async () => { await zz(500); await js("$('play').click()"); await zz(Math.round(await js("made.left.length / RATE") * 1000) - 120); }],
  shadow: [`${full} $('c').style.cssText='width:960px;height:540px'; tour=false; look(-1); 1`,
    async () => { await zz(1600); for (const [i, ms] of [[0, 2200], [1, 2200], [2, 2200], [-1, 2000]]) { await js(`look(${i})`); await zz(ms); } }],
  dust: [`${full} air.style.cssText='width:960px;height:540px'; aim=null; turn=-STEP()*1.5; dirty=true; 1`,
    async () => { await glide(2200, "turn = -STEP() * 1.5 * (1 - e); dirty = true"); await zz(500); await js("run(true)"); await zz(4200); await js("run(false); aim=null"); await glide(1600, "turn = STEP() * 2.5 * e; dirty = true"); await zz(300); }],
  glass: [`${full} room.style.cssText='width:960px;height:540px'; goal=null; far=0; side=-.04; dirty=true; 1`,
    async () => { await zz(700); await glide(4200, "goal = null; far = e; dirty = true"); await zz(2600); }],
  tree: [`${full} document.querySelector('.frame').style.cssText='width:540px;height:540px;margin:0 auto'; born(); 1`,
    async () => { await zz(4500); await js("$('prune').click()"); await zz(4000); }],
  snake: [`${full} document.querySelector('.frame').style.cssText='width:540px;height:540px;margin:0 auto'; 1`,
    async () => { await zz(1000); await js("$('bite').click()"); await zz(1300); await js("$('run').click()"); await zz(5200); }],
};
try {
  await send("Runtime.enable"); await send("Page.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: false });
  fs.mkdirSync(out, { recursive: true });
  for (const [name, [setup, play]] of Object.entries(acts).filter(([n]) => !only || n === only)) {
    dir = ""; await send("Page.navigate", { url: `${base}/play/${name}.html` }); await zz(name === "snake" ? 2500 : 1800);
    await js(setup); await zz(600);
    dir = `${S}/clip-${name}`; fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir); n = 0; times = [];
    await send("Page.startScreencast", { format: "jpeg", quality: 88, maxWidth: W, maxHeight: H, everyNthFrame: 1 });
    await play(); await send("Page.stopScreencast"); await zz(200);
    fs.writeFileSync(`${dir}/list.txt`, times.map((t, i) => `file 'f${String(i + 1).padStart(4, "0")}.jpg'\nduration ${Math.max(0.001, Math.min(3, (times[i + 1] ?? t + 1.2) - t)).toFixed(3)}`).join("\n") + `\nfile 'f${String(n).padStart(4, "0")}.jpg'\n`);
    execFileSync("ffmpeg", ["-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", `${dir}/list.txt`, "-vf", "fps=22,scale=960:540", "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", name === "dust" ? "33" : "28", "-an", "-movflags", "+faststart", `${out}/${name}.mp4`]);
    console.log(name, n, "frames", (times.at(-1) - times[0]).toFixed(1), "s", fs.statSync(`${out}/${name}.mp4`).size, "bytes");
  }
  console.log(wrong.length ? wrong.join("\n") : "no errors");
} finally { ws.close(); p.kill(); }
