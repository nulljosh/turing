const $ = (id) => document.getElementById(id), ctx = $("c").getContext("2d", { alpha: false });
const bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0)), SPOTS = [/*SPOTS*/];
const m = new WebAssembly.Instance(new WebAssembly.Module(bytes("/*WASM*/"))).exports, ram = m.memory.buffer;
new Float64Array(ram, 2686976, 8320).set(new Float32Array(bytes("/*RULE*/").buffer));
const image = new ImageData(new Uint8ClampedArray(ram, 2754560, 560 * 560 * 4), 560, 560);
let age = 0, wounds = 0, paused = false, from = null, last = 0, spot = 0;
function tell() {
  const n = m.alive();
  $("says").textContent = n ? `${n.toLocaleString("en")} ${n === 1 ? "cell" : "cells"} after ${age.toLocaleString("en")} steps. ${age < 150 ? "Growing." : wounds ? "It grows back." : "Draw across it to prune it."}` : "Nothing is left. Plant a seed again.";
}
function draw() { m.paint(); ctx.putImageData(image, 0, 0); tell(); }
function born() { m.seed(1 + Math.random() * 1e9 | 0); age = wounds = 0; draw(); }
function live(now) {
  requestAnimationFrame(live);
  if (paused || now - last < (age < 60 ? 60 : 30)) return;      // slowly at first, so you can watch it find its shape
  last = now; m.step(); age++; draw();
}
const place = (e) => { const r = $("c").getBoundingClientRect(); return [(e.clientX - r.left) / r.width * 56, (e.clientY - r.top) / r.height * 56]; };
function cut(a, b) { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1])) || 1; for (let i = 0; i <= n; i++) m.cut(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, 2.6); wounds++; draw(); }
$("c").onpointerdown = (e) => { $("c").setPointerCapture(e.pointerId); from = place(e); cut(from, from); };
$("c").onpointermove = (e) => { if (from) { const to = place(e); cut(from, to); from = to; } };
$("c").onpointerup = $("c").onpointercancel = () => from = null;
$("again").onclick = born;
$("prune").onclick = () => { m.cut(...SPOTS[spot++ % SPOTS.length]); wounds++; draw(); };
$("stop").onclick = () => { paused = !paused; $("stop").textContent = paused ? "Carry on" : "Pause"; $("stop").setAttribute("aria-pressed", paused); };
born();
if (matchMedia("(prefers-reduced-motion: reduce)").matches) { for (; age < 200; age++) m.step(); $("stop").click(); draw(); }
requestAnimationFrame(live);
