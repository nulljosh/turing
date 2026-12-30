const FONT = "A:01110,10001,10001,11111,10001,10001,10001 B:11110,10001,10001,11110,10001,10001,11110 C:01111,10000,10000,10000,10000,10000,01111 D:11100,10010,10001,10001,10001,10010,11100 E:11111,10000,10000,11110,10000,10000,11111 F:11111,10000,10000,11110,10000,10000,10000 G:01111,10000,10000,10111,10001,10001,01111 H:10001,10001,10001,11111,10001,10001,10001 I:11111,00100,00100,00100,00100,00100,11111 J:00111,00010,00010,00010,00010,10010,01100 K:10001,10010,10100,11000,10100,10010,10001 L:10000,10000,10000,10000,10000,10000,11111 M:10001,11011,10101,10101,10001,10001,10001 N:10001,11001,10101,10011,10001,10001,10001 O:01110,10001,10001,10001,10001,10001,01110 P:11110,10001,10001,11110,10000,10000,10000 Q:01110,10001,10001,10001,10101,10010,01101 R:11110,10001,10001,11110,10100,10010,10001 S:01111,10000,10000,01110,00001,00001,11110 T:11111,00100,00100,00100,00100,00100,00100 U:10001,10001,10001,10001,10001,10001,01110 V:10001,10001,10001,10001,10001,01010,00100 W:10001,10001,10001,10101,10101,11011,10001 X:10001,10001,01010,00100,01010,10001,10001 Y:10001,10001,01010,00100,00100,00100,00100 Z:11111,00001,00010,00100,01000,10000,11111";
const GLYPH = Object.fromEntries(FONT.split(" ").map((g) => [g[0], g.slice(2).split(",")]));
// Two sheets and three words. Each sheet reads as one word on its own; laid on top of each other they read as a third.
// Every picture dot is 2x2 ink spots. On one sheet paper is 2 spots and letter is 3. Stacked, paper is 3 and letter is 4.
const WIDE = 100, TALL = 36, ZOOM = 4;
const bits = (m) => (m & 1) + (m >> 1 & 1) + (m >> 2 & 1) + (m >> 3 & 1);
const CHOICES = Array.from({ length: 8 }, (_, k) => {             // k = sheet one, sheet two, stacked (1 means letter)
  const out = [];
  for (let a = 0; a < 16; a++) for (let b = 0; b < 16; b++) if (bits(a) === 2 + (k & 1) && bits(b) === 2 + (k >> 1 & 1) && bits(a | b) === 3 + (k >> 2)) out.push([a, b]);
  return out;
});
function word(text) {                                             // a WIDE x TALL picture, 1 where a letter is
  const px = new Uint8Array(WIDE * TALL), wide = text.length * 6 - 1, left = (WIDE - wide * ZOOM) >> 1, top = (TALL - 7 * ZOOM) >> 1;
  [...text].forEach((c, i) => GLYPH[c]?.forEach((row, y) => [...row].forEach((d, x) => { if (+d) for (let v = 0; v < ZOOM; v++) for (let u = 0; u < ZOOM; u++) px[(top + y * ZOOM + v) * WIDE + left + (i * 6 + x) * ZOOM + u] = 1; })));
  return px;
}
function sheets(one, two, both, random = Math.random) {
  const want = [word(one), word(two), word(both)], out = [new Uint8Array(WIDE * TALL * 4), new Uint8Array(WIDE * TALL * 4)];
  for (let i = 0; i < WIDE * TALL; i++) {
    const c = CHOICES[want[0][i] | want[1][i] << 1 | want[2][i] << 2], pair = c[Math.floor(random() * c.length)], x = i % WIDE, y = Math.floor(i / WIDE);
    for (let s = 0; s < 2; s++) for (let q = 0; q < 4; q++) out[s][(2 * y + (q >> 1)) * 2 * WIDE + 2 * x + (q & 1)] = pair[s] >> q & 1;
  }
  return { a: out[0], b: out[1], want };
}

const $ = (id) => document.getElementById(id), W = 2 * WIDE, H = 2 * TALL, APART = 320;   // canvas pixels between the sheets when apart, of 608
let made, y = APART, want = APART, held = null;
function paint(el, spots) { const c = el.getContext("2d"); c.clearRect(0, 0, 800, 288); c.fillStyle = "#000"; spots.forEach((on, i) => { if (on) c.fillRect((i % W) * 4, Math.floor(i / W) * 4, 4, 4); }); }
function make() {
  const text = ["one", "two", "both"].map((id) => ($(id).value = $(id).value.toUpperCase().replace(/[^A-Z]/g, "")));
  made = sheets(...text); paint($("a"), made.a); paint($("b"), made.b);
}
function place() {
  $("a").style.top = "0%"; $("b").style.top = y / 6.08 + "%"; $("stack").textContent = want ? "Stack them" : "Pull them apart";
}
function glide() { if (held === null && y !== want) { y += (want - y) * .12; if (Math.abs(want - y) < .5) y = want; place(); } requestAnimationFrame(glide); }
const at = (e) => e.clientY / $("table").clientHeight * 608;
$("table").onpointerdown = (e) => { held = at(e) - y; $("table").setPointerCapture(e.pointerId); };
$("table").onpointermove = (e) => { if (held !== null) { y = Math.max(0, Math.min(APART, at(e) - held)); place(); } };
$("table").onpointerup = $("table").onpointercancel = () => { held = null; want = y < 24 ? 0 : y > APART - 24 ? APART : y; y = want; place(); };   // a near miss snaps: one spot off is noise
$("stack").onclick = () => { want = want ? 0 : APART; place(); };
$("words").onsubmit = (e) => e.preventDefault();
$("words").oninput = () => make();
$("print").onclick = () => {
  const c = document.createElement("canvas"); c.width = 880; c.height = 720; const g = c.getContext("2d");
  g.fillStyle = "#fff"; g.fillRect(0, 0, 880, 720); g.drawImage($("a"), 40, 40); g.drawImage($("b"), 40, 392);
  const a = document.createElement("a"); a.href = c.toDataURL("image/png"); a.download = "two-sheets.png"; a.click();
};
make(); place(); requestAnimationFrame(glide);
