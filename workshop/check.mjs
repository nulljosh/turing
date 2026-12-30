// node workshop/check.mjs SCRATCH BASE [phone]: watch the top demo take its turns, then press a "Try one" chip.
import { spawn } from "node:child_process"; import fs from "node:fs";
const [S, base, phone] = process.argv.slice(2), W = phone ? 390 : 1280, H = phone ? 844 : 800;
const p = spawn("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", ["--headless=new", "--remote-debugging-port=9381", "--user-data-dir=" + S + "/chrome-hero", "--no-first-run", "--autoplay-policy=no-user-gesture-required", "about:blank"], { stdio: "ignore" });
const zz = (n) => new Promise((r) => setTimeout(r, n)); let tab;
for (let i = 0; i < 80 && !tab; i++) { await zz(250); try { tab = (await (await fetch("http://127.0.0.1:9381/json")).json()).find((t) => t.type === "page"); } catch {} }
const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => ws.onopen = r);
let id = 0; const wait = new Map(), wrong = [], shots = [];
const send = (method, params = {}) => new Promise((r) => { wait.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
ws.onmessage = ({ data }) => { const m = JSON.parse(data); if (m.id) return wait.get(m.id)(m.result ?? m);
  if (m.method === "Runtime.exceptionThrown") wrong.push(m.params.exceptionDetails.exception?.description || m.params.exceptionDetails.text);
  if (m.method === "Log.entryAdded" && m.params.entry.level === "error") wrong.push(m.params.entry.text + " " + (m.params.entry.url || "")); };
const js = async (e) => (await send("Runtime.evaluate", { expression: e, awaitPromise: true, returnByValue: true })).result?.value;
const state = () => js(`(() => { const c = document.querySelector('.clip-screen'), f = document.querySelector('#screen video'), vis = (e) => e && !e.hidden && e.getClientRects().length > 0;
  return [document.querySelector('.film-title').textContent, vis(c) ? 'clip ' + c.currentSrc.split('/').pop() + ' t=' + c.currentTime.toFixed(1) + ' still=' + c.poster.split('/').pop() : '', vis(f) ? 'asked ' + f.currentSrc.split('/').pop() + ' t=' + f.currentTime.toFixed(1) : '', document.documentElement.scrollWidth - innerWidth].join(' | ') })()`);
const shot = async (name) => { const r = await send("Page.captureScreenshot", { format: "jpeg", quality: 80 }); const f = `${S}/hero-${phone ? "phone" : "desk"}-${name}.jpg`; fs.writeFileSync(f, Buffer.from(r.data, "base64")); shots.push(f); };
try {
  await send("Runtime.enable"); await send("Page.enable"); await send("Log.enable");
  await send("Emulation.setDeviceMetricsOverride", { width: W, height: H, deviceScaleFactor: 1, mobile: !!phone });
  await send("Page.navigate", { url: base + "/index.html" });
  let t = 0;
  for (const [at, name] of [[5, "go"], [13, "dust"], [21, "glass"], [29, "tree"], [37, "snake"], [45, "cube"], [58, "film"]]) { await zz((at - t) * 1000); t = at; console.log(at + "s", await state()); await shot(name); }
  if (!phone) {
    for (const q of ["a picture hidden in clear glass", "the snake that draws itself"]) {
      await js(`[...document.querySelectorAll('.tries [data-say]')].find((b) => b.dataset.say === ${JSON.stringify(q)}).click()`); await zz(3500); console.log("chip:", q, "->", await state()); }
    await shot("chip");
    console.log("try link:", await js(`[...document.querySelectorAll('#screen a')].map((a) => a.textContent + ' ' + a.getAttribute('href')).join()`));
  }
  console.log(wrong.filter((w) => !w.includes("8127")).join("\n") || "no errors");
} finally { ws.close(); p.kill(); }
