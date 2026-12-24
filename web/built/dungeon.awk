# dungeon.awk - a self-walking Doom-style 3D dungeon in plain awk (macOS/BWK ok).
# Renders 160x45 character cells (half blocks -> 160x90 pixels) in 24-bit colour,
# one string per frame written from the top-left corner, cursor hidden.
# Slate-blue stone walls in large staggered blocks, dark stone ceiling, cool grey
# floor, flickering torches with warm light pools, red demons with glowing eyes,
# and a dark steel gun that bobs, fires and drops them.
# Stops after 12 seconds (120 frames at ~10 fps) or after -v frames=N frames.
# Extras used only for testing: -v quiet=1 (render to /dev/null), -v out=FILE.

function pix(yy, xx,  d, fx, fy, ci, cj, v, sh, gl, top, bot, ty, tx, t, yb, hgt, dx, w, r, g, b, i, u, vn, gy, d2, a)
{
  top = WTOP[xx]; bot = WBOT[xx]
  # --- ceiling: dark stone gradient, precomputed per pixel row ---
  if (yy < top) { PR = CR[yy]; PG = CG[yy]; PB = CB[yy]; return }
  gl = GLOW[xx]
  # --- wall ---
  if (yy < bot) {
    sh = 1 / (0.3 + DIST[xx] * 0.32); if (sh > 1) sh = 1
    if (SIDE[xx]) sh *= 0.72
    ty = (yy - top) * 16 / (bot - top)
    tx = TXX[xx]
    t = TF[xx]
    if (t) {
      yb = FYB[t]
      dx = xx - FCX[t]
      if (dx < 0) dx = -dx
      if (yy > yb && yy <= yb + 3 && dx <= 2) {
        # brown bracket under the flame
        PR = 96 * sh + gl * 90; PG = 62 * sh + gl * 50; PB = 36 * sh + gl * 20
        if (PR > 255) PR = 255; if (PG > 255) PG = 255; if (PB > 255) PB = 255
        return
      }
      if (yy >= yb - 10 && yy <= yb) {
        # flame: ~6 wide, 10 tall, wobbling shape each frame
        hgt = yb - yy
        w = (3.2 - hgt * 0.24) * (0.8 + 0.2 * flk) + 0.7 * sin(fr * 6.3 + t * 2.1 + hgt * 0.9)
        if (dx <= w) {
          if (hgt < 4.5 && dx < w * 0.5) { PR = 255; PG = 238; PB = 175 }  # white-yellow core
          else if (hgt > 7.2) { PR = 225; PG = 55; PB = 25 }               # red tip
          else { PR = 255; PG = int(130 + 25 * flk); PB = 30 }             # orange
          return
        }
      }
    }
    # large staggered stone blocks: 8x5 texels, alternate rows offset by 4
    v = int(ty / 5); if (v > 3) v = 3
    if (ty - v * 5 < 0.8 || (tx + (v % 2) * 4) % 8 < 1.2) {
      r = 42; g = 49; b = 63                       # mortar
    } else {
      v = 1 - 0.14 * ((v * 3 + int((tx + (int(ty / 5) % 2) * 4) / 8)) % 3)
      r = 102 * v; g = 118 * v; b = 146 * v         # slate-blue block
    }
    PR = r * sh + gl * 175; PG = g * sh + gl * 92; PB = b * sh + gl * 28
    if (PR > 255) PR = 255; if (PG > 255) PG = 255; if (PB > 255) PB = 255
    return
  }
  # --- floor: cool dark grey slabs, warm torch pools ---
  d = FD[yy]
  fx = posx + RDX[xx] * d; fy = posy + RDY[xx] * d
  ci = int(fx); cj = int(fy)
  v = ((ci + cj) % 2 == 0) ? 1 : 0.86
  fx -= ci; fy -= cj
  if (fx < 0.1 || fy < 0.1) v *= 0.72              # slab seams
  sh = FSH[yy]
  r = 80 * v * sh; g = 83 * v * sh; b = 88 * v * sh
  if (GA[xx] > 0) {
    a = (yy - GP[xx]) / GR[xx]
    if (a > -1 && a < 1) { a = GA[xx] * (1 - a * a) * flk; r += a * 170; g += a * 95; b += a * 28 }
  }
  PR = r; PG = g; PB = b
  if (PR > 255) PR = 255; if (PG > 255) PG = 255; if (PB > 255) PB = 255
  return
}

function sprite(yy, xx,  i, u, vn, sh, gy, gx, d2)
{
  # --- demons: red, glowing yellow eyes, occluded by walls ---
  for (i = 1; i <= ND; i++) {
    if (xx >= DX0[i] && xx <= DX1[i] && yy >= DTOP[i] && yy <= DBOT[i] && DIST[xx] > DDEP[i]) {
      u = (xx - DX0[i]) / (DX1[i] - DX0[i])
      vn = (yy - DTOP[i]) / (DBOT[i] - DTOP[i])
      if (vn < 0.08) { if (!((u > 0.28 && u < 0.42) || (u > 0.58 && u < 0.72))) continue }  # horns
      else if (vn < 0.3) { if (!(u > 0.26 && u < 0.74)) continue }                           # head
      else if (vn < 0.72) { if (!(u > 0.14 && u < 0.86)) continue }                         # torso
      else { if (!((u > 0.2 && u < 0.42) || (u > 0.58 && u < 0.8))) continue }              # legs
      if (DST[i] == 1) { PR = 250; PG = 250; PB = 250; return }                             # hit flash
      if (vn > 0.12 && vn < 0.22 && ((u > 0.34 && u < 0.44) || (u > 0.56 && u < 0.66))) {
        PR = 255; PG = 225; PB = 70; return                                                  # glowing eyes
      }
      sh = 1 / (0.45 + DDEP[i] * 0.16); if (sh > 1) sh = 1
      PR = 190 * sh; PG = 32 * sh; PB = 32 * sh
      return
    }
  }
  # --- muzzle flash: big yellow burst above the gun for 2 frames ---
  if (fr - FIREFR <= 1) {
    d2 = (xx - 80) ^ 2 + (yy - GUNT + 3) ^ 2
    if (d2 < 120) {
      if (d2 < 40) { PR = 255; PG = 255; PB = 225 }
      else { PR = 255; PG = 205; PB = 55 }
      return
    }
  }
  # --- gun: dark steel, 34x28, bottom centre, bobbing ---
  if (yy >= GUNT && xx >= 63 && xx < 97) {
    gy = yy - GUNT; gx = xx - 63
    if (gy < 12 && gx >= 11 && gx < 23) {          # slide
      if (gy == 0) { PR = 128; PG = 132; PB = 140 }
      else if (gx == 11) { PR = 104; PG = 108; PB = 116 }
      else { PR = 80; PG = 84; PB = 92 }
      return
    }
    if (gy >= 12 && gy < 19 && gx >= 8 && gx < 26) {  # frame
      if (gx == 8) { PR = 74; PG = 77; PB = 84 }
      else { PR = 56; PG = 59; PB = 66 }
      return
    }
    if (gy >= 19 && gx >= 12 && gx < 22) {         # grip
      if (gx == 12) { PR = 58; PG = 52; PB = 48 }
      else { PR = 42; PG = 38; PB = 36 }
      return
    }
  }
}

BEGIN {
  if (frames == "") frames = 120                  # 12 s at ~10 fps
  OUT = "/dev/stdout"
  if (out != "") OUT = out
  if (quiet) OUT = "/dev/null"

  # ---- map: # wall, . floor, P pillar, T torch (solid wall cell) ----
  M[0]  = "##############"
  M[1]  = "#............#"
  M[2]  = "#............#"
  M[3]  = "#..#T#..#T#..#"
  M[4]  = "#..#......#..#"
  M[5]  = "#..#..P..P#..#"
  M[6]  = "T..#......#..T"
  M[7]  = "#............#"
  M[8]  = "#..T..P..PT..#"
  M[9]  = "#..#......#..#"
  M[10] = "#..#T#..#T#..#"
  M[11] = "#...P....P...#"
  M[12] = "#............#"
  M[13] = "##############"
  NT = 0
  for (my = 0; my < 14; my++) for (mx = 0; mx < 14; mx++) {
    c = substr(M[my], mx + 1, 1)
    W[mx, my] = (c == "#") ? 1 : (c == "P") ? 2 : (c == "T") ? 3 : 0
    if (c == "T") { NT++; TX[NT] = mx + 0.5; TY[NT] = my + 0.5; TT[mx, my] = NT }
  }

  # ---- demons waiting in the corridors ----
  ND = 4
  DMX[1] = 12.5; DMY[1] = 4.5
  DMX[2] = 10.5; DMY[2] = 7.5
  DMX[3] = 2.5;  DMY[3] = 4.5
  DMX[4] = 7.5;  DMY[4] = 12.5
  for (i = 1; i <= ND; i++) { DST[i] = 0; DX0[i] = 999 }
  FIREFR = -9; CDFR = 0

  # ---- walking route through the corridors ----
  NP = 8
  WX[1] = 12.5; WY[1] = 1.5
  WX[2] = 12.5; WY[2] = 7.5
  WX[3] = 7.5;  WY[3] = 7.5
  WX[4] = 2.5;  WY[4] = 7.5
  WX[5] = 1.5;  WY[5] = 12.5
  WX[6] = 12.5; WY[6] = 12.5
  WX[7] = 12.5; WY[7] = 1.5
  WX[8] = 1.5;  WY[8] = 1.5
  posx = 1.5; posy = 1.5; ang = 0; wp = 1

  # ---- precomputed ceiling gradient and floor distances ----
  for (yy = 0; yy < 45; yy++) {
    CR[yy] = int(6 + yy * 0.42); CG[yy] = int(7 + yy * 0.46); CB[yy] = int(10 + yy * 0.55)
  }
  for (yy = 45; yy < 90; yy++) {
    d = 46.0 / (yy - 44); FD[yy] = d
    s = 1 / (0.35 + d * 0.14); FSH[yy] = (s > 1) ? 1 : s
  }
  BLK = "\xe2\x96\x84"                             # lower half block

  printf "\033[?25l\033[2J" > OUT
  for (fr = 1; fr <= frames; fr++) {
    flk = 0.82 + 0.13 * sin(fr * 1.9) + 0.05 * sin(fr * 4.7 + 2)

    # ---- move along the route, turning smoothly ----
    tx = WX[wp]; ty = WY[wp]
    dx = tx - posx; dy = ty - posy; dl = sqrt(dx * dx + dy * dy)
    if (dl < 0.4) {
      wp++; if (wp > NP) wp = 1
      tx = WX[wp]; ty = WY[wp]
      dx = tx - posx; dy = ty - posy; dl = sqrt(dx * dx + dy * dy)
    }
    sp = 0.34; if (sp > dl) sp = dl
    posx += dx / dl * sp; posy += dy / dl * sp
    da = atan2(dy, dx) - ang
    while (da > 3.14159265) da -= 6.2831853
    while (da < -3.14159265) da += 6.2831853
    if (da > 0.18) da = 0.18; if (da < -0.18) da = -0.18
    ang += da
    dirx = cos(ang); diry = sin(ang)
    plax = -diry * 0.66; play = dirx * 0.66

    # ---- project torches: flame position, wall glow, floor light pool ----
    for (t = 1; t <= NT; t++) {
      rx = TX[t] - posx; ry = TY[t] - posy
      dep = rx * dirx + ry * diry
      if (dep < 0.2) { FDEP[t] = 0; FCX[t] = -999; continue }
      lat = -rx * diry + ry * dirx
      FDEP[t] = dep
      FCX[t] = 80 + 80 * lat / (dep * 0.66)
      wh = 90 / dep
      yb = 45 - wh / 2 + wh * 0.42
      if (yb < 12) yb = 12
      FYB[t] = yb
      FPY[t] = 45 + 45 / dep                       # floor row under the torch
      FRX[t] = wh * 0.55; if (FRX[t] < 8) FRX[t] = 8
      FRY[t] = wh * 0.2;  if (FRY[t] < 4) FRY[t] = 4
    }

    # ---- raycast one column per screen column (DDA) ----
    for (x = 0; x < 160; x++) {
      cxa = 2 * x / 160 - 1
      rdx = dirx + plax * cxa; rdy = diry + play * cxa
      RDX[x] = rdx; RDY[x] = rdy
      mx = int(posx); my = int(posy)
      dX = (rdx == 0) ? 1e9 : ((rdx < 0) ? -1 / rdx : 1 / rdx)
      dY = (rdy == 0) ? 1e9 : ((rdy < 0) ? -1 / rdy : 1 / rdy)
      stX = (rdx < 0) ? -1 : 1; stY = (rdy < 0) ? -1 : 1
      sX = (rdx < 0) ? (posx - mx) * dX : (mx + 1 - posx) * dX
      sY = (rdy < 0) ? (posy - my) * dY : (my + 1 - posy) * dY
      side = 0
      while (1) {
        if (sX < sY) { sX += dX; mx += stX; side = 0 }
        else         { sY += dY; my += stY; side = 1 }
        h = W[mx, my]
        if (h > 0) break
      }
      pd = (side == 0) ? sX - dX : sY - dY
      if (pd < 0.05) pd = 0.05
      wh = 90 / pd
      WTOP[x] = 45 - wh / 2; WBOT[x] = 45 + wh / 2
      SIDE[x] = side; TYPE[x] = h; DIST[x] = pd
      wx = (side == 0) ? posy + pd * rdy : posx + pd * rdx
      wx -= int(wx)
      txx = int(wx * 16); if (txx > 15) txx = 15; if (txx < 0) txx = 0
      TXX[x] = txx
      PCYL[x] = 0.45 + 0.55 * sin(3.14159 * txx / 15)
      hx = posx + pd * rdx; hy = posy + pd * rdy
      gl = 0
      for (t = 1; t <= NT; t++) {
        if (FDEP[t] == 0) continue
        gx = TX[t] - hx; gy = TY[t] - hy
        gl += 1 / (1 + (gx * gx + gy * gy) * 0.4)
      }
      GLOW[x] = gl * flk
      # floor light pool: strongest torch covering this column
      GA[x] = 0
      for (t = 1; t <= NT; t++) {
        if (FDEP[t] == 0) continue
        a = (x - FCX[t]) / FRX[t]
        if (a > -1 && a < 1) {
          a = 1 - a * a
          if (a > GA[x]) { GA[x] = a; GP[x] = FPY[t]; GR[x] = FRY[t] }
        }
      }
      # flame column: this wall is a torch cell and the flame projects here
      TF[x] = 0
      if (h == 3) {
        t = TT[mx, my]
        if (t && FCX[t] > -900 && x >= FCX[t] - 4 && x <= FCX[t] + 4) TF[x] = t
      }
    }

    # ---- project demons, pick a target, fire ----
    best = 0; bestdep = 99
    for (i = 1; i <= ND; i++) {
      DX0[i] = 999
      if (DST[i] == 3) continue
      rx = DMX[i] - posx; ry = DMY[i] - posy
      dep = rx * dirx + ry * diry
      if (dep < 0.25) continue
      lat = -rx * diry + ry * dirx
      cx = 80 + 80 * lat / (dep * 0.66)
      hgt = 48 / dep; if (hgt > 44) hgt = 44
      w = hgt * 0.42
      off = 0
      if (DST[i] == 2) off = (fr - DFR[i] - 3) * 5
      feet = 45 + 45 / dep + off
      top = feet - hgt
      if (top > 89) { DST[i] = 3; continue }
      DX0[i] = cx - w; DX1[i] = cx + w; DTOP[i] = top; DBOT[i] = feet; DDEP[i] = dep
      if (DST[i] == 1 && fr - DFR[i] >= 3) DST[i] = 2
      if (DST[i] == 0 && dep < 9 && cx > 54 && cx < 106) {
        c0 = int(cx)
        if (c0 >= 0 && c0 < 160 && DIST[c0] > dep && dep < bestdep) { best = i; bestdep = dep }
      }
    }
    if (best && fr >= CDFR) {
      FIREFR = fr; CDFR = fr + 9
      DST[best] = 1; DFR[best] = fr
    }
    GUNT = 60 + int(2 * sin(fr * 0.62))            # walking bob

    # ---- build the frame: one string, half blocks, cached colour escapes ----
    frame = "\033[H"
    for (cy = 0; cy < 45; cy++) {
      row = ""
      y0 = cy * 2; y1 = y0 + 1
      for (x = 0; x < 160; x++) {
        pix(y0, x)
        sprite(y0, x)
        q = int(PR / 8); q2 = int(PG / 8); q3 = int(PB / 8)
        k1 = q * 1024 + q2 * 32 + q3
        if (!(k1 in FGC)) FGC[k1] = sprintf("\033[38;2;%d;%d;%dm", q * 8 + 4, q2 * 8 + 4, q3 * 8 + 4)
        pix(y1, x)
        sprite(y1, x)
        q = int(PR / 8); q2 = int(PG / 8); q3 = int(PB / 8)
        k2 = q * 1024 + q2 * 32 + q3
        if (!(k2 in BGC)) BGC[k2] = sprintf("\033[48;2;%d;%d;%dm", q * 8 + 4, q2 * 8 + 4, q3 * 8 + 4)
        row = row FGC[k1] BGC[k2] BLK
      }
      frame = frame row
    }
    printf "%s", frame > OUT
    fflush(OUT)
    if (!quiet) system("sleep 0.02")
  }
  printf "\033[2J\033[H\033[?25h\033[0m\n" > OUT
  fflush(OUT)
  exit 0
}
