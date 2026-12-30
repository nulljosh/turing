// draw.js: snow falls on dark hills at night, with a small house whose window is lit.
const W = 160, H = 90;
const snow = [];
const house = { x: 104, y: 58, w: 36, h: 28, win: { x: 112, y: 64, w: 14, h: 12 } };

for (let i = 0; i < 190; i++) {
  snow.push({
    x: Math.random() * W,
    y: Math.random() * H,
    r: 0.8 + Math.random() * 2.2,
    speed: 4 + Math.random() * 10,
    phase: Math.random() * Math.PI * 2
  });
}

function draw(t, set) {
  // black screen before every frame
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) set(x, y, 0, 0, 0);
  }

  // night sky gradient
  for (let y = 0; y < H; y++) {
    const k = y / H;
    const r = 6 + k * 16;
    const g = 14 + k * 26;
    const b = 34 + k * 46;
    for (let x = 0; x < W; x++) set(x, y, r, g, b);
  }

  // sparse stars
  for (let i = 0; i < 30; i++) {
    set((i * 17 + 3) % W, (i * 11) % 30, 120, 160, 220);
  }

  // distant dark hills
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      let hill = 62 + Math.sin(x * 0.06) * 10 + Math.sin(x * 0.13 + 1.7) * 6;
      if (y >= hill) set(x, y, 18, 26, 24);
    }
  }

  // nearer dark hills
  for (let y = 0; y < H; y++) {
    for (let x = 0; x < W; x++) {
      let hill = 78 + Math.sin(x * 0.09 + 2) * 8 + Math.sin(x * 0.031) * 14;
      if (y >= hill) set(x, y, 10, 18, 16);
    }
  }

  // small house
  // roof
  for (let x = house.x - 6; x <= house.x + house.w + 6; x++) {
    const roofY = house.y - 12 + Math.sin(x * 0.12) * 2;
    for (let y = Math.max(0, Math.floor(roofY)); y < house.y + house.h; y++) {
      set(x, y, 38, 30, 34);
    }
  }

  // house body
  for (let x = house.x; x < house.x + house.w; x++) {
    for (let y = house.y; y < house.y + house.h; y++) {
      set(x, y, 48, 40, 42);
    }
  }

  // lit window
  for (let x = house.win.x; x < house.win.x + house.win.w; x++) {
    for (let y = house.win.y; y < house.win.y + house.win.h; y++) {
      set(x, y, 255, 190, 90);
    }
  }

  // window frame
  for (let x = house.win.x; x <= house.win.x + house.win.w; x++) {
    set(x, house.win.y - 1, 255, 255, 255);
  }
  for (let y = house.win.y; y <= house.win.y + house.win.h; y++) {
    set(house.win.x - 1, y, 255, 255, 255);
    set(house.win.x + house.win.w, y, 255, 255, 255);
  }

  // falling snow
  for (const s of snow) {
    let x = s.x + Math.sin(t * 0.7 + s.phase) * 8;
    let y = ((s.y + t * s.speed) % H + H) % H;
    x = ((x % W) + W) % W;
    const r = s.r;
    for (let dy = -r; dy <= r; dy++) {
      for (let dx = -r; dx <= r; dx++) {
        if (dx * dx + dy * dy <= r * r) {
          const nx = x + dx, ny = y + dy;
          if (nx >= 0 && nx < W && ny >= 0 && ny < H) set(nx, ny, 230, 240, 255);
        }
      }
    }
  }
}
