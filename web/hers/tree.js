// draw.js — a night tree animation for a 160x90 screen.
// One function: function draw(t, set). t is seconds; set colours one pixel.
// The tree grows branch by branch over 8 seconds, then leaves appear at the tips.
// Under a night sky with twinkling stars.

const W = 160, H = 90;

// State kept between frames (variables outside draw).
let stars = [];
let branches = [];
let leaves = [];
let ground = [];

// Build the scene once, before draw is called.
(function buildScene() {
  // Twinkling stars: x, y, radius, phase, colour.
  for (let i = 0; i < 70; i++) {
    stars.push({
      x: Math.floor(Math.random() * W),
      y: Math.floor(Math.random() * H * 0.72),
      r: Math.random() < 0.7 ? 1 : 2,
      phase: Math.random() * Math.PI * 2,
      c: [Math.random() * 255 | 0, Math.random() * 255 | 0, Math.random() * 255 | 0]
    });
  }

  // Tree branches: start, end, delay (seconds), width, colour.
  branches.push({
    s: [80, 84], e: [80, 20], delay: 0.00, width: 5, c: [120, 80, 40]
  });
  branches.push({
    s: [80, 60], e: [45, 20], delay: 0.05, width: 4, c: [100, 120, 60]
  });
  branches.push({
    s: [80, 60], e: [115, 20], delay: 0.08, width: 4, c: [100, 120, 60]
  });
  branches.push({
    s: [55, 45], e: [25, 10], delay: 0.12, width: 3, c: [120, 140, 70]
  });
  branches.push({
    s: [105, 45], e: [135, 10], delay: 0.15, width: 3, c: [120, 140, 70]
  });
  branches.push({
    s: [65, 70], e: [35, 55], delay: 0.20, width: 3, c: [100, 110, 50]
  });
  branches.push({
    s: [95, 70], e: [125, 55], delay: 0.22, width: 3, c: [100, 110, 50]
  });
  branches.push({
    s: [70, 55], e: [40, 35], delay: 0.28, width: 2, c: [110, 130, 60]
  });
  branches.push({
    s: [90, 55], e: [120, 35], delay: 0.30, width: 2, c: [110, 130, 60]
  });
  branches.push({
    s: [45, 30], e: [15, 15], delay: 0.35, width: 2, c: [120, 140, 70]
  });
  branches.push({
    s: [115, 30], e: [145, 15], delay: 0.38, width: 2, c: [120, 140, 70]
  });

  // Leaves at branch tips: x, y, delay, colour.
  leaves.push({ x: 80, y: 20, delay: 0.55, c: [60, 160, 60] });
  leaves.push({ x: 45, y: 20, delay: 0.62, c: [220, 190, 60] });
  leaves.push({ x: 115, y: 20, delay: 0.65, c: [230, 120, 50] });
  leaves.push({ x: 25, y: 10, delay: 0.70, c: [180, 40, 60] });
  leaves.push({ x: 135, y: 10, delay: 0.72, c: [60, 160, 60] });
  leaves.push({ x: 35, y: 55, delay: 0.78, c: [120, 140, 70] });
  leaves.push({ x: 125, y: 55, delay: 0.80, c: [220, 190, 60] });
  leaves.push({ x: 40, y: 35, delay: 0.85, c: [180, 40, 60] });
  leaves.push({ x: 120, y: 35, delay: 0.87, c: [60, 160, 60] });
  leaves.push({ x: 15, y: 15, delay: 0.90, c: [230, 120, 50] });
  leaves.push({ x: 145, y: 15, delay: 0.92, c: [60, 160, 60] });

  // Ground strip.
  for (let y = 82; y < H; y++) {
    ground.push({ y, c: [30, 45, 20] });
  }
})();

function draw(t, set) {
  // ---- Night sky, filled across the whole screen ----
  for (let y = 0; y < H; y++) {
    const k = y / (H - 1);
    const r = Math.round(8 + k * 10);
    const g = Math.round(14 + k * 12);
    const b = Math.round(30 + k * 18);
    for (let x = 0; x < W; x++) set(x, y, r, g, b);
  }

  // ---- Twinkling stars ----
  for (const s of stars) {
    const tw = 0.55 + 0.45 * Math.sin(t * 1.7 + s.phase);
    const x = s.x, y = s.y, c = s.c;
    if (tw <= 0) continue;
    const rr = s.r;
    for (let dy = -rr; dy <= rr; dy++) {
      for (let dx = -rr; dx <= rr; dx++) {
        const d = dx * dx + dy * dy;
        if (d > rr * rr) continue;
        const a = tw * (1 - d / (rr * rr + 1));
        if (a <= 0) continue;
        set(x + dx, y + dy, c[0] * a, c[1] * a, c[2] * a);
      }
    }
  }

  // ---- Ground ----
  for (const p of ground) {
    for (let x = 0; x < W; x++) set(x, p.y, p.c[0], p.c[1], p.c[2]);
  }

  // ---- Tree grows branch by branch ----
  for (const br of branches) {
    const p = Math.max(0, Math.min(1, (t - br.delay) / 8));
    const x0 = br.s[0], y0 = br.s[1], x1 = br.e[0], y1 = br.e[1];
    const dx = x1 - x0, dy = y1 - y0;
    const len = Math.hypot(dx, dy) || 1;
    const w = Math.max(1, Math.round(br.width * p));
    for (let i = 0; i <= 200; i++) {
      const f = i / 200;
      if (f > p) break;
      const x = Math.round(x0 + dx * f), y = Math.round(y0 + dy * f);
      for (let ox = -w; ox <= w; ox++) {
        for (let oy = -w; oy <= w; oy++) {
          const d = ox * ox + oy * oy;
          if (d > w * w) continue;
          set(x + ox, y + oy, br.c[0], br.c[1], br.c[2]);
        }
      }
    }
  }

  // ---- Leaves appear at the tips ----
  for (const l of leaves) {
    if (t < l.delay) continue;
    const x = l.x, y = l.y, c = l.c;
    for (let dy = -3; dy <= 3; dy++) {
      for (let dx = -3; dx <= 3; dx++) {
        const d = dx * dx + dy * dy;
        if (d > 9) continue;
        set(x + dx, y + dy, c[0], c[1], c[2]);
      }
    }
  }
}
