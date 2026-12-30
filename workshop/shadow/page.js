/*SOLVE*/
const $ = (id) => document.getElementById(id), GAP = 0.35, EDGE = 0.1, TALL = H / WIDE, gl = $("c").getContext("webgl2", { antialias: true });
const still = matchMedia("(prefers-reduced-motion: reduce)").matches;
if (!gl) $("says").textContent = "This needs a browser with WebGL 2.";
function program(v, f) {
  const p = gl.createProgram();
  for (const [t, s] of [[gl.VERTEX_SHADER, v], [gl.FRAGMENT_SHADER, f]]) { const h = gl.createShader(t); gl.shaderSource(h, "#version 300 es\nprecision highp float;\n" + s); gl.compileShader(h); if (!gl.getShaderParameter(h, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(h)); gl.attachShader(p, h); }
  gl.bindAttribLocation(p, 0, "a"); gl.bindAttribLocation(p, 1, "b"); gl.linkProgram(p); return p;
}
// turn the room by yaw, tip it by pitch, and look straight at it: no perspective, so each lamp's view is exactly its shadow
const EYE = `uniform vec2 turn, fit;
vec4 eye(vec3 p) { p += vec3(.125); /* the middle of the three walls */ float c = cos(turn.x), s = sin(turn.x), d = cos(turn.y), e = sin(turn.y);
  vec3 q = vec3(c * p.x - s * p.z, p.y, s * p.x + c * p.z); q = vec3(q.x, d * q.y - e * q.z, e * q.y + d * q.z); return vec4(q.xy * fit, -q.z * .4, 1.); }`;
const stone = program(EYE + `in vec3 a, b; out vec3 n; void main() { n = b; gl_Position = eye(a); }`,
  `in vec3 n; out vec4 o; void main() { float k = .16 + max(n.x, 0.) * .2 + max(n.y, 0.) * .34 + max(n.z, 0.) * .06; o = vec4(vec3(.95, .66, .36) * k, 1.); }`);
const wall = program(EYE + `in vec3 a, b; out vec2 u; void main() { u = b.xy; gl_Position = eye(a); }`,
  `in vec2 u; uniform sampler2D shade; uniform float tone; out vec4 o; void main() {
    float in_ = step(0., u.x) * step(u.x, 1.) * step(0., u.y) * step(u.y, 1.), dark = texture(shade, u).r * in_;
    o = vec4(mix(vec3(.93, .84, .68) * tone, vec3(.09, .065, .045), dark), 1.); }`);
const at = (p, n) => gl.getUniformLocation(p, n), box = gl.createBuffer(), walls = gl.createBuffer(), textures = [0, 1, 2].map(() => gl.createTexture());
// three walls: behind, to the left, and the floor. Each corner is [place, where on its shadow]
const corners = [], lo = -.5 - GAP, hi = .5 + EDGE, low = -TALL / 2 - GAP, high = TALL / 2 + EDGE, down = (y) => (TALL / 2 - y) / TALL;
for (const [us, vs, uv] of [[[lo, hi], [low, high], (x, y) => [[x, y, lo], [x + .5, down(y)]]], [[lo, hi], [low, high], (z, y) => [[lo, y, z], [.5 - z, down(y)]]], [[lo, hi], [lo, hi], (x, z) => [[x, low, z], [x + .5, .5 - z]]]])
  for (const [i, j] of [[0, 0], [1, 0], [0, 1], [0, 1], [1, 0], [1, 1]]) { const [p, u] = uv(us[i], vs[j]); corners.push(...p, ...u, 0); }
gl.bindBuffer(gl.ARRAY_BUFFER, walls); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(corners), gl.STATIC_DRAW);
const FACES = [[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]];
function surface(v) {                                          // every face of a voxel that has air against it
  const size = [WIDE, H, WIDE], has = (X, Y, Z) => X >= 0 && X < WIDE && Y >= 0 && Y < H && Z >= 0 && Z < WIDE && v[((WIDE - 1 - Z) * H + (H - 1 - Y)) * WIDE + X], out = [];
  for (let Z = 0; Z < WIDE; Z++) for (let Y = 0; Y < H; Y++) for (let X = 0; X < WIDE; X++) if (has(X, Y, Z)) for (const f of FACES) {
    if (has(X + f[0], Y + f[1], Z + f[2])) continue;
    const k = f.findIndex((q) => q), i = (k + 1) % 3, j = (k + 2) % 3, q = (a, b) => { const p = [X, Y, Z]; p[k] += f[k] > 0; p[i] += a; p[j] += b; return p.map((c, m) => (c - size[m] / 2) / WIDE); };
    const [a, b, c, d] = [q(0, 0), q(1, 0), q(1, 1), q(0, 1)];
    for (const p of f[k] > 0 ? [a, b, c, a, c, d] : [a, c, b, a, d, c]) out.push(...p, ...f);
  }
  return new Float32Array(out);
}
let mesh = null, views = [], words = [], yaw = .75, pitch = .55, goal = null, away = 1, tour = !still, since = 0;
function carveIt() {
  const typed = [0, 1, 2].map((i) => $("w" + i).value.toUpperCase().replace(/[^A-Z]/g, "").slice(0, 4));
  if (typed.some((w) => w.length < 4)) { $("says").textContent = "Each word needs four letters."; return; }
  words = typed; words.forEach((w, i) => $("w" + i).value = w);
  const r = solve(words), v = r.v;
  mesh = surface(v); gl.bindBuffer(gl.ARRAY_BUFFER, box); gl.bufferData(gl.ARRAY_BUFFER, mesh, gl.STATIC_DRAW);
  const dims = [[WIDE, H], [WIDE, H], [WIDE, WIDE]], shade = dims.map(([w, h]) => new Uint8Array(w * h));
  for (let z = 0; z < WIDE; z++) for (let y = 0; y < H; y++) for (let x = 0; x < WIDE; x++) if (v[(z * H + y) * WIDE + x]) shade[0][y * WIDE + x] = shade[1][y * WIDE + z] = shade[2][z * WIDE + x] = 255;
  textures.forEach((t, i) => { gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, ...dims[i], 0, gl.RED, gl.UNSIGNED_BYTE, shade[i]);
    for (const [k, q] of [[gl.TEXTURE_MIN_FILTER, gl.LINEAR], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, q); });
  views = r.order.map((i) => words[i]); views.forEach((w, i) => $("v" + i).textContent = `${["Front", "Side", "Top"][i]}: ${w}`);
  const n = Math.floor(r.kept * 100);
  $("says").textContent = r.kept === 1 ? "All three words are exact. It prints as four blocks." : r.kept >= .95 ? `Close: one letter has a few nicks and keeps ${n}%. It still reads.` : `These words fight each other: one letter keeps only ${n}%. Swap a word.`;
}
const LAMPS = [[0, 0], [Math.PI / 2, 0], [0, Math.PI / 2]];
function look(i) { goal = i < 0 ? [.75, .55, 1] : [...LAMPS[i], 0]; [0, 1, 2].forEach((k) => $("v" + k).classList.toggle("main", k === i)); }
function frame(now) {
  requestAnimationFrame(frame);
  if (tour && now - since > 3000) { since = now; look([0, 1, 2, -1][(frame.n = (frame.n ?? -1) + 1) % 4]); }
  if (goal) { yaw += (goal[0] - yaw) * .07; pitch += (goal[1] - pitch) * .07; away += (goal[2] - away) * .07; }
  const r = Math.min(devicePixelRatio, 2), w = $("c").clientWidth * r | 0, h = $("c").clientHeight * r | 0;
  if ($("c").width !== w || $("c").height !== h) { $("c").width = w; $("c").height = h; }
  const s = Math.min(w, h) * (1.3 - .35 * away); gl.viewport(0, 0, w, h); gl.clearColor(0, 0, 0, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT); gl.enable(gl.DEPTH_TEST);
  const use = (p, buffer) => { gl.useProgram(p); gl.uniform2f(at(p, "turn"), yaw, pitch); gl.uniform2f(at(p, "fit"), s / w, s / h); gl.bindBuffer(gl.ARRAY_BUFFER, buffer);
    for (let k = 0; k < 2; k++) { gl.enableVertexAttribArray(k); gl.vertexAttribPointer(k, 3, gl.FLOAT, false, 24, k * 12); } };
  use(wall, walls); textures.forEach((t, i) => { gl.bindTexture(gl.TEXTURE_2D, t); gl.uniform1f(at(wall, "tone"), [.92, .74, .6][i]); gl.drawArrays(gl.TRIANGLES, i * 6, 6); });
  use(stone, box); gl.drawArrays(gl.TRIANGLES, 0, mesh.length / 6);
}
function stl() {                                               // the same faces, 8 cm across
  const n = mesh.length / 18, out = new DataView(new ArrayBuffer(84 + 50 * n)); out.setUint32(80, n, true);
  for (let t = 0; t < n; t++) for (let c = 0; c < 3; c++) { const i = (t * 3 + c) * 6; [mesh[i] + .5, .5 - mesh[i + 2], mesh[i + 1] + TALL / 2].forEach((q, k) => out.setFloat32(84 + t * 50 + 12 + c * 12 + k * 4, q * 80, true)); }
  return out.buffer;
}
let held = null;
$("c").onpointerdown = (e) => { tour = false; goal = null; held = [e.clientX, e.clientY, yaw, pitch]; $("c").setPointerCapture(e.pointerId); [0, 1, 2].forEach((k) => $("v" + k).classList.remove("main")); };
$("c").onpointermove = (e) => { if (!held) return; yaw = held[2] - (e.clientX - held[0]) / 160; pitch = Math.max(-.2, Math.min(Math.PI / 2, held[3] + (e.clientY - held[1]) / 160)); away = 1; };
$("c").onpointerup = $("c").onpointercancel = () => held = null;
[0, 1, 2].forEach((i) => $("v" + i).onclick = () => { tour = false; look(i); });
$("all").onclick = () => { tour = false; look(-1); };
$("save").onclick = () => { const a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([stl()], { type: "model/stl" })); a.download = words.join("-").toLowerCase() + ".stl"; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000); };
$("form").onsubmit = (e) => { e.preventDefault(); tour = false; carveIt(); look(-1); };
carveIt(); requestAnimationFrame(frame);
