// Three four-letter words from one set of four blocks. Block k casts letter k of each word: front(x,y) from one lamp, side(z,y)
// from the second, top(x,z) from the third. A voxel is kept where all three need it. The blocks stand on a diagonal, so no lamp
// sees one behind another. Not every trio of letters can be cast exactly. Each lamp's letter may be drawn lighter or heavier,
// but only as heavy as leaves daylight in every blank square of it, so it still reads.
const FONT = "A:01110,10001,10001,11111,10001,10001,10001 B:11110,10001,10001,11110,10001,10001,11110 C:01111,10000,10000,10000,10000,10000,01111 D:11100,10010,10001,10001,10001,10010,11100 E:11111,10000,10000,11110,10000,10000,11111 F:11111,10000,10000,11110,10000,10000,10000 G:01111,10000,10000,10011,10001,10001,01111 H:10001,10001,10001,11111,10001,10001,10001 I:11111,00100,00100,00100,00100,00100,11111 J:00111,00010,00010,00010,00010,10010,01100 K:10001,10010,10100,11000,10100,10010,10001 L:10000,10000,10000,10000,10000,10000,11111 M:10001,11011,10101,10101,10001,10001,10001 N:10001,11001,10101,10101,10101,10011,10001 O:01110,10001,10001,10001,10001,10001,01110 P:11110,10001,10001,11110,10000,10000,10000 Q:01110,10001,10001,10001,10101,10010,01101 R:11110,10001,10001,11110,10100,10010,10001 S:01111,10000,10000,01110,00001,00001,11110 T:11111,00100,00100,00100,00100,00100,00100 U:10001,10001,10001,10001,10001,10001,01110 V:10001,10001,10001,10001,10001,01010,00100 W:10001,10001,10001,10101,10101,11011,10001 X:10001,10001,01010,00100,01010,10001,10001 Y:10001,10001,01010,00100,00100,00100,00100 Z:11111,00001,00010,00100,01000,10000,11111".split(" ").reduce((o, s) => (o[s[0]] = s.slice(2).split(","), o), {});
const S = 20, PITCH = 22, H = S, WIDE = 3 * PITCH + S;
// a picture is S rows of S bits
function letter(c, bx, by) {                                  // the letter, its strokes fattened by bx cells across and by cells down
  const p = new Int32Array(S);
  for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) if (FONT[c][y * 7 / S | 0][x * 5 / S | 0] === "1")
    for (let j = -by; j <= by; j++) for (let i = -bx; i <= bx; i++) if (x + i >= 0 && x + i < S && y + j >= 0 && y + j < S) p[y + j] |= 1 << (x + i);
  return p;
}
const daylight = (c, p) => FONT[c].every((line, r) => [...line].every((q, k) => q === "1" || p.some((row, y) => (y * 7 / S | 0) === r && [0, 1, 2, 3].some((i) => !(row >> (k * S / 5 + i) & 1)))));
const known = {}, weights = (c) => known[c] ??= [0, 1, 2, 3].flatMap((bx) => [0, 1, 2].map((by) => [bx + by, letter(c, bx, by)])).filter(([, p]) => daylight(c, p)).sort((a, b) => a[0] - b[0]).map(([, p]) => p);
const turned = (p) => p.slice().reverse();                    // the top lamp reads its rows the other way up
const count = (p) => p.reduce((n, v) => { for (; v; v &= v - 1) n++; return n; }, 0);
function cast(f, s, t) {                                      // the three shadows the biggest solid inside these pictures throws
  const a = new Int32Array(S), b = new Int32Array(S), c = new Int32Array(S);
  for (let y = 0; y < S; y++) for (let z = 0; z < S; z++) if (s[y] >> z & 1) { const both = f[y] & t[z]; if (both) { a[y] |= both; b[y] |= 1 << z; c[z] |= both; } }
  return [a, b, c];
}
function solid(f, s, t) {
  const v = new Uint8Array(S * S * S);
  for (let z = 0; z < S; z++) for (let y = 0; y < S; y++) if (s[y] >> z & 1) for (let x = 0; x < S; x++) v[(z * S + y) * S + x] = f[y] & t[z] & 1 << x ? 1 : 0;
  return v;
}
function lump(v) {                                            // the biggest piece (voxels touching by a face). Crumbs fall away
  const seen = new Uint8Array(v.length), walk = new Int32Array(v.length), out = new Uint8Array(v.length); let most = 0;
  for (let s = 0; s < v.length; s++) { if (!v[s] || seen[s]) continue; let head = 0, tail = 0; walk[tail++] = s; seen[s] = 1;
    const step = (j) => { if (v[j] && !seen[j]) { seen[j] = 1; walk[tail++] = j; } };
    while (head < tail) { const i = walk[head++], x = i % S, y = (i / S | 0) % S;
      if (x < S - 1) step(i + 1); if (x > 0) step(i - 1); if (y < S - 1) step(i + S); if (y > 0) step(i - S); if (i < v.length - S * S) step(i + S * S); if (i >= S * S) step(i - S * S); }
    if (tail > most) { most = tail; out.fill(0); for (let k = 0; k < tail; k++) out[walk[k]] = 1; } }
  return out;
}
function shadows(v) {
  const a = new Int32Array(S), b = new Int32Array(S), c = new Int32Array(S);
  for (let z = 0; z < S; z++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) if (v[(z * S + y) * S + x]) { a[y] |= 1 << x; b[y] |= 1 << z; c[z] |= 1 << x; }
  return [a, b, c];
}
function block(a, b, c) {                                     // the lightest weights that cast all three exactly, else the closest
  const A = weights(a), B = weights(b), C = weights(c).map(turned); let best = { kept: -1 };
  for (let sum = 0; sum < A.length + B.length + C.length - 2; sum++) for (let i = 0; i < A.length; i++) for (let j = 0; j < B.length; j++) {
    const k = sum - i - j; if (k < 0 || k >= C.length) continue;
    const want = [A[i], B[j], C[k]], most = (seen) => Math.min(...seen.map((p, n) => count(p) / count(want[n])));
    if (most(cast(...want)) <= best.kept) continue;            // dropping crumbs can only lose ground
    const v = lump(solid(...want)), kept = most(shadows(v));
    if (kept > best.kept) best = { v, kept };
    if (kept === 1) return best;
  }
  return best;
}
function solve(words) {                                       // which word goes to which lamp is free: take the choice that keeps the most
  let top = { kept: -1 };
  for (const order of [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]]) {
    const blocks = [0, 1, 2, 3].map((k) => block(...order.map((i) => words[i][k]))), kept = Math.min(...blocks.map((b) => b.kept));
    if (kept > top.kept) top = { blocks, order, kept };
    if (kept === 1) break;
  }
  const v = new Uint8Array(WIDE * H * WIDE);                   // index (z * H + y) * WIDE + x: block k sits k steps along x and along z
  top.blocks.forEach((b, k) => { for (let z = 0; z < S; z++) for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) v[((z + k * PITCH) * H + y) * WIDE + x + k * PITCH] = b.v[(z * S + y) * S + x]; });
  return { v, order: top.order, kept: top.kept };
}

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
