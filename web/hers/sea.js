// draw.js — a 160x90 sunset over the sea, drawn with set(x, y, r, g, b).
// One function: draw(t, set). t is seconds. No require, canvas, or console.
const W = 160, H = 90;
const horizon = 62;
const sunX = 100, sunY = 38, sunR = 22;

function draw(t, set) {
  // Start every frame black.
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      set(x, y, 0, 0, 0);
    }
  }

  // Sky: purple at the top, orange near the horizon.
  for (let y = 0; y < horizon; y++) {
    const f = y / (horizon - 1);
    let r = 120 + (255 - 120) * f;
    let g = 40 + (120 - 40) * f;
    let b = 160 - 160 * f;
    for (let x = 0; x < W; x++) {
      set(x, y, r, g, b);
    }
  }

  // Round sun with a soft glow.
  for (let y = 0; y < horizon; y++) {
    for (let x = 0; x < W; x++) {
      const dx = x - sunX, dy = y - sunY;
      const d2 = dx * dx + dy * dy;
      if (d2 < sunR * sunR) {
        const k = 1 - Math.sqrt(d2) / sunR;
        set(x, y, 255 * (0.6 + 0.4 * k), 255 * (0.8 + 0.2 * k), 255 * (0.2 + 0.1 * k));
      } else if (d2 < sunR * sunR * 9) {
        const k = (d2 - sunR * sunR) / (sunR * sunR * 8);
        set(x, y, 255 * (0.2 + 0.8 * k), 200 * (0.3 + 0.7 * k), 60 * (0.2 + 0.8 * k));
      }
    }
  }

  // Sea below the horizon: glittering waves with an orange sunset reflection.
  for (let y = horizon; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const wave =
        Math.sin(x * 0.12 + t * 0.8 + y * 0.15) * 0.5 +
        Math.sin(x * 0.05 - t * 0.4 + y * 0.3) * 0.3;
      const glimmer = Math.max(0, wave);
      let r = 20 + 40 * glimmer;
      let g = 60 + 80 * glimmer;
      let b = 120 + 120 * glimmer;

      const refl = Math.exp(-Math.max(0, y - horizon) / 12) *
        (0.5 + 0.5 * Math.sin(x * 0.1 + t * 0.6));
      r += 180 * refl;
      g += 120 * refl;
      b += 40 * refl;

      set(x, y, r, g, b);
    }
  }
}
