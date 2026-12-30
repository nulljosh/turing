// draw.js — a 160x90 star-rush animation.
// draw(t, set) paints the screen from the centre outward: stars start near the middle,
// rush outwards, grow and brighten as they go.
const W = 160, H = 90;
const cx = W / 2, cy = H / 2;

let stars = [];
let lastSpawn = 0;
let lastT = 0;

function draw(t, set) {
  const dt = Math.max(0.01, t - lastT);
  lastT = t;

  // Spawn new stars near the middle, one after another.
  while (t - lastSpawn >= 0.08) {
    const angle = Math.random() * Math.PI * 2;
    const speed = 2 + Math.random() * 8;
    const size = 0.8 + Math.random() * 2.5;
    const bright = 0.4 + Math.random() * 0.6;
    const colors = [
      [255, 200, 255], [255, 120, 255], [255, 255, 200],
      [255, 0, 255], [255, 160, 0], [255, 0, 255]
    ];
    stars.push({
      x: cx + Math.cos(angle) * 2,
      y: cy + Math.sin(angle) * 2,
      vx: Math.cos(angle) * speed,
      vy: Math.sin(angle) * speed,
      age: 0,
      size: size,
      bright: bright,
      color: colors[(Math.random() * colors.length) | 0]
    });
    lastSpawn = t;
  }

  // Move and draw each star.
  for (let i = stars.length - 1; i >= 0; i--) {
    const s = stars[i];
    s.x += s.vx * dt;
    s.y += s.vy * dt;
    s.age += dt;

    if (s.x < -60 || s.x > W + 60 || s.y < -60 || s.y > H + 60 || s.age > 6) {
      stars.splice(i, 1);
      continue;
    }

    const grow = Math.min(1, s.age / 2);
    const bright = Math.min(1, s.bright + 0.08 * grow);
    const r = Math.max(0.5, s.size * (0.6 + grow * 1.8));
    const c = s.color;

    // Glow around the star, then the bright core.
    for (let dy = -r; dy <= r; dy++) {
      for (let dx = -r; dx <= r; dx++) {
        const d2 = dx * dx + dy * dy;
        if (d2 > r * r) continue;
        const a = 1 - d2 / (r * r * 1.8);
        const rr = c[0] * bright * (0.3 + a * 0.7);
        const gg = c[1] * bright * (0.3 + a * 0.7);
        const bb = c[2] * bright * (0.3 + a * 0.7);
        set(
          Math.round(s.x + dx),
          Math.round(s.y + dy),
          Math.min(255, Math.round(rr)),
          Math.min(255, Math.round(gg)),
          Math.min(255, Math.round(bb))
        );
      }
    }
  }
}
