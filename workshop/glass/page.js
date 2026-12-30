const $ = (id) => document.getElementById(id), N = 256, M = N * N, room = $("room"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const bytes = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0));
const gl = room.getContext("webgl2", { antialias: true, alpha: false });
if (!gl || !gl.getExtension("EXT_color_buffer_float")) $("says").textContent = "This needs a browser with WebGL 2.";
gl.getExtension("OES_texture_float_linear");

// Everything is measured in widths of the glass. The wall is z = 0, the sun shines straight at it, and the glass hangs at z = far * REACH.
const REACH = 1.5, SPAN = 1.7, HEAD = `#version 300 es
precision highp float; precision highp sampler2D;
uniform mat4 eye; uniform vec3 from; uniform float far; uniform sampler2D slope, light;
const float REACH = ${REACH.toFixed(2)}, SPAN = ${SPAN.toFixed(2)};
vec3 lit(vec2 p) { vec2 u = p / SPAN + .5; float a = texture(light, u).r * step(0., u.x) * step(u.x, 1.) * step(0., u.y) * step(u.y, 1.); return vec3(1., .86, .62) * a; }
vec3 film(vec3 c) { c = 1. - exp(-c * .78); return pow(c, vec3(1. / 2.2)); }
`;
function program(v, f) {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, HEAD + s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
  gl.bindAttribLocation(p, 0, "a"); gl.linkProgram(p);
  return { p, u: Object.fromEntries(["eye", "from", "far", "slope", "light"].map((n) => [n, gl.getUniformLocation(p, n)])) };
}
const fall = program(`in vec2 a; out vec2 was, now; void main() { vec2 s = texture(slope, a + .5).rg; was = a; now = a - far * s; gl_Position = vec4(now / SPAN * 2., 0., 1.); }`,
  `in vec2 was, now; out vec4 c; float area(vec2 p) { vec2 u = dFdx(p), v = dFdy(p); return abs(u.x * v.y - u.y * v.x); } void main() { c = vec4(min(area(was) / max(area(now), 1e-12), 60.), 0., 0., 1.); }`);
const wall = program(`in vec2 a; out vec2 p; void main() { p = a * 9.; gl_Position = eye * vec4(p, 0., 1.); }`,
  `in vec2 p; out vec4 c; void main() { float d = length(p), glow = .05 * exp(-d * d * .9); c = vec4(film(lit(p) + vec3(1., .82, .62) * glow), 1.); }`);
const pane = program(`in vec2 a; out vec3 w; out vec2 q; void main() { q = a; w = vec3(a, far * REACH + .012); gl_Position = eye * vec4(w, 1.); }`,
  `in vec3 w; in vec2 q; out vec4 c;
  float bar(float x, float w) { return smoothstep(w, w - .05, abs(x)); }
  float window(vec3 d) { vec2 s = d.xy / max(abs(d.z), .05) + vec2(.72, .16); return bar(s.x, .34) * bar(s.y, .42) * (1. - bar(s.x, .06)) * (1. - bar(s.y + .08, .06)); }   // the room's other window, seen in the glass
  void main() {
    vec2 s = texture(slope, q + .5).rg; vec3 n = normalize(vec3(s * 2.6, 1.)), v = normalize(w - from), r = reflect(v, n);
    vec3 b = normalize(v - vec3(s * 1.1, 0.)); vec2 hit = w.xy + b.xy / min(b.z, -.05) * -w.z;
    float edge = max(abs(q.x), abs(q.y)), rim = smoothstep(.488, .496, edge);
    vec3 k = lit(hit) * .92 + vec3(1., .94, .84) * (window(r) * .085 + .016 + max(dot(n.xy, vec2(-.6, .8)), 0.) * .16) + rim * vec3(.5, .62, .6);
    c = vec4(film(k), 1.);
  }`);
const beam = program(`in vec2 a; out float z; void main() { vec2 g = floor(a) / 32. - .5 + 1. / 64.; float t = fract(a.x) > .25 ? 1. : 0.; vec2 s = texture(slope, g + .5).rg; z = t; gl_Position = eye * vec4(g - far * s * (1. - t), far * REACH * t, 1.); }`,
  `in float z; out vec4 c; void main() { c = vec4(vec3(1., .82, .55) * .034 * smoothstep(0., .55, z), 1.); }`);
const box = (data) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW); return b; };
const square = box([-.5, -.5, .5, -.5, -.5, .5, .5, .5]), grid = [], rays = [], index = [];
for (let y = 0; y <= N; y++) for (let x = 0; x <= N; x++) grid.push(x / N - .5, y / N - .5);
for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = y * (N + 1) + x; index.push(i, i + 1, i + N + 1, i + 1, i + N + 2, i + N + 1); }
for (let y = 0; y < 32; y++) for (let x = 0; x < 32; x++) rays.push(x, y, x + .5, y);
const sheet = box(grid), lines = box(rays), faces = gl.createBuffer();
gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, faces); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(index), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0);
function texture(size, inside, format, type, data) {
  const t = gl.createTexture(); gl.bindTexture(gl.TEXTURE_2D, t); gl.texImage2D(gl.TEXTURE_2D, 0, inside, size, size, 0, format, type, data);
  for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_MAG_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v);
  return t;
}
const LIGHT = 1024, slopes = texture(N, gl.RG16F, gl.RG, gl.FLOAT, null), spot = texture(LIGHT, gl.R16F, gl.RED, gl.HALF_FLOAT, null), into = gl.createFramebuffer();
gl.bindFramebuffer(gl.FRAMEBUFFER, into); gl.framebufferTexture2D(gl.FRAMEBUFFER, gl.COLOR_ATTACHMENT0, gl.TEXTURE_2D, spot, 0);

let height = new Float32Array(M), far = 0, goal = null, side = 0, up = 0, dirty = true;
function hang(p) {                                                 // put a height into the glass: its slopes go to the graphics chip, the right way up
  height = p; const s = new Float32Array(M * 2), at = (x, y) => p[Math.min(Math.max(y, 0), N - 1) * N + Math.min(Math.max(x, 0), N - 1)];
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const i = ((N - 1 - y) * N + x) * 2; s[i] = (at(x + 1, y) - at(x - 1, y)) / 2 / N; s[i + 1] = -(at(x, y + 1) - at(x, y - 1)) / 2 / N; }
  gl.bindTexture(gl.TEXTURE_2D, slopes); gl.texImage2D(gl.TEXTURE_2D, 0, gl.RG16F, N, N, 0, gl.RG, gl.FLOAT, s); dirty = true;
}
function camera(wide) {
  const tall = wide < 0.9, a = (tall ? .22 : .66) + side, b = (tall ? .62 : .2) + up, d = tall ? 4.1 : 3.5, aim = [0, tall ? .1 : 0, .7];
  const f = [Math.sin(a) * Math.cos(b), Math.sin(b), Math.cos(a) * Math.cos(b)], from = aim.map((v, i) => v + f[i] * d);
  const x = [Math.cos(a), 0, -Math.sin(a)], y = [f[1] * x[2] - f[2] * x[1], f[2] * x[0] - f[0] * x[2], f[0] * x[1] - f[1] * x[0]], k = 1 / Math.tan(.29), sx = wide < 1 ? k : k / wide, sy = wide < 1 ? k * wide : k;
  const m = (v) => v[0] * from[0] + v[1] * from[1] + v[2] * from[2], n = .1, z = 40, p = (z + n) / (n - z), q = 2 * z * n / (n - z);
  return { from, eye: [sx * x[0], sy * y[0], p * f[0], -f[0], sx * x[1], sy * y[1], p * f[1], -f[1], sx * x[2], sy * y[2], p * f[2], -f[2], -sx * m(x), -sy * m(y), -p * m(f) + q, m(f)] };
}
function draw() {
  const r = Math.min(devicePixelRatio, 2), w = room.clientWidth * r | 0, h = room.clientHeight * r | 0; if (room.width !== w || room.height !== h) { room.width = w; room.height = h; }
  const { from, eye } = camera(w / h);
  const use = (g, buffer) => {
    gl.useProgram(g.p); gl.uniformMatrix4fv(g.u.eye, false, eye); gl.uniform3fv(g.u.from, from); gl.uniform1f(g.u.far, far); gl.uniform1i(g.u.slope, 0); gl.uniform1i(g.u.light, 1);
    gl.bindBuffer(gl.ARRAY_BUFFER, buffer); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
  };
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, slopes);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, null);
  gl.bindFramebuffer(gl.FRAMEBUFFER, into); gl.viewport(0, 0, LIGHT, LIGHT); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT);
  gl.enable(gl.BLEND); gl.blendFunc(gl.ONE, gl.ONE); use(fall, sheet); gl.drawElements(gl.TRIANGLES, N * N * 6, gl.UNSIGNED_INT, 0);
  gl.bindFramebuffer(gl.FRAMEBUFFER, null); gl.bindTexture(gl.TEXTURE_2D, spot); gl.viewport(0, 0, w, h); gl.disable(gl.BLEND); gl.clear(gl.COLOR_BUFFER_BIT);
  use(wall, square); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  gl.enable(gl.BLEND); use(beam, lines); gl.drawArrays(gl.LINES, 0, 2048); gl.disable(gl.BLEND);
  use(pane, square); gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  gl.activeTexture(gl.TEXTURE0);
}
(function frame(now) {
  requestAnimationFrame(frame);
  if (goal !== null) { const d = goal - far; far = Math.abs(d) < .002 ? goal : far + Math.min(Math.abs(d) * .045 + .0012, Math.abs(d)) * Math.sign(d); if (far === goal) goal = null; $("far").value = far; dirty = true; }
  if (dirty) { dirty = false; draw(); }
})();
new ResizeObserver(() => dirty = true).observe(room);
const go = (to) => { if (still) { far = to; $("far").value = to; dirty = true; } else { far = 0; goal = to; } };
$("far").oninput = (e) => { goal = null; far = +e.target.value; dirty = true; };
let held = null;
room.onpointerdown = (e) => { held = [e.clientX, e.clientY, side, up]; room.setPointerCapture(e.pointerId); };
room.onpointermove = (e) => { if (held) { side = Math.max(-1.5, Math.min(.6, held[2] - (e.clientX - held[0]) / 260)); if (e.pointerType === "mouse") up = Math.max(-.6, Math.min(.8, held[3] + (e.clientY - held[1]) / 260)); dirty = true; } };
room.onpointerup = room.onpointercancel = () => held = null;

// The real thing: 10 cm of acrylic, 30 cm from the wall. Acrylic bends light by half its slope.
const WIDE = 100, AWAY = 300, BEND = 1.49, deep = (p) => { let a = 1e9, b = -1e9; for (const v of p) { a = Math.min(a, v); b = Math.max(b, v); } return (b - a) * WIDE * WIDE / (M * AWAY * (BEND - 1)); };
const tell = (right) => $("says").textContent = `${Math.round(right * 100)}% of the light lands in the right spot. Made 10 cm wide, the ripples would be ${deep(height).toFixed(1)} mm deep.`;
let worker = null;
function solve(picture) {                                          // 256 by 256, 0 to 1; watch the glass take shape
  worker?.terminate(); worker = new Worker(URL.createObjectURL(new Blob([`/*SOLVER*/`], { type: "text/javascript" })));
  $("print").disabled = true; goal = null; far = 1; $("far").value = 1; $("says").textContent = "Working out the ripples.";
  worker.onmessage = ({ data }) => {
    hang(data.p);
    if (data.done) { $("print").disabled = false; tell(data.right); go(1); worker.terminate(); worker = null; } else $("says").textContent = `Working out the ripples. ${Math.round(data.part * 100)}%`;
  };
  worker.onerror = () => { $("says").textContent = "That one didn't work. Try another picture."; };
  worker.postMessage(picture);
}
const READY = "/*WAVE*/", LEVEL = +"/*LEVEL*/", RIGHT = +"/*RIGHT*/";  // the Great Wave, worked out ahead of time: each height as a whole number of LEVELs, as steps from its neighbour
function wave() { worker?.terminate(); worker = null; $("print").disabled = false; const s = new Int16Array(bytes(READY).buffer); hang(Float32Array.from(s, (v) => v * LEVEL)); tell(RIGHT); go(1); }
$("wave").onclick = wave;

function grey(ctx) { const d = ctx.getImageData(0, 0, N, N).data, g = new Float64Array(M); for (let i = 0; i < M; i++) g[i] = ((d[i * 4] * .3 + d[i * 4 + 1] * .59 + d[i * 4 + 2] * .11) / 255) ** 1.6; return g; }
$("photo").onchange = async (e) => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  let b; try { b = await createImageBitmap(f); } catch { $("says").textContent = "That file isn't a picture I can open."; return; }
  const c = Object.assign(document.createElement("canvas"), { width: N, height: N }).getContext("2d", { willReadFrequently: true }), s = Math.min(b.width, b.height);
  c.imageSmoothingQuality = "high"; c.drawImage(b, (b.width - s) / 2, (b.height - s) / 2, s, s, 0, 0, N, N);
  const g = grey(c), o = g.slice().sort(), lo = o[M * .02 | 0], hi = Math.max(o[M * .98 | 0], lo + .05); solve(g.map((v) => Math.min(1, Math.max(0, (v - lo) / (hi - lo)))));
};
const ink = $("ink").getContext("2d", { willReadFrequently: true }); let pen = null;
const wipe = () => { ink.fillStyle = "#000"; ink.fillRect(0, 0, N, N); };
const spotOn = (e) => { const r = $("ink").getBoundingClientRect(); return [(e.clientX - r.left) / r.width * N, (e.clientY - r.top) / r.height * N]; };
$("ink").onpointerdown = (e) => { $("ink").setPointerCapture(e.pointerId); pen = spotOn(e); $("ink").onpointermove(e); };
$("ink").onpointermove = (e) => { if (!pen) return; const to = spotOn(e); ink.strokeStyle = "#fff"; ink.lineWidth = 11; ink.lineCap = "round"; ink.beginPath(); ink.moveTo(...pen); ink.lineTo(to[0] + .01, to[1]); ink.stroke(); pen = to; };
$("ink").onpointerup = $("ink").onpointercancel = () => pen = null;
$("word").oninput = () => {
  wipe(); const t = $("word").value.trim().split(/\s+/), font = (s) => ink.font = `700 ${s}px -apple-system, system-ui, sans-serif`; let s = 130; font(s);
  while (s > 14 && (Math.max(...t.map((q) => ink.measureText(q).width)) > 220 || s * t.length * 1.1 > 230)) font(--s);
  ink.fillStyle = "#fff"; ink.textAlign = "center"; ink.textBaseline = "middle"; t.forEach((q, i) => ink.fillText(q, 128, 128 + (i - (t.length - 1) / 2) * s * 1.1));
};
$("draw").onclick = () => { wipe(); $("word").value = ""; $("pad").showModal(); };
$("clear").onclick = () => { wipe(); $("word").value = ""; };
$("close").onclick = () => $("pad").close();
$("make").onclick = () => { const g = grey(ink); if (Math.max(...g) < .1) { $("word").focus(); return; } $("pad").close(); solve(g); };

/*STL*/
$("print").onclick = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([stl(height)], { type: "model/stl" })); a.download = "glass.stl"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1e4); };
wave();
