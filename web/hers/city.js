const W = 160, H = 90;
let bursts = [];
let nextBurst = 0;

function draw(t, set) {
  // Night sky gradient with a slow shimmer
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const shimmer = Math.sin(t * 0.6 + x * 0.05 + y * 0.12);
      const r = 8 + shimmer * 8 + (y / H) * 12;
      const g = 16 + Math.sin(t * 0.7 + x * 0.04 + y * 0.08) * 10;
      const b = 20 + Math.sin(t * 0.5 + x * 0.03 + y * 0.1) * 12;
      set(x, y, r, g, b);
    }
  }

  // City skyline
  const buildings = [
    { x: 0,  w: 40, h: 55 },
    { x: 42, w: 30, h: 70 },
    { x: 75, w: 45, h: 60 },
    { x: 120, w: 35, h: 80 },
    { x: 150, w: 10, h: 65 }
  ];

  for (const bd of buildings) {
    const by = H - bd.h;
    for (let x = bd.x; x < bd.x + bd.w; x++) {
      for (let y = by; y < H; y++) {
        const shade = 20 + (y - by) * 0.08;
        set(x, y, shade, shade + 4, shade + 18);
      }
    }

    // Lit windows that go on and off smoothly
    for (let wy = by + 6; wy < H - 3; wy++) {
      for (let wx = bd.x + 3; wx < bd.x + bd.w - 2; wx++) {
        const phase = t * (0.8 + (wx % 7) * 0.13) + (wy % 8) * 0.5;
        if (Math.sin(phase) > 0.25) {
          const bright = 180 + Math.sin(t * 3 + wx * 0.3 + wy * 0.2) * 40;
          set(wx, wy, bright, bright * 0.8, bright * 1.1);
        } else {
          set(wx, wy, 8, 8, 14);
        }
      }
    }
  }

  // Fireworks bursting above the skyline
  if (t >= nextBurst) {
    nextBurst = t + 2.5 + Math.random() * 3;
    const cx = Math.random() * W;
    const cy = 8 + Math.random() * 38;
    bursts.push({
      x: cx,
      y: cy,
      start: t,
      life: 3 + Math.random() * 2,
      color: [
        (Math.random() * 160 + 20) | 0,
        (Math.random() * 160 + 40) | 0,
        (Math.random() * 160 + 80) | 0
      ]
    });
    if (bursts.length > 12) bursts.shift();
  }

  for (let i = bursts.length - 1; i >= 0; i--) {
    const b = bursts[i];
    const age = t - b.start;
    if (age >= b.life) { bursts.splice(i, 1); continue; }

    const fade = 1 - age / b.life;
    const radius = 4 + age * 16;
    for (let dx = -radius; dx <= radius; dx++) {
      for (let dy = -radius; dy <= radius; dy++) {
        const d2 = dx * dx + dy * dy;
        if (d2 > radius * radius) continue;
        const fade2 = fade * fade * (1 - d2 / (radius * radius));
        const x = b.x + dx * fade2 * 0.5;
        const y = b.y + dy * fade2 * 0.5;
        if (x < 0 || x >= W || y < 0 || y >= H) continue;
        const j = Math.abs(Math.sin(x * 0.13 + y * 0.09 + age * 2.1));
        const intensity = fade2 * (j > 0.3 ? 1 : 0.35);
        set(x | 0, y | 0,
          b.color[0] * intensity,
          b.color[1] * intensity,
          b.color[2] * intensity);
      }
    }
  }
}
