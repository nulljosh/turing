// City skyline at night with lit windows and fireworks bursting above it.
const W = 160, H = 90;
let buildings = [];
let windows = [];
let fireworks = [];
let nextBurst = 0;
let lastT = 0;

function rand() {
  lastT = (lastT * 1664535359 + 1013904223) >>> 0;
  return lastT / 4294967296;
}

function spawnBurst() {
  const x = Math.floor(rand() * W);
  const y = 8 + Math.floor(rand() * 42);
  const life = 1.4 + rand() * 1.8;
  const colors = [
    [255, 60, 60], [255, 180, 60], [255, 220, 80],
    [80, 180, 255], [60, 220, 180], [255, 120, 255]
  ];
  fireworks.push({
    x, y,
    vx: (rand() - 0.5) * 12,
    vy: (rand() - 0.5) * 12,
    life,
    color: colors[Math.floor(rand() * colors.length)],
    size: 1 + Math.floor(rand() * 3),
    start: 0
  });
}

function draw(t, set) {
  // Sky is black before every frame; the skyline and fireworks paint over it.
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      set(x, y, 0, 0, 0);
    }
  }

  // City skyline: dark blue-purple buildings with lit windows.
  for (const b of buildings) {
    const bx = b.x, by = H - b.h;
    for (let y = by; y < H; y++) {
      for (let x = bx; x < bx + b.w; x++) {
        set(x, y, b.c[0], b.c[1], b.c[2]);
      }
    }
  }

  // Windows: each window has a phase and rate; it goes on and off with time.
  for (const w of windows) {
    const flicker = Math.sin(t * w.rate + w.phase);
    const on = flicker > 0.55;
    if (!on) continue;
    const x = w.x, y = w.y, ww = w.w, wh = w.h;
    const col = w.col;
    for (let yy = y; yy < y + wh; yy++) {
      for (let xx = x; xx < x + ww; xx++) {
        set(xx, yy, col[0], col[1], col[2]);
      }
    }
  }

  // Fireworks burst above the skyline. They fade out before reaching the edge,
  // so no pixel is ever drawn outside the 160x90 screen.
  if (t >= nextBurst) {
    spawnBurst();
    nextBurst += 1.15 + rand() * 0.9;
  }

  for (let i = fireworks.length - 1; i >= 0; i--) {
    const f = fireworks[i];
    const age = t - f.start;
    if (age < 0 || age > f.life) {
      fireworks.splice(i, 1);
      continue;
    }
    const fade = 1 - age / f.life;
    const px = f.x + f.vx * age;
    const py = f.y + f.vy * age;
    const s = f.size * (1 - age / f.life * 0.5);
    const c = f.color;
    // Edge fade: stop drawing once the burst nears the screen border.
    const edge = Math.min(1, Math.min((W - px) / 24, (px) / 24, (H - py) / 24, (py) / 24));
    if (edge <= 0) { fireworks.splice(i, 1); continue; }
    const a = Math.max(0, fade * edge);
    for (let dx = -s; dx <= s; dx++) {
      for (let dy = -s; dy <= s; dy++) {
        const d = Math.sqrt(dx * dx + dy * dy);
        if (d > s * 1.6) continue;
        set(Math.floor(px + dx), Math.floor(py + dy),
            c[0] * a, c[1] * a, c[2] * a);
      }
    }
  }

  // A few stars in the black sky.
  for (let i = 0; i < 40; i++) {
    const sx = (i * 79 + 13) % W;
    const sy = (i * 37 + 5) % 60;
    const tw = 0.5 + 0.5 * Math.sin(t * 1.3 + i);
    set(sx, sy, 200 * tw, 220 * tw, 255 * tw);
  }
}

// Build the city once, outside draw, so values stay between frames.
(function init() {
  const cols = [
    [255, 120, 60], [255, 200, 100], [255, 240, 180],
    [120, 200, 255], [160, 220, 120], [255, 160, 255]
  ];
  // Buildings first, then windows drawn from them.
  buildings = [
    { x: 0, w: 34, h: 30, c: [30, 40, 80] },
    { x: 36, w: 22, h: 42, c: [20, 30, 70] },
    { x: 60, w: 40, h: 26, c: [35, 45, 90] },
    { x: 102, w: 28, h: 38, c: [25, 35, 75] },
    { x: 134, w: 26, h: 30, c: [40, 50, 95] }
  ];
  for (let i = 0; i < 360; i++) {
    const b = buildings[Math.floor(rand() * buildings.length)];
    const x = b.x + 4 + Math.floor(rand() * Math.max(1, b.w - 8));
    const y = H - b.h + 4 + Math.floor(rand() * Math.max(1, b.h - 8));
    windows.push({
      x, y, w: 2 + Math.floor(rand() * 3), h: 2 + Math.floor(rand() * 3),
      phase: rand() * Math.PI * 2,
      rate: 0.8 + rand() * 2.2,
      col: cols[Math.floor(rand() * cols.length)]
    });
  }
  nextBurst = 0.4;
})();
