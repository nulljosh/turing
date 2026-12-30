// draw.js
// A 160x90 animation: a round planet lit from the left with turning bands,
// a dark side, and a small moon orbiting it.
const W = 160, H = 90;
const cx = 80, cy = 45, R = 46;
const moonR = 5;
const moonOrbit = 72;
const palette = [
  [255, 0, 120],
  [0, 200, 255],
  [0, 120, 255],
  [255, 160, 0],
  [120, 255, 200],
  [255, 255, 0]
];

function draw(t, set) {
  // Fill the whole screen with a dark background.
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      set(x, y, 10, 18, 34);
    }
  }

  // Small moon goes around the planet.
  const moonAngle = t * 0.55;
  const mx = cx + Math.cos(moonAngle) * moonOrbit;
  const my = cy + Math.sin(moonAngle) * moonOrbit * 0.7;
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const d2 = (x - mx) * (x - mx) + (y - my) * (y - my);
      if (d2 <= moonR * moonR) {
        const l = 0.5 + 0.5 * Math.cos((x - mx) / moonR);
        set(x, y, 220, 235, 255);
      }
    }
  }

  // Round planet, lit from the left.
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const dx = x - cx, dy = y - cy;
      const d2 = dx * dx + dy * dy;
      if (d2 > R * R) continue;

      const angle = Math.atan2(dy, dx);
      // Coloured bands that turn over time.
      const band = ((Math.floor((angle + t * 0.35) / (Math.PI * 2) * 6)) % 6 + 6) % 6;
      let col = palette[band];

      // Light source on the left: left half is lit, right half is dark.
      const light = 0.5 + 0.5 * Math.cos(dx / R);
      let r = col[0] * light;
      let g = col[1] * light;
      let b = col[2] * light;

      set(x, y, r | 0, g | 0, b | 0);
    }
  }
}
