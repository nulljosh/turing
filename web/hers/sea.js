// Sunset over the sea for 160x90. draw(t, set) paints one frame.
const W = 160, H = 90;
let sunX = 100, sunY = 56, seaY = 62, glitterSeed = 0;

function draw(t, set) {
  // t is seconds. A smooth sunset progress from purple sky to orange sky.
  const p = Math.min(1, t / 10);
  const p2 = p * p * (3 - 2 * p); // smoothstep
  const horizon = 62;

  // Screen starts black; paint the whole frame first.
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      set(x, y, 0, 0, 0);
    }
  }

  // Sky: purple at the top, orange near the horizon.
  for (let y = 0; y < horizon; y++) {
    const k = y / horizon; // 0 at top, 1 at horizon
    const skyR = Math.round(120 * (1 - k) + 255 * k + (255 - 120) * p2 * (1 - k * 0.55));
    const skyG = Math.round(45 * (1 - k) + 120 * k + (120 - 45) * p2 * (1 - k * 0.55));
    const skyB = Math.round(170 * (1 - k) + 60 * k + (60 - 170) * p2 * (1 - k * 0.55));
    for (let x = 0; x < W; x++) {
      set(x, y, skyR, skyG, skyB);
    }
  }

  // Round sun, slightly below the horizon.
  const sunR = 16;
  for (let x = 0; x < W; x++) {
    for (let y = 0; y < H; y++) {
      const dx = x - sunX;
      const dy = y - sunY;
      const d = Math.sqrt(dx * dx + dy * dy);
      if (d <= sunR) {
        let r = 255, g = 240, b = 200;
        if (d > sunR * 0.72) {
          r = 255; g = 160; b = 90;
        }
        if (d > sunR * 0.45) {
          r = 255; g = 190; b = 130;
        }
        set(x, y, r, g, b);
      }
    }
  }

  // Sea below the horizon: dark water with moving glitter.
  for (let y = seaY; y < H; y++) {
    for (let x = 0; x < W; x++) {
      const d = y - seaY;
      let r = 12, g = 20, b = 34;
      const wave = Math.sin(x * 0.13 + t * 0.7 + d * 0.35);
      if (wave > 0.7) {
        r += 18; g += 14; b += 10;
      }
      // Glitter: scattered bright sparkles that shimmer with time.
      const sparkle = Math.sin(x * 0.71 + t * 1.3 + d * 0.9);
      if (sparkle > 0.92) {
        r = 255; g = 220; b = 180;
      } else if (sparkle > 0.82) {
        r = 220; g = 245; b = 200;
      }
      set(x, y, r, g, b);
    }
  }
}
