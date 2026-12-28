/* The footer's Turing machine, and it is a real one: the five-state busy beaver, which writes on an empty tape for 47,176,870
   steps and then stops, longer than any other machine its size that ever does. It has run on one clock since December 28, 2026,
   three steps a second, so everyone sees the same tape; opening the page races it to the present. Swipe the tape, tap a square to
   flip it, or hold the head to hurry it, and from then on it is yours. Under the tape is what it did: a row a step, its own path lit.
   Every square is wholly ink or wholly paper. Only drawn while on screen; one still picture with reduced motion; hidden without WebGL. */
(function () {
  var box = document.querySelector('.foot-scene'), canvas = box && box.querySelector('canvas');
  var gl = canvas && canvas.getContext('webgl', { antialias: false, alpha: false });
  if (!gl) { if (box) box.style.display = 'none'; return; }
  var SIDE = 3;   // css pixels to a square
  var STEP = 0.285, CELL = 0.225, MIDDLE = 0.6;   // from one cell to the next and a cell, in page heights; how high the tape runs

  // ---- the machine ----
  var TOTAL = 47176870, RATE = 3, BEGAN = Date.UTC(2026, 11, 28, 8), WIDE = 16384, ROWS = 64, SEEN = 512;
  //            A0 A1 B0 B1 C0 C1 D0 D1 E0 E1: what it writes, where it goes, the state after (5 is stop)
  var WRITE = [1, 1, 1, 1, 1, 0, 1, 1, 1, 0], MOVE = [1, -1, 1, 1, 1, -1, -1, -1, 1, -1], NEXT = [1, 2, 2, 1, 3, 4, 0, 3, 5, 0];
  var tape, pos, prev, state, steps, glow = new Float32Array(SEEN), rows = new Uint8Array(SEEN * ROWS), fresh = true;
  function clean() { tape = new Uint8Array(WIDE); pos = prev = 0; state = 0; steps = 0; glow.fill(0); rows.fill(0); fresh = true; }   // a cell: 0 never read, 1 a nought, 2 a one
  function advance(n) {
    for (; n > 0 && state < 5; n--) {
      var i = pos & (WIDE - 1), r = state * 2 + (tape[i] === 2 ? 1 : 0);
      if (n <= ROWS) {
        var row = (steps % ROWS) * SEEN;
        for (var c = pos - SEEN / 2; c < pos + SEEN / 2; c++) rows[row + (c & (SEEN - 1))] = tape[c & (WIDE - 1)] === 2 ? 128 : 0;
        rows[row + (pos & (SEEN - 1))] = 255; glow[pos & (SEEN - 1)] = 1; fresh = true;
      }
      tape[i] = WRITE[r] ? 2 : 1; prev = pos; pos += MOVE[r]; state = NEXT[r]; steps++;
    }
  }
  clean();

  var FRAG = `
precision highp float;
uniform vec2 res; uniform float time, base, part, near, settled, state, row, slide, run; uniform vec3 paper, ink, lit, mouse; uniform vec4 taps[4];
uniform sampler2D tape, past;
float b2(vec2 a) { a = floor(a); return fract(a.x / 2.0 + a.y * a.y * 0.75); }
float b8(vec2 a) { return b2(0.25 * a) * 0.0625 + b2(0.5 * a) * 0.25 + b2(a); }   // Bayer's 8 by 8, without a table
float rbox(vec2 p, vec2 half_, float r) { vec2 q = abs(p) - half_ + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
void main() {
  vec2 id = floor(gl_FragCoord.xy), n = res, mid = vec2(n.x * 0.5, n.y * ${MIDDLE});
  float th = b8(id) + 0.008;
  vec2 m = (id + 0.5) - mouse.xy; float md = length(m), push = mouse.z * exp(-md * md / 220.0);
  vec2 p = (id + 0.5 - mid) / n.y - push * normalize(m + 0.001) * 0.03;   // the head is the middle, the page is 1 tall
  float shock = 0.0;
  for (int k = 0; k < 4; k++) {   // a tap throws a ring that bends what it passes
    vec2 v = (id + 0.5 - taps[k].xy) / n.y; float l = length(v), w = (l - taps[k].z * 0.95) * 13.0;
    float ring = taps[k].w * exp(-w * w) * exp(-taps[k].z * 2.0);
    p -= v / (l + 0.001) * ring * 0.055; shock += ring;
  }
  float x = p.x / ${STEP} + part, i = floor(x + 0.5), on = 0.0, hot = 0.0;
  vec4 cell = texture2D(tape, vec2((mod(base + i, 512.0) + 0.5) / 512.0, 0.5));
  float g = cell.a, half_ = mix(${CELL}, ${STEP}, run * 0.96) * 0.5;
  vec2 q = vec2((x - i) * ${STEP}, p.y);
  float d = rbox(q, vec2(half_, ${CELL} * 0.5) * (1.0 + 0.10 * g * (1.0 - run)), 0.055 * (1.0 - run * 0.9));
  if (d < 0.0) {
    float edge = step(-0.016, d) * (1.0 - run * 0.7);
    float fill = cell.r > 0.8 ? 1.0 : cell.r > 0.3 ? step(-0.028, d) : step(th, 0.20 + 0.08 * sin(time * 0.8 + i));   // a one, a nought, or not read yet: a light tint
    on = max(edge, fill);
    if (abs(i - near) < 0.5) { hot = 1.0; on = max(edge, step(th, 0.62 + 0.38 * settled - 0.2 * sin(time * 2.0 + p.y * 14.0))); }
    else if (th < g * 0.95) { hot = 1.0; on = max(on, step(th, g * 0.7)); }   // just written: it cools from the lit colour to ink
  }
  on *= step(th, smoothstep(0.0, 0.10, id.x / n.x) * smoothstep(1.0, 0.90, id.x / n.x) * 1.1);   // the tape runs off both ends and does not stop
  // what it did: one row a step, newest at the top, its path in the lit colour
  float under = (-p.y - ${CELL} * 0.5 - 0.045) * n.y + slide * 2.0 - 2.0, deep = under / (n.y * ${MIDDLE} - n.y * ${CELL * 0.5 + 0.045});
  if (under >= 0.0 && p.y < -${CELL} * 0.5 - 0.045) {
    float k = floor(under / 2.0), hx = (id.x - floor(mid.x)) / 3.0 + part, col = floor(hx + 0.5);
    float was = k < 63.0 ? texture2D(past, vec2((mod(base + col, 512.0) + 0.5) / 512.0, (mod(row - 1.0 - k, 64.0) + 0.5) / 64.0)).r : 0.0;
    float fade = pow(max(0.0, 1.0 - deep), 1.15) * smoothstep(0.0, 0.16, id.x / n.x) * smoothstep(1.0, 0.84, id.x / n.x);
    if (was > 0.8) { on = step(th, fade * 1.7); hot = 1.0; }
    else if (was > 0.3) { on = step(th, fade * 0.46); hot = 0.0; }
  }
  // the head: a thick ring and the stem under it, which is the T
  float ring = max(rbox(p, vec2(0.188), 0.085), -rbox(p, vec2(0.140), 0.060)), stem = rbox(p - vec2(0.0, -0.335), vec2(0.072, 0.165), 0.036);
  float head = min(ring, stem), halo = min(rbox(p, vec2(0.206), 0.10), rbox(p - vec2(0.0, -0.335), vec2(0.094, 0.187), 0.05));
  if (halo < 0.0 && rbox(p, vec2(0.140), 0.060) > 0.0) { on = 0.0; hot = 0.0; }
  if (head < 0.0) {
    float light = sin(p.x * 9.0 + p.y * 7.0 - time * (1.1 + run * 6.0));
    on = max(step(-0.010, head), step(th, 0.93 - 0.24 * light + push * 0.4)); hot = step(th, run * 0.9);
  }
  // five lamps over the head, one for each state it can be in
  vec2 lamp = vec2(p.x / 0.062 + 2.0, p.y - 0.262); float which = floor(lamp.x + 0.5);
  if (which >= 0.0 && which < 5.0) {
    float me = 1.0 - step(0.5, abs(which - state)), e = rbox(vec2((lamp.x - which) * 0.062, lamp.y), vec2(0.0165 + 0.005 * me), 0.008);
    if (e < 0.0) { on = max(me, step(-0.008, e)); hot = me; }
  }
  // waves in the shape of the head, gone before the edge, a ring under the pointer, and the ring a tap throws
  float o = rbox(p, vec2(0.188), 0.085);
  if (on < 0.5 && halo > 0.0 && d > 0.012 && abs(p.y - 0.262) > 0.03 + step(0.17, abs(p.x))) {
    on = 0.0;
  } else if (on < 0.5 && halo > 0.0 && d > 0.012 && p.y > 0.0) {
    vec2 uv = id / n; float rim = smoothstep(0.0, 0.2, uv.x) * smoothstep(1.0, 0.8, uv.x) * smoothstep(1.0, 0.86, uv.y);
    on = step(th, pow(0.5 + 0.5 * cos((o * 5.2 - time * 0.42) * 6.2832), 5.0) * exp(-o * 2.1) * 0.34 * rim);
  }
  float near_ = shock * 0.8 + mouse.z * exp(-md * 0.09) * pow(0.5 + 0.5 * cos(md * 0.45 - time * 7.0), 3.0) * 0.4;
  if (on < 0.5 && halo > 0.0 && th < near_) { on = 1.0; hot = step(0.25, shock); }
  gl_FragColor = vec4(mix(paper, hot > 0.5 ? lit : ink, on), 1.0);
}`;
  var prog = gl.createProgram();
  [[gl.VERTEX_SHADER, 'attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }'], [gl.FRAGMENT_SHADER, FRAG]].forEach(function (t) {
    var sh = gl.createShader(t[0]); gl.shaderSource(sh, t[1]); gl.compileShader(sh); gl.attachShader(prog, sh);
    if (!gl.getShaderParameter(sh, gl.COMPILE_STATUS)) console.warn('footer: ' + gl.getShaderInfoLog(sh));
  });
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { box.style.display = 'none'; return; }
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(prog, 'p');
  gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var U = {}; ['res', 'time', 'base', 'part', 'near', 'settled', 'state', 'row', 'slide', 'run', 'paper', 'ink', 'lit', 'mouse', 'taps', 'tape', 'past'].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });
  gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  [U.tape, U.past].forEach(function (u, k) {
    gl.activeTexture(gl.TEXTURE0 + k); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture()); gl.uniform1i(u, k);
    [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER].forEach(function (f) { gl.texParameteri(gl.TEXTURE_2D, f, gl.NEAREST); });
  });

  var swatch = document.createElement('canvas').getContext('2d');
  function rgb(css) { swatch.fillStyle = '#000'; swatch.fillStyle = css; return [1, 3, 5].map(function (i) { return parseInt(swatch.fillStyle.slice(i, i + 2), 16) / 255; }); }
  var tint = {};
  function colours() { var cs = getComputedStyle(box); ['paper', 'ink', 'lit'].forEach(function (n) { tint[n] = rgb(cs.getPropertyValue('--scene-' + n).trim() || '#888888'); }); }

  // ---- time: everyone's machine until you touch it, then yours ----
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, raf = 0, seen = false, last = 0, start = performance.now();
  var mouse = [0, 0, 0], want = 0, taps = new Float32Array(16), tapped = 0, yours = false, bent = false, over = 0, clock = 0, at = 0, part = 0, run = 0, rush = 0, wait = 0, hand = null, fling = 0;
  function shared() { return (Math.max(0, Date.now() - BEGAN) / 1000 * RATE) % TOTAL; }
  function tick(dt) {
    for (var i = 0; i < SEEN; i++) if (glow[i] > 0) glow[i] = Math.max(0, glow[i] - dt * 1.1);
    for (i = 0; i < 4; i++) taps[i * 4 + 2] += dt;
    var held = hand && hand.head && performance.now() - hand.seen[0][0] > 180;   // a finger on its way up the page is not a hold
    if (held && !hand.took) { hand.took = yours = true; clock = Math.max(clock, steps); ring(mouse[0], mouse[1], 0.7); }
    rush = held ? Math.min(1, rush + dt * 1.6) : Math.max(0, rush - dt * 0.7);
    if (hand && hand.moved) { run = Math.max(0, run - dt * 3); return; }
    if (fling || wait > 0 && Math.abs(at - Math.round(at)) > 0.004) {   // let go: it coasts, then the nearest square clicks in under the head
      fling *= Math.exp(-dt * 2.6); at += fling * dt;
      if (Math.abs(fling) < 1.4) { fling = 0; at += (Math.round(at) - at) * Math.min(1, dt * 14); }
      pos = prev = Math.round(at); return;
    }
    if (wait > 0) { wait -= dt; at = pos = prev = Math.round(at); part = 1; return; }
    if (over) { over -= dt; run = Math.max(0, run - dt); if (over <= 0) { over = 0; yours = bent = false; clean(); } return; }   // it stopped: a moment to look, then back to everyone's
    if (!yours) { clock = shared(); if (clock < steps) clean(); } else clock += dt * (RATE + rush * rush * 420);
    var todo = Math.floor(clock) - steps, began = performance.now(), far = todo > 90;
    while (todo > 0 && state < 5 && performance.now() - began < 9) { var some = Math.min(todo, 40000); advance(some); todo -= some; }
    if (state > 4) { over = 5; for (i = 0; i < SEEN; i++) glow[i] = 1; ring(canvas.width / 2, canvas.height * MIDDLE, 1.6); }
    run += ((far ? 1 : rush > 0.12 ? rush : 0) - run) * Math.min(1, dt * 7);
    part = Math.min(1, (clock - steps) / 0.55); if (part < 0) part = 1;
    at = far || rush > 0.12 ? at + (pos - at) * Math.min(1, dt * 18) : prev + (pos - prev) * part * part * (3 - 2 * part);
    if (Math.abs(at - pos) > 40) at = pos;
  }
  function ring(x, y, power) { taps.set([x, y, 0, power], tapped * 4); tapped = (tapped + 1) % 4; }

  var line = box.querySelector('b'), note = box.querySelector('span'), wrote = '', INVITE = note && note.textContent;
  function caption() {
    var n = steps.toLocaleString('en-US'), a = over ? 'It stopped after ' + n + ' steps' : 'Step ' + n + (bent ? '' : ' of ' + TOTAL.toLocaleString('en-US'));
    var b = over ? 'Back to everyone\'s in a moment.' : bent ? 'You changed the tape. Now nobody knows if it stops.' : yours ? 'You hurried it.' : INVITE;
    if (line && a + b !== wrote) { wrote = a + b; line.textContent = a; note.textContent = b; }
  }

  var strip = new Uint8Array(SEEN * 2);
  function draw(now) {
    var w = Math.max(1, Math.ceil(box.clientWidth / SIDE)), h = Math.max(1, Math.ceil(box.clientHeight / SIDE));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; canvas.style.width = w * SIDE + 'px'; canvas.style.height = h * SIDE + 'px'; }
    gl.viewport(0, 0, w, h);
    var base = Math.floor(at);
    for (var c = base - 64; c < base + 64; c++) { var k = c & (SEEN - 1); strip[k * 2] = tape[c & (WIDE - 1)] * 127; strip[k * 2 + 1] = glow[k] * 255; }
    gl.activeTexture(gl.TEXTURE0); gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE_ALPHA, SEEN, 1, 0, gl.LUMINANCE_ALPHA, gl.UNSIGNED_BYTE, strip);
    if (fresh) { fresh = false; gl.activeTexture(gl.TEXTURE1); gl.texImage2D(gl.TEXTURE_2D, 0, gl.LUMINANCE, SEEN, ROWS, 0, gl.LUMINANCE, gl.UNSIGNED_BYTE, rows); }
    mouse[2] += (want - mouse[2]) * 0.12;
    gl.uniform2f(U.res, w, h); gl.uniform1f(U.time, still ? 13.2 : (now - start) / 1000 % 7500);
    gl.uniform1f(U.base, base & (SEEN - 1)); gl.uniform1f(U.part, at - base); gl.uniform1f(U.near, Math.round(at) - base); gl.uniform1f(U.settled, part);
    gl.uniform1f(U.state, state); gl.uniform1f(U.row, steps % ROWS); gl.uniform1f(U.slide, part); gl.uniform1f(U.run, Math.min(1, run));
    gl.uniform3fv(U.mouse, mouse); gl.uniform4fv(U.taps, taps); ['paper', 'ink', 'lit'].forEach(function (n) { gl.uniform3fv(U[n], tint[n]); });
    gl.drawArrays(gl.TRIANGLES, 0, 3); caption();
  }
  function loop(now) {
    var busy = hand || fling || rush || run > 0.05 || mouse[2] > 0.05;   // under a finger every frame counts; on its own 30 a second will do
    if (busy || now - last > 30) { tick(Math.min(0.1, (now - last) / 1000)); last = now; draw(now); }
    if (seen && !still) raf = requestAnimationFrame(loop);
  }
  function repaint() { colours(); draw(performance.now()); }
  function arrive() { while (steps < Math.floor(shared())) advance(Math.floor(shared()) - steps); at = pos; part = 1; }   // reduced motion: straight to the present, no race
  new IntersectionObserver(function (e) {
    seen = e[0].isIntersecting; cancelAnimationFrame(raf);
    if (seen) { colours(); last = performance.now(); if (still) { if (!yours) arrive(); draw(last); } else raf = requestAnimationFrame(loop); }
  }).observe(box);

  // ---- your hand: a swipe pulls the tape, a tap flips a square, holding the head hurries it. Up and down still scrolls the page ----
  function spot(e) { var r = box.getBoundingClientRect(), k = box.clientWidth / r.width / SIDE; return [(e.clientX - r.left) * k, canvas.height - (e.clientY - r.top) * k]; }
  function away(s) { return [(s[0] - canvas.width / 2) / canvas.height, (s[1] - canvas.height * MIDDLE) / canvas.height]; }   // from the head, in page heights
  function onHead(p) { return Math.abs(p[0]) < 0.2 && p[1] < 0.2 && p[1] > -0.2 || Math.abs(p[0]) < 0.08 && p[1] < 0 && p[1] > -0.5; }
  function after() { if (still) { glow.fill(0); draw(performance.now()); } }
  box.addEventListener('pointerdown', function (e) {
    if (e.button || hand || over) return;
    var s = spot(e), p = away(s);
    hand = { id: e.pointerId, x: s[0], at: at, head: onHead(p), moved: false, was: yours, seen: [[performance.now(), at]] };
    mouse[0] = s[0]; mouse[1] = s[1]; want = 1; fling = 0;
    box.setPointerCapture(e.pointerId);
  });
  box.addEventListener('pointermove', function (e) {
    var s = spot(e); mouse[0] = s[0]; mouse[1] = s[1]; want = 1;
    if (!hand || hand.id !== e.pointerId) return;
    if (!hand.moved && Math.abs(s[0] - hand.x) * SIDE > 7) { hand.moved = yours = bent = true; hand.head = false; hand.at = at; hand.x = s[0]; box.classList.add('held'); }
    if (!hand.moved) return;
    at = hand.at - (s[0] - hand.x) / canvas.height / STEP; pos = prev = Math.round(at);
    hand.seen.push([performance.now(), at]); if (hand.seen.length > 6) hand.seen.shift();
    after();
  });
  function up(e) {
    if (!hand || hand.id !== e.pointerId) return;
    var h = hand, s = spot(e), p = away(s), first = h.seen[0], now = performance.now();
    hand = null; box.classList.remove('held'); if (e.pointerType !== 'mouse') want = 0;
    if (h.moved) {
      var idle = now - h.seen[h.seen.length - 1][0] > 90, t = (now - first[0]) / 1000;
      fling = idle || still || t < 0.005 ? 0 : Math.max(-40, Math.min(40, (at - first[1]) / t)); wait = 0.5; clock = steps;
      if (still) at = pos = prev = Math.round(at);
    } else if (e.type === 'pointercancel') {   // the page took the finger to scroll: the machine goes back to whose it was
      if (h.took && !h.was) yours = false;
    } else if (!h.took) {   // a tap, on the head's own square as well
      ring(s[0], s[1], 1);
      if (Math.abs(p[1]) < CELL * 0.6) {
        var c = Math.floor(p[0] / STEP + at + 0.5), i = c & (WIDE - 1);
        tape[i] = tape[i] === 2 ? 1 : 2; glow[c & (SEEN - 1)] = 1; if (!yours) clock = Math.max(clock, steps); yours = bent = true;
        if (navigator.vibrate) navigator.vibrate(8);
      }
    }
    after();
  }
  box.addEventListener('pointerup', up); box.addEventListener('pointercancel', up);
  box.addEventListener('pointerleave', function () { if (!hand) want = 0; });
  // a theme switch or a resize repaints the still picture too
  new MutationObserver(repaint).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  addEventListener('resize', repaint);
  window.TapeMachine = { get: function () { return { steps: steps, state: state, pos: pos, at: at, yours: yours, bent: bent, cell: function (c) { return tape[c & (WIDE - 1)]; } }; } };   // for tests/test_footer.mjs
  repaint();
})();
