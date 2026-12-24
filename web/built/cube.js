#!/usr/bin/env node
'use strict';
// A Rubik's cube that scrambles itself and solves itself, rendered in 3D
// in the terminal with 24-bit colour half blocks. No packages.
//
// Simple renderer: each of the 26 cubies is at most 6 flat-shaded quads,
// filled into one 160x90 pixel array with a depth buffer. Sticker faces are
// drawn in colour, plain faces in near-black plastic, and the small gaps
// between cubies show the black background as borders. One
// process.stdout.write per frame on a 50 ms timer.

const W = 160, H = 90;              // pixels
const COLS = 160, ROWS = 45;        // terminal cells (one pixel wide, two tall)

// ---------------------------------------------------------------- terminal
function hideCursor() { process.stdout.write('\x1b[?25l'); }
function showCursor() { process.stdout.write('\x1b[?25h'); }
function clearScreen() { process.stdout.write('\x1b[2J\x1b[H'); }

// ---------------------------------------------------------------- vectors
function vadd(a, b) { return [a[0] + b[0], a[1] + b[1], a[2] + b[2]]; }
function vsub(a, b) { return [a[0] - b[0], a[1] - b[1], a[2] - b[2]]; }
function vscale(a, s) { return [a[0] * s, a[1] * s, a[2] * s]; }
function vdot(a, b) { return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]; }
function vcross(a, b) {
  return [a[1] * b[2] - a[2] * b[1],
          a[2] * b[0] - a[0] * b[2],
          a[0] * b[1] - a[1] * b[0]];
}
function vnorm(a) {
  const l = Math.hypot(a[0], a[1], a[2]) || 1;
  return [a[0] / l, a[1] / l, a[2] / l];
}

// ---------------------------------------------------------------- matrices
function identity3() { return [[1, 0, 0], [0, 1, 0], [0, 0, 1]]; }
function matApply(m, v) {
  return [m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
          m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
          m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2]];
}
function matMul(a, b) {
  const r = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  for (let i = 0; i < 3; i++)
    for (let j = 0; j < 3; j++)
      r[i][j] = a[i][0] * b[0][j] + a[i][1] * b[1][j] + a[i][2] * b[2][j];
  return r;
}
function rotMat(k, t) {
  const c = Math.cos(t), s = Math.sin(t), C = 1 - c;
  const [x, y, z] = k;
  return [[c + x * x * C, x * y * C - z * s, x * z * C + y * s],
          [y * x * C + z * s, c + y * y * C, y * z * C - x * s],
          [z * x * C - y * s, z * y * C + x * s, c + z * z * C]];
}

// ---------------------------------------------------------------- colours
const PLASTIC = [0.05, 0.05, 0.06];
const STICKER = {
  U: [245 / 255, 245 / 255, 245 / 255],   // white
  D: [255 / 255, 213 / 255, 0],           // yellow
  F: [200 / 255, 20 / 255, 30 / 255],     // red
  B: [255 / 255, 110 / 255, 0],           // orange
  R: [0, 160 / 255, 70 / 255],            // green
  L: [0, 80 / 255, 200 / 255],            // blue
};
const BG = [0, 0, 0];

// ---------------------------------------------------------------- cubies
const CUBIE_SIZE = 1.0;
const GAP = 1.06;   // grid spacing, so cubie edges leave black borders

const cubies = [];
for (let x = -1; x <= 1; x++)
  for (let y = -1; y <= 1; y++)
    for (let z = -1; z <= 1; z++) {
      if (x === 0 && y === 0 && z === 0) continue;
      const stickers = {};
      if (x === 1) stickers.R = 'R';
      if (x === -1) stickers.L = 'L';
      if (y === 1) stickers.U = 'U';
      if (y === -1) stickers.D = 'D';
      if (z === 1) stickers.F = 'F';
      if (z === -1) stickers.B = 'B';
      cubies.push({ pos: [x, y, z], ori: identity3(), stickers });
    }

// Face moves: axis, layer coordinate, angle sign for clockwise.
const MOVES = {
  U: { axis: [0, 1, 0], layer: 1, sign: -1 },
  D: { axis: [0, 1, 0], layer: -1, sign: 1 },
  R: { axis: [1, 0, 0], layer: 1, sign: -1 },
  L: { axis: [1, 0, 0], layer: -1, sign: 1 },
  F: { axis: [0, 0, 1], layer: 1, sign: -1 },
  B: { axis: [0, 0, 1], layer: -1, sign: 1 },
};

function applyMove(face, dir) {
  const m = MOVES[face];
  const R = rotMat(m.axis, dir * m.sign * Math.PI / 2);
  for (const c of cubies) {
    if (c.pos[0] * m.axis[0] + c.pos[1] * m.axis[1] + c.pos[2] * m.axis[2] === m.layer) {
      c.pos = matApply(R, c.pos).map(Math.round);
      c.ori = matMul(R, c.ori);
    }
  }
}

// ---------------------------------------------------------------- geometry
// Each cubie is at most 6 quads: one per face, coloured with its sticker
// colour if it has one there, otherwise near-black plastic.
const FACE_DIRS = {
  R: [1, 0, 0], L: [-1, 0, 0], U: [0, 1, 0],
  D: [0, -1, 0], F: [0, 0, 1], B: [0, 0, -1],
};

function buildCubie(c) {
  const h = CUBIE_SIZE / 2;
  c.quads = [];
  for (const key in FACE_DIRS) {
    const d = FACE_DIRS[key];
    // Two tangent axes spanning the face.
    let t1, t2;
    if (d[1] !== 0) { t1 = [1, 0, 0]; t2 = [0, 0, d[1] > 0 ? 1 : -1]; }
    else if (d[0] !== 0) { t2 = [0, 1, 0]; t1 = [0, 0, d[0] > 0 ? 1 : -1]; }
    else { t1 = [1, 0, 0]; t2 = [0, d[2] > 0 ? 1 : -1, 0]; }
    const c0 = vscale(d, h);
    const quad = (half, lift) => {
      const base = vadd(c0, vscale(d, lift));
      return [
        vadd(base, vadd(vscale(t1, -half), vscale(t2, -half))),
        vadd(base, vadd(vscale(t1, half), vscale(t2, -half))),
        vadd(base, vadd(vscale(t1, half), vscale(t2, half))),
        vadd(base, vadd(vscale(t1, -half), vscale(t2, half))),
      ];
    };
    // Black base quad, then the sticker quad lifted slightly above it so
    // shared edges never leave gaps and the black shows as a border.
    c.quads.push({ p: quad(h, 0), n: d, col: PLASTIC });
    if (c.stickers[key]) {
      c.quads.push({ p: quad(h * 0.86, 0.006), n: d, col: STICKER[c.stickers[key]] });
    }
  }
}
for (const c of cubies) buildCubie(c);

// ---------------------------------------------------------------- rasterizer
const zbuf = new Float64Array(W * H);
const fbuf = new Float64Array(W * H * 3);

function clearBuffers() {
  zbuf.fill(1e30);
  for (let i = 0; i < W * H; i++) {
    fbuf[i * 3] = BG[0]; fbuf[i * 3 + 1] = BG[1]; fbuf[i * 3 + 2] = BG[2];
  }
}

// Camera at eye looking at the origin.
const EYE = [3.2, 2.6, 9.0];
const FOCAL = 140;   // cube is about 75 pixels tall in the middle
const CAM = (() => {
  const fwd = vnorm(vscale(EYE, -1));
  const right = vnorm(vcross([0, 1, 0], fwd));
  const up = vnorm(vcross(fwd, right));
  return { eye: EYE, fwd, right, up };
})();

function project(p) {
  const d = vsub(p, CAM.eye);
  const z = vdot(d, CAM.fwd);
  if (z <= 0.01) return null;
  const x = vdot(d, CAM.right) * FOCAL / z;
  const y = -vdot(d, CAM.up) * FOCAL / z;
  return [W / 2 + x, H / 2 + y, z];
}

// Fill one triangle with a flat colour, honouring the depth buffer.
function tri(a, b, c, col) {
  const minX = Math.max(0, Math.floor(Math.min(a[0], b[0], c[0])));
  const maxX = Math.min(W - 1, Math.ceil(Math.max(a[0], b[0], c[0])));
  const minY = Math.max(0, Math.floor(Math.min(a[1], b[1], c[1])));
  const maxY = Math.min(H - 1, Math.ceil(Math.max(a[1], b[1], c[1])));
  if (minX > maxX || minY > maxY) return;
  const area = (b[0] - a[0]) * (c[1] - a[1]) - (c[0] - a[0]) * (b[1] - a[1]);
  if (area === 0) return;
  const r = Math.round(col[0] * 255), g = Math.round(col[1] * 255), bl = Math.round(col[2] * 255);
  for (let py = minY; py <= maxY; py++) {
    for (let px = minX; px <= maxX; px++) {
      const x = px + 0.5, y = py + 0.5;
      let w0 = ((b[0] - x) * (c[1] - y) - (c[0] - x) * (b[1] - y)) / area;
      let w1 = ((c[0] - x) * (a[1] - y) - (a[0] - x) * (c[1] - y)) / area;
      let w2 = 1 - w0 - w1;
      if (w0 < -0.01 || w1 < -0.01 || w2 < -0.01) continue;
      const z = a[2] * w0 + b[2] * w1 + c[2] * w2;
      const idx = py * W + px;
      if (z < zbuf[idx]) {
        zbuf[idx] = z;
        const o = idx * 3;
        fbuf[o] = r / 255; fbuf[o + 1] = g / 255; fbuf[o + 2] = bl / 255;
      }
    }
  }
}

function rasterQuad(p, n, col) {
  // Backface culling: skip faces pointing away from the camera.
  const view = vsub(p[0], CAM.eye);
  if (vdot(view, n) >= 0) return;
  const q = [project(p[0]), project(p[1]), project(p[2]), project(p[3])];
  if (q[0] === null || q[1] === null || q[2] === null || q[3] === null) return;
  // Fixed shading: top face full brightness, front 85 percent, side 65.
  const lit = n[1] > 0.5 ? 1.0 : n[1] < -0.5 ? 0.65 : n[2] > 0.5 ? 0.85 : 0.65;
  const sc = [Math.min(1, col[0] * lit), Math.min(1, col[1] * lit), Math.min(1, col[2] * lit)];
  tri(q[0], q[1], q[2], sc);
  tri(q[0], q[2], q[3], sc);
}

// ---------------------------------------------------------------- scene
// World transform of a cubie: layer rotation first, then whole-cube spin.
function cubieWorld(c, spin, layerRot) {
  let centre = vscale(c.pos, CUBIE_SIZE * GAP);
  let m = c.ori;
  if (layerRot) {
    const R = rotMat(layerRot.axis, layerRot.angle);
    centre = matApply(R, centre);
    m = matMul(R, m);
  }
  const Ry = rotMat([0, 1, 0], spin[0]);
  const Rx = rotMat([1, 0, 0], spin[1]);
  centre = matApply(Rx, matApply(Ry, centre));
  m = matMul(Rx, matMul(Ry, m));
  return { centre, m };
}

function renderFrame(spin, layerRot) {
  clearBuffers();
  for (const c of cubies) {
    const inLayer = layerRot &&
      c.pos[0] * layerRot.axis[0] + c.pos[1] * layerRot.axis[1] + c.pos[2] * layerRot.axis[2] === layerRot.layer;
    const { centre, m } = cubieWorld(c, spin, inLayer ? layerRot : null);
    for (const q of c.quads) {
      const wp = q.p.map(pt => vadd(matApply(m, pt), centre));
      const wn = matApply(m, q.n);
      rasterQuad(wp, wn, q.col);
    }
  }
  return frameToString();
}

// ---------------------------------------------------------------- output
function frameToString() {
  const parts = ['\x1b[H'];
  for (let cy = 0; cy < ROWS; cy++) {
    for (let cx = 0; cx < COLS; cx++) {
      const top = (cy * 2) * W + cx;
      const bot = (cy * 2 + 1) * W + cx;
      const rgb = (i) => {
        const r = Math.round(Math.max(0, Math.min(1, fbuf[i * 3])) * 255);
        const g = Math.round(Math.max(0, Math.min(1, fbuf[i * 3 + 1])) * 255);
        const b = Math.round(Math.max(0, Math.min(1, fbuf[i * 3 + 2])) * 255);
        return r + ';' + g + ';' + b;
      };
      parts.push('\x1b[38;2;' + rgb(top) + ';48;2;' + rgb(bot) + 'm\u2580');
    }
    parts.push('\x1b[0m\n');
  }
  return parts.join('');
}

// ---------------------------------------------------------------- timeline
const durationSec = parseFloat(process.argv[2]) || 20;
const FRAME_MS = 50;

// Build the script: 12 random face turns, then their inverses.
const FACES = ['U', 'D', 'R', 'L', 'F', 'B'];
const scramble = [];
let last = '';
for (let i = 0; i < 12; i++) {
  let f;
  do { f = FACES[Math.floor(Math.random() * 6)]; } while (f === last);
  last = f;
  scramble.push(f);
}

// Timed plan in seconds from start: {face, dir, start, end}.
const plan = [];
let t = 0.3;
const scrambleDur = 4 / scramble.length;
for (const f of scramble) {
  plan.push({ face: f, dir: 1, start: t, end: t + scrambleDur });
  t += scrambleDur;
}
t += 0.5;
const solveDur = 5 / scramble.length;
for (let i = scramble.length - 1; i >= 0; i--) {
  plan.push({ face: scramble[i], dir: -1, start: t, end: t + solveDur });
  t += solveDur;
}

function easeInOut(t) { return t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2; }

// Solved when every sticker faces the face of its own colour.
function isSolved() {
  for (const c of cubies) {
    for (const key in c.stickers) {
      const d = matApply(c.ori, FACE_DIRS[key]);
      const face = d[0] === 1 ? 'R' : d[0] === -1 ? 'L' : d[1] === 1 ? 'U'
                 : d[1] === -1 ? 'D' : d[2] === 1 ? 'F' : 'B';
      if (c.stickers[key] !== face) return false;
    }
  }
  return true;
}

// ---------------------------------------------------------------- main
hideCursor();
clearScreen();
process.on('SIGINT', () => { process.stdout.write('\x1b[0m\x1b[?25h'); process.exit(0); });

const t0 = Date.now();
let commitIdx = 0;          // moves fully applied to the cube state
let spinYaw = 0.6;

function tick() {
  const elapsed = (Date.now() - t0) / 1000;
  if (elapsed >= durationSec) {
    process.stdout.write('\x1b[0m\x1b[?25h');
    process.exit(0);
  }

  // Commit any moves whose time has fully passed.
  while (commitIdx < plan.length && elapsed >= plan[commitIdx].end) {
    applyMove(plan[commitIdx].face, plan[commitIdx].dir);
    commitIdx++;
    if (commitIdx === plan.length && !isSolved()) process.exit(1);
  }

  // Currently animating move, if any.
  let layerRot = null;
  const mv = plan[commitIdx];
  if (mv && elapsed >= mv.start) {
    const m = MOVES[mv.face];
    const t = Math.min(1, (elapsed - mv.start) / (mv.end - mv.start));
    layerRot = {
      axis: m.axis,
      layer: m.layer,
      angle: easeInOut(t) * mv.dir * m.sign * Math.PI / 2,
    };
  }

  const solved = commitIdx >= plan.length;
  spinYaw += solved ? 0.055 : 0.028;
  const spinPitch = 0.42 + Math.sin(elapsed * 0.7) * 0.10;

  const frame = renderFrame([spinYaw, spinPitch], layerRot);
  process.stdout.write(frame);   // exactly one write per frame
}

setInterval(tick, FRAME_MS);
