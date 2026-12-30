const $ = (id) => document.getElementById(id), air = $("air"), W = 120, H = 80, still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const gl = air.getContext("webgl2", { alpha: false, antialias: false });
if (!gl) $("says").textContent = "This needs a browser with WebGL 2.";
gl.getExtension("EXT_color_buffer_float");
function program(v, f) {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
  gl.bindAttribLocation(p, 0, "a"); gl.linkProgram(p); return p;
}
const prog = program(`#version 300 es
  in vec3 a; uniform float turn, dot; uniform vec2 fit; out float deep;
  void main() { float c = cos(turn), s = sin(turn); deep = a.z * c - a.x * s; gl_Position = vec4((a.x * c + a.z * s) * fit.x, a.y * fit.y, 0., 1.); gl_PointSize = dot; }`, `#version 300 es
  precision highp float; in float deep; uniform float glow; out vec4 o;
  void main() { vec2 p = gl_PointCoord - .5; o = vec4(max(0., 1. - dot(p, p) * 4.) * glow, 0., 0., 1.); }`);
// The specks add up on a sheet of film with no upper limit, and the film is then developed like a sepia print.
const print = program(`#version 300 es
  in vec3 a; void main() { gl_Position = vec4(a.xy, 0., 1.); }`, `#version 300 es
  precision highp float; uniform sampler2D film; out vec4 o;
  void main() { float v = 1. - exp(-texelFetch(film, ivec2(gl_FragCoord.xy), 0).r * 1.05); v = pow(v, 1.15); o = vec4(vec3(1.06, .9, .69) * v, 1.); }`);
const film = gl.createTexture(), sheet = gl.createFramebuffer();
const at = Object.fromEntries(["turn", "dot", "fit", "glow"].map((n) => [n, gl.getUniformLocation(prog, n)]));
const page = gl.createBuffer(), cloud = gl.createBuffer(); gl.enableVertexAttribArray(0);
gl.bindBuffer(gl.ARRAY_BUFFER, page); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), gl.STATIC_DRAW); gl.blendFunc(gl.ONE, gl.ONE); gl.clearColor(0, 0, 0, 1);

let count = 0, views = 11, name = "", turn = 0, aim = null, running = false, clock = 0, dirty = true;
const STEP = () => Math.PI / views, near = (a) => Math.round(a / STEP()) * STEP();
function fill(specks, k, word) { gl.bindBuffer(gl.ARRAY_BUFFER, cloud); gl.bufferData(gl.ARRAY_BUFFER, specks, gl.STATIC_DRAW); count = specks.length / 3; views = k; name = word; dirty = true; }
function draw() {
  const r = Math.min(devicePixelRatio, 2), w = air.clientWidth * r | 0, h = air.clientHeight * r | 0; if (air.width !== w || air.height !== h) {
    air.width = w; air.height = h; gl.bindTexture(gl.TEXTURE_2D, film); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R16F, w, h, 0, gl.RED, gl.HALF_FLOAT, null); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST); gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.bindFramebuffer(gl.FRAMEBUFFER, sheet); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, film, 0);
  }
  const wide = Math.min(w, h * W / H), dot = Math.max(2, wide / 250), fx = wide / w, fy = wide * H / W / h;
  gl.bindFramebuffer(gl.FRAMEBUFFER, sheet); gl.viewport(0, 0, w, h); gl.clear(gl.COLOR_BUFFER_BIT); gl.enable(gl.BLEND); gl.useProgram(prog); gl.bindBuffer(gl.ARRAY_BUFFER, cloud); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0);
  gl.uniform1f(at.turn, turn); gl.uniform1f(at.dot, dot); gl.uniform2f(at.fit, fx, fy); gl.uniform1f(at.glow, .75 * wide * wide * H / W / (count * dot * dot * .39));
  gl.drawArrays(gl.POINTS, 0, count);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.disable(gl.BLEND); gl.useProgram(print); gl.bindBuffer(gl.ARRAY_BUFFER, page); gl.vertexAttribPointer(0, 3, gl.FLOAT, false, 0, 0); gl.drawArrays(gl.TRIANGLES, 0, 3);
}
function tell() {
  const k = turn / STEP(), i = Math.round(k), on = Math.abs(k - i) < .06, n = ((i % views) + views) % views, back = Math.floor(i / views) % 2 !== 0;
  $("says").textContent = running ? (name ? `Spelling ${name}.` : "Eleven looks at the same still cloud, eleven times a second.") : !on ? name ? "Between two letters. Keep turning." : "Between two photographs. Keep turning." : name ? `${name[n]}, letter ${n + 1} of ${views}${back ? ", from behind" : ""}.` : `Photograph ${n + 1} of 11${back ? ", from behind" : ""}.`;
}
function show() { $("turn").value = ((turn * 180 / Math.PI) % 360 + 360) % 360; tell(); }
(function frame(now) {
  requestAnimationFrame(frame); if (!count) return;
  if (running && now - clock > (name ? 1300 : 90)) { clock = now; const i = Math.round((aim ?? turn) / STEP()); if (name) aim = (i + 1) * STEP(); else { turn = ((i + 1) % views) * STEP(); dirty = true; } show(); }
  if (aim !== null) { const d = aim - turn; turn = Math.abs(d) < .0004 ? aim : turn + d * .12; if (turn === aim) aim = null; dirty = true; if (!running) show(); }
  if (dirty) { dirty = false; draw(); }
})(0);
new ResizeObserver(() => dirty = true).observe(air);
function run(on) { running = on; $("run").textContent = on ? "Stop" : name ? "Spell it" : "Make it run"; $("run").setAttribute("aria-pressed", on); if (!on) aim = near(aim ?? turn); clock = 0; show(); }
$("run").onclick = () => run(!running);
$("turn").oninput = (e) => { if (running) run(false); aim = null; turn = e.target.value * Math.PI / 180; dirty = true; tell(); };
let held = null;
air.onpointerdown = (e) => { if (running) run(false); aim = null; held = [e.clientX, turn]; air.setPointerCapture(e.pointerId); };
air.onpointermove = (e) => { if (held) { turn = held[1] + (e.clientX - held[0]) / air.clientWidth * 2; dirty = true; show(); } };
air.onpointerup = air.onpointercancel = () => { if (held) { held = null; if (Math.abs(turn - near(turn)) < STEP() * .3) aim = near(turn); } };   // let go close to a picture and it settles on it

// The horse, worked out ahead of time: how many specks at each height, then each speck's two places as bytes.
const COUNTS = [/*COUNTS*/], raw = Uint8Array.from(atob("/*SPECKS*/"), (c) => c.charCodeAt(0));
function horse() {
  worker?.terminate(); worker = null; const n = raw.length / 2, a = new Float32Array(n * 3); let y = 0, left = COUNTS[0];
  for (let i = 0; i < n; i++) { while (!left) left = COUNTS[++y]; left--; a[i * 3] = (raw[i * 2] + Math.random() - .5) / 127.5 - 1; a[i * 3 + 1] = 1 - (y + Math.random()) / H * 2; a[i * 3 + 2] = (raw[i * 2 + 1] + Math.random() - .5) / 127.5 - 1; }
  fill(a, 11, ""); if (running) run(false); aim = null; turn = still ? 0 : -STEP() * 1.5; aim = 0; $("run").disabled = false; $("run").textContent = "Make it run"; show();
}
let worker = null;
function spell(word) {
  worker?.terminate(); worker = new Worker(URL.createObjectURL(new Blob([`/*SOLVER*/`], { type: "text/javascript" })));
  if (running) run(false); $("run").disabled = true; const letters = [...word], K = letters.length, pics = new Uint8Array(K * W * H), c = Object.assign(document.createElement("canvas"), { width: W, height: H }).getContext("2d", { willReadFrequently: true });
  letters.forEach((l, k) => {
    c.fillStyle = "#000"; c.fillRect(0, 0, W, H); c.fillStyle = "#fff"; c.textAlign = "center"; c.font = "800 88px -apple-system, system-ui, sans-serif";
    const m = c.measureText(l), tall = m.actualBoundingBoxAscent + m.actualBoundingBoxDescent; c.save(); c.translate(W / 2, H / 2); const s = Math.min(1, 100 / m.width, 72 / tall); c.scale(s, s); c.fillText(l, 0, (m.actualBoundingBoxAscent - m.actualBoundingBoxDescent) / 2); c.restore();
    const d = c.getImageData(0, 0, W, H).data; for (let i = 0; i < W * H; i++) pics[k * W * H + i] = d[i * 4];
  });
  worker.onmessage = ({ data }) => {
    if (typeof data === "number") { $("says").textContent = `Working out where every speck goes. ${Math.round(data * 100)}%`; return; }
    fill(data, K, word); turn = -STEP() * .5; aim = 0; $("run").disabled = false; $("run").textContent = "Spell it"; worker.terminate(); worker = null; if (!still && K > 1) { run(true); clock = performance.now(); aim = 0; }
  };
  worker.onerror = () => { $("says").textContent = "That one didn't work. Try another word."; $("run").disabled = false; };
  worker.postMessage([pics, K]);
}
$("horse").onclick = horse;
$("write").onclick = () => { $("word").value = ""; $("pad").showModal(); };
$("form").onsubmit = (e) => { const w = $("word").value.replace(/\s+/g, ""); if (e.submitter?.value === "ok" && w) spell(w); };
horse(); if (!still) setTimeout(() => { if (!name && !running && !held) run(true); }, 2600);
