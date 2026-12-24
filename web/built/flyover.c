/* flyover.c - low, fast voxel-mountain flyover at sunrise, like old Comanche.
 * 160x45 terminal, 24-bit colour, half blocks -> 160x90 pixels.
 * Camera races down a winding river valley, banking gently left and right.
 * Build: cc -O2 -o flyover flyover.c -lm
 * Run:   ./flyover [seconds]      (default 12)
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <unistd.h>

#define COLS 160
#define ROWS 45
#define PW   (COLS)        /* pixels across */
#define PH   (ROWS * 2)    /* pixels down   */
#define FPS  20

/* ---------- noise ---------- */
static double hash2(int x, int y) {
    unsigned n = (unsigned)x * 374761393u + (unsigned)y * 668265263u;
    n = (n ^ (n >> 13)) * 1274126177u;
    return (double)((n ^ (n >> 16)) & 0xffffffu) / 16777216.0;
}
static double vnoise(double x, double y) {
    int xi = (int)floor(x), yi = (int)floor(y);
    double fx = x - xi, fy = y - yi;
    fx = fx * fx * (3.0 - 2.0 * fx);
    fy = fy * fy * (3.0 - 2.0 * fy);
    double a = hash2(xi, yi),     b = hash2(xi + 1, yi);
    double c = hash2(xi, yi + 1), d = hash2(xi + 1, yi + 1);
    return a + (b - a) * fx + (c - a) * fy + (a - b - c + d) * fx * fy;
}
/* ridged fbm: sharp crests, 0..~1 */
static double rfbm(double x, double y) {
    double s = 0.0, a = 0.5, f = 1.0;
    for (int i = 0; i < 3; i++) {
        double n = 1.0 - fabs(2.0 * vnoise(x * f, y * f) - 1.0);
        s += a * n * n;
        f *= 2.03; a *= 0.5;
    }
    return s;
}
/* cheap 2-octave version, only for slope shading */
static double rfbm2(double x, double y) {
    double n = 1.0 - fabs(2.0 * vnoise(x, y) - 1.0);
    double m = 1.0 - fabs(2.0 * vnoise(x * 2.03, y * 2.03) - 1.0);
    return 0.5 * n * n + 0.25 * m * m;
}


/* ---------- the winding river valley ---------- */
static double path(double z) {                 /* river centreline in x */
    return 34.0 * sin(z * 0.016) + 16.0 * sin(z * 0.041 + 1.7);
}
/* terrain height; water level is 0. Peaks 20..35 above the horizon */
static double terrain(double x, double z) {
    double d = fabs(x - path(z));              /* distance from the river */
    double h = rfbm(x * 0.014 + 3.7, z * 0.014 + 9.1) * 46.0 - 5.0;
    /* carve the valley: wide gentle floor, steep walls further out */
    double carve = 14.0 * exp(-(d * d) / (26.0 * 26.0));
    h -= carve;
    double rise = 0.35 * d;                    /* rise away from the water */
    if (rise > 30.0) rise = 30.0;
    h += rise;
    /* tall sharp jagged peaks: ridged noise, sharpened */
    double r = rfbm(x * 0.021 + 17.3, z * 0.021 + 4.2);
    h += 35.0 * r * r * r;
    return h;
}
static double terrain2(double x, double z) {   /* cheap version for shading */
    double d = fabs(x - path(z));
    double h = rfbm2(x * 0.014 + 3.7, z * 0.014 + 9.1) * 46.0 - 5.0;
    double u = (d * d) / (26.0 * 26.0);
    h -= 14.0 / (1.0 + u * (1.0 + 0.5 * u));   /* ~exp(-u) */
    double rise = 0.35 * d;
    if (rise > 30.0) rise = 30.0;
    h += rise;
    double r = rfbm2(x * 0.021 + 17.3, z * 0.021 + 4.2);
    h += 35.0 * r * r * r;
    return h;
}
static double surface(double x, double z) {
    double h = terrain(x, z);
    return h > 0.0 ? h : 0.0;
}

/* ---------- colour ---------- */
typedef struct { double r, g, b; } Col;
static Col mix(Col a, Col b, double t) {
    if (t < 0) t = 0; if (t > 1) t = 1;
    Col c = { a.r + (b.r - a.r) * t,
              a.g + (b.g - a.g) * t,
              a.b + (b.b - a.b) * t };
    return c;
}
static Col scale(Col a, double k) {
    Col c = { a.r * k, a.g * k, a.b * k };
    return c;
}

/* sun direction (unit-ish): dead ahead, low over the horizon centre */
static double sx = 0.0, sy = 0.389, sz = 0.921;
static double g_time;                          /* seconds, for ripples */
#define SUNPX 0.0                              /* sun centre in screen px */
#define SUNPY 26.0                             /* 19 px above horizon (45) */

/* ---------- sky at sunrise ---------- */
static Col sky(double dx, double dy, double dz) {
    Col horizon = { 255, 150, 110 };   /* gold-orange at the horizon */
    Col mid     = { 255, 130, 155 };   /* pink band                 */
    Col zenith  = {  90,  85, 150 };   /* violet high up            */
    Col c = dy < 0.12 ? mix(horizon, mid, dy / 0.12)
                      : mix(mid, zenith, (dy - 0.12) / 0.7);
    /* where this ray points, in screen pixels (160x90 grid) */
    double px = dx / dz * 80.0;
    double py = 45.0 - dy / dz * 45.0;
    double dist = hypot(px - SUNPX, py - SUNPY);
    /* smooth glow out to 30 px: gold near, orange further, into pink sky */
    if (dist < 30.0) {
        Col gold = { 255, 215, 130 }, orange = { 255, 160, 95 };
        Col glow = mix(gold, orange, dist / 30.0);
        double k = 1.0 - dist / 30.0;
        c = mix(c, glow, k * k * 0.95);
    }
    /* the disc: 16 px across, cream-white in the middle */
    if (dist < 8.0) {
        Col rim = { 255, 240, 200 }, core = { 255, 252, 240 };
        c = mix(rim, core, 1.0 - dist / 8.0);
    }
    /* three thin cloud streaks above the sun, hot pink underneath */
    for (int k = 0; k < 3; k++) {
        double cy0 = SUNPY - 5.0 - 6.5 * k;
        double w = 0.9 + 1.6 * vnoise(px * 0.13 + 40.0 * k, 3.3 * k + 0.7);
        if (fabs(px) < 46.0 - 8.0 * k && fabs(py - cy0) < w) {
            Col pink = { 255,  85, 135 };
            Col pale = { 255, 225, 215 };
            c = mix(c, py > cy0 ? pink : pale, 0.75);
        }
    }
    return c;
}

/* ---------- ray trace one pixel ---------- */
static Col trace(double cx, double cy, double cz,
                 double dx, double dy, double dz) {
    double t = 0.6, tprev = 0.6;
    if (dy > 0.35) return sky(dx, dy, dz);     /* steeply up: sky at once */
    for (int i = 0; i < 40; i++) {
        tprev = t;
        t = t * 1.16 + 0.16;
        double x = cx + dx * t, y = cy + dy * t, z = cz + dz * t;
        if (y < surface(x, z)) {
            double lo = tprev, hi = t;
            for (int j = 0; j < 5; j++) {
                double m = 0.5 * (lo + hi);
                if (cy + dy * m < surface(cx + dx * m, cz + dz * m)) hi = m;
                else lo = m;
            }
            t = hi;
            x = cx + dx * t; y = cy + dy * t; z = cz + dz * t;
            double h = terrain(x, z);
            Col base;
            if (h < 0.0) {                                   /* water */
                Col skycol = sky(dx, -dy, dz);               /* mirror the sky */
                double sp = vnoise(x * 0.5 + 3.1, z * 0.5);
                base = mix(scale(skycol, 0.55), skycol, 0.35 + sp * 0.3);
                /* broken gold glitter path under the sun */
                double gl = vnoise(x * 0.23, z * 0.23 + 40.0);
                if (gl > 0.78) base = mix(base, (Col){ 255, 205, 120 }, (gl - 0.78) * 4.5);
                /* thin moving ripples */
                double rp = vnoise(x * 0.9 + g_time * 2.0, z * 0.9 - g_time * 3.0);
                if (rp > 0.72) base = mix(base, (Col){ 255, 255, 255 }, (rp - 0.72) * 0.8);
            } else {
                /* slope: which way the surface faces */
                double gx = terrain2(x + 0.8, z) - terrain2(x - 0.8, z);
                double gz = terrain2(x, z + 0.8) - terrain2(x, z - 0.8);
                double nl = sqrt(gx * gx + 1.0 + gz * gz);
                double dot = (-gx * sx + sy - gz * sz) / nl;
                double facing = dot;                          /* 1 sun, -1 away */
                if (facing > 1) facing = 1; if (facing < -1) facing = -1;
                /* colour by aspect: sun side orange->rose, away side deep violet */
                Col sunlit = { 255, 150,  90 }, rose = { 235, 105, 120 };
                Col violet = {  70,  45, 110 };
                if (facing >= 0) base = mix(rose, sunlit, facing);
                else             base = mix(violet, scale(violet, 0.45), -facing);
                /* nearest ground: almost-black indigo */
                if (t < 45.0) base = mix((Col){ 18, 12, 40 }, base, t / 45.0);
                /* ragged pink-white snow on the highest third */
                double snowline = 23.0 + 4.0 * vnoise(x * 0.09, z * 0.09);
                if (h > snowline) {
                    double rag = vnoise(x * 0.3, z * 0.3) * 6.0;
                    if (h > snowline + rag - 3.0) {
                        Col snow = { 255, 235, 235 };
                        base = mix(base, snow, 0.85);
                    }
                }
                /* 1 px bright rim on ridgelines that face the sun */
                if (facing > 0.25 && y > terrain(x, z - 1.6) - 0.01 &&
                    y >= terrain(x, z) - 0.01 && dy < 0.0)
                    base = mix(base, (Col){ 255, 240, 200 }, 0.8);
            }
            /* haze: far ridges fade through lilac into the gold sky */
            double fog = 1.0 - exp(-t * 0.0075);
            Col haze = sky(dx, dy, dz);
            Col lilac = { 200, 170, 210 };
            haze = mix(haze, lilac, 0.35);
            return mix(base, haze, fog);
        }
        if (t > 600.0) break;
    }
    return sky(dx, dy, dz);
}int main(int argc, char **argv) {
    double seconds = 12.0;
    if (argc > 1) seconds = atof(argv[1]);
    if (seconds <= 0) seconds = 12.0;
    int frames = (int)(seconds * FPS);
    if (frames < 1) frames = 1;

    static char frame[ROWS * COLS * 64 + 64];
    setvbuf(stdout, NULL, _IOFBF, sizeof frame);
    fputs("\x1b[?25l\x1b[2J", stdout);          /* hide cursor, clear */

    struct timespec ts;
    for (int f = 0; f < frames; f++) {
        clock_gettime(CLOCK_MONOTONIC, &ts);
        double now = ts.tv_sec + ts.tv_nsec * 1e-9;
        g_time = now;

        /* fly fast down the valley, a little right of the river */
        double cz = 6.0 + f * 1.35;
        double cx = path(cz + 55.0) + 9.0;
        /* stay clear of the ground: highest point just ahead and below */
        double ground = 0.0;
        for (int k = 0; k <= 6; k++) {
            double zg = cz + k * 6.0;
            double xg = path(zg + 55.0) + 9.0;
            double hg = surface(xg, zg);
            if (hg > ground) ground = hg;
        }
        double cy = ground + 16.0 + 2.0 * sin(now * 0.31);
        if (cy < 18.0) cy = 18.0;
        double roll = 0.30 * sin(now * 0.45);   /* gentle banking */
        double cr = cos(roll), sr = sin(roll);

        char *p = frame;
        p += sprintf(p, "\x1b[H");
        for (int r = 0; r < ROWS; r++) {
            for (int c = 0; c < COLS; c++) {
                Col pix[2];
                for (int half = 0; half < 2; half++) {
                    int py = r * 2 + half;
                    double ux = (c + 0.5 - COLS / 2.0) / (COLS / 2.0);
                    double uy = (PH / 2.0 - (py + 0.5)) / (PH / 2.0);
                    /* bank the camera about its forward axis */
                    double dx =  ux * cr + uy * sr;
                    double dy = -ux * sr + uy * cr;
                    double dz = 1.0;
                    double n = sqrt(dx * dx + dy * dy + dz * dz);
                    pix[half] = trace(cx, cy, cz, dx / n, dy / n, dz / n);
                }
                p += sprintf(p, "\x1b[48;2;%d;%d;%dm\x1b[38;2;%d;%d;%dm\xE2\x96\x84",
                             (int)pix[0].r, (int)pix[0].g, (int)pix[0].b,
                             (int)pix[1].r, (int)pix[1].g, (int)pix[1].b);
            }
        }
        p += sprintf(p, "\x1b[0m");
        fwrite(frame, 1, (size_t)(p - frame), stdout);
        fflush(stdout);

        if (f == frames - 1) break;
        usleep(1000000 / FPS);
    }

    fputs("\x1b[0m\x1b[?25h\n", stdout);        /* show cursor again */
    return 0;
}
