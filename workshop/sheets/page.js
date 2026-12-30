/*SHEETS*/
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
