/* The footer's Turing machine, the T of her icon in one ink: every square is wholly ink or wholly paper. The tape steps through
   the head, one or two forward and now and then one back; each cell it leaves is written, a solid one or an empty nought,
   and thin arcs reach back to the cells it is paying attention to. Dots lean away from the pointer. 30 pictures a second,
   only while on screen; one still picture with reduced motion; hidden without WebGL. */
(function () {
  var box = document.querySelector('.foot-scene'), canvas = box && box.querySelector('canvas');
  var gl = canvas && canvas.getContext('webgl', { antialias: false, alpha: false });
  if (!gl) { if (box) box.style.display = 'none'; return; }
  var SIDE = 3;   // css pixels to a square
  var FRAG = `
precision highp float;
uniform vec2 res; uniform float time; uniform vec3 paper; uniform vec3 ink; uniform vec3 lit; uniform vec3 mouse;
float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float b2(vec2 a) { a = floor(a); return fract(a.x / 2.0 + a.y * a.y * 0.75); }
float b8(vec2 a) { return b2(0.25 * a) * 0.0625 + b2(0.5 * a) * 0.25 + b2(a); }   // Bayer's 8 by 8, without a table
float rbox(vec2 p, vec2 half_, float r) { vec2 q = abs(p) - half_ + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
// where the head stands after k steps: forward, forward, back, forward, then on. far is the furthest it has been
float pos(float k) { float m = mod(k, 5.0); return 3.0 * floor(k / 5.0) + (m < 0.5 ? 0.0 : m < 1.5 ? 1.0 : m < 2.5 ? 2.0 : m < 3.5 ? 1.0 : 2.0); }
float far(float k) { float m = mod(k, 5.0); return 3.0 * floor(k / 5.0) + min(m, 2.0); }
void main() {
  vec2 id = floor(gl_FragCoord.xy), n = res;
  float th = b8(id) + 0.008;
  vec2 m = (id + 0.5) - mouse.xy; float md = length(m), push = mouse.z * exp(-md * md / 220.0);
  vec2 p = (id + 0.5 - vec2(n.x * 0.5, n.y * 0.56)) / n.y - push * normalize(m + 0.001) * 0.03;   // the head is the middle, the page is 1 tall
  float beat = time / 1.5, k = floor(beat), f = fract(beat), go = smoothstep(0.0, 0.42, f);
  float at = mix(pos(k), pos(k + 1.0), go), near = f > 0.42 ? pos(k + 1.0) : pos(k), done = f > 0.42 ? far(k + 1.0) : far(k);
  float C = 0.225, S = 0.285;                       // a cell, and the step from one to the next
  float x = p.x / S + at, i = floor(x + 0.5);       // which cell this square is over
  vec2 q = vec2((x - i) * S, p.y);
  float d = rbox(q, vec2(C * 0.5), 0.055), on = 0.0, hot = 0.0;
  float edge = 1.0 - smoothstep(0.0, 0.004, abs(d + 0.008) - 0.008);
  float one = step(0.5, hash(vec2(i, 7.0)));
  bool here = abs(i - near) < 0.5;
  float written = step(i, done) * (here ? step(0.42, f) : 1.0);
  if (d < 0.0) {
    float wait = step(th, 0.20 + 0.08 * sin(time * 0.8 + i));                                    // not read yet: a light tint
    float one_ = 1.0, nought = step(-0.028, d);
    on = max(edge, written > 0.5 ? mix(nought, one_, one) : wait);
    if (here) { hot = 1.0; on = max(edge, step(th, 0.62 + 0.38 * smoothstep(0.42, 0.7, f) - 0.2 * sin(time * 2.0 + p.y * 14.0))); }
  }
  // the page darkens toward both ends of the tape, so it runs off and does not stop
  float ends = smoothstep(0.0, 0.10, id.x / n.x) * smoothstep(1.0, 0.90, id.x / n.x);
  on *= step(th, ends * 1.1);
  // the head: a thick ring and the stem under it, which is the T
  float ring = max(rbox(p, vec2(0.188), 0.085), -rbox(p, vec2(0.140), 0.060));
  float stem = rbox(p - vec2(0.0, -0.335), vec2(0.072, 0.165), 0.036);
  float head = min(ring, stem);
  float halo = min(rbox(p, vec2(0.206), 0.10), rbox(p - vec2(0.0, -0.335), vec2(0.090, 0.183), 0.05));
  if (halo < 0.0 && rbox(p, vec2(0.140), 0.060) > 0.0) { on = 0.0; hot = 0.0; }
  if (head < 0.0) {
    float light = sin(p.x * 9.0 + p.y * 7.0 - time * 1.1);
    on = max(step(-0.010, head), step(th, 0.93 - 0.24 * light + push * 0.4)); hot = 0.0;
  }
  // attention: arcs from the head back to three earlier cells, drawn once it has landed
  if (p.y > 0.215 && halo > 0.0 || p.y > 0.215) {
    for (int a = 0; a < 3; a++) {
      float back = 1.0 + float(a) + floor(hash(vec2(near, float(a))) * 2.0), w = back * S * 0.5;
      vec2 e = (p - vec2(-w - (at - near) * S, 0.215)) / vec2(w, 0.055 + 0.043 * back);
      float r = abs(length(e) - 1.0) * min(w, 0.055 + 0.043 * back), along = (atan(e.y, -e.x)) / 3.1416;   // 0 at the far cell, 1 at the head
      float drawn = step(1.0 - smoothstep(0.42, 0.85, f), along);
      on = max(on, step(r, 0.0052) * drawn * step(th, 0.95 - 0.2 * float(a)));
    }
  }
  // waves in the shape of the head, gone before the edge, and a ring under the pointer
  float o = rbox(p, vec2(0.188), 0.085);
  if (on < 0.5 && halo > 0.0 && d > 0.012) {
    vec2 uv = id / n; float rim = smoothstep(0.0, 0.2, uv.x) * smoothstep(1.0, 0.8, uv.x) * smoothstep(0.0, 0.14, uv.y) * smoothstep(1.0, 0.86, uv.y);
    float wave = pow(0.5 + 0.5 * cos((o * 5.2 - time * 0.42) * 6.2832), 5.0) * exp(-o * 2.1) * 0.34;
    float ripple = mouse.z * exp(-md * 0.09) * pow(0.5 + 0.5 * cos(md * 0.45 - time * 7.0), 3.0) * 0.5;
    on = step(th, (wave + ripple) * rim);
  }
  gl_FragColor = vec4(mix(paper, hot > 0.5 ? lit : ink, on), 1.0);
}`;
  var prog = gl.createProgram();
  [[gl.VERTEX_SHADER, 'attribute vec2 p; void main() { gl_Position = vec4(p, 0.0, 1.0); }'], [gl.FRAGMENT_SHADER, FRAG]].forEach(function (t) {
    var sh = gl.createShader(t[0]); gl.shaderSource(sh, t[1]); gl.compileShader(sh); gl.attachShader(prog, sh);
  });
  gl.linkProgram(prog);
  if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) { box.style.display = 'none'; return; }
  gl.useProgram(prog);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(prog, 'p');
  gl.enableVertexAttribArray(loc); gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var U = {}; ['res', 'time', 'paper', 'ink', 'lit', 'mouse'].forEach(function (n) { U[n] = gl.getUniformLocation(prog, n); });

  var swatch = document.createElement('canvas').getContext('2d');
  function rgb(css) { swatch.fillStyle = '#000'; swatch.fillStyle = css; return [1, 3, 5].map(function (i) { return parseInt(swatch.fillStyle.slice(i, i + 2), 16) / 255; }); }
  var tint = {};
  function colours() { var cs = getComputedStyle(box); ['paper', 'ink', 'lit'].forEach(function (n) { tint[n] = rgb(cs.getPropertyValue('--scene-' + n).trim() || '#888888'); }); }
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, raf = 0, seen = false, last = 0, start = performance.now(), mouse = [0, 0, 0], want = 0;
  function draw(now) {
    var w = Math.max(1, Math.ceil(box.clientWidth / SIDE)), h = Math.max(1, Math.ceil(box.clientHeight / SIDE));
    if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; canvas.style.width = w * SIDE + 'px'; canvas.style.height = h * SIDE + 'px'; }
    gl.viewport(0, 0, w, h);
    mouse[2] += (want - mouse[2]) * 0.12;
    gl.uniform2f(U.res, w, h); gl.uniform1f(U.time, still ? 13.2 : (now - start) / 1000 % 7500);
    gl.uniform3fv(U.mouse, mouse); ['paper', 'ink', 'lit'].forEach(function (n) { gl.uniform3fv(U[n], tint[n]); });
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }
  function loop(now) { if (now - last > 30) { last = now; draw(now); } if (seen && !still) raf = requestAnimationFrame(loop); }
  function repaint() { colours(); draw(performance.now()); }
  new IntersectionObserver(function (e) { seen = e[0].isIntersecting; cancelAnimationFrame(raf); if (seen) { colours(); raf = requestAnimationFrame(loop); } }).observe(box);
  box.addEventListener('pointermove', function (e) { var r = box.getBoundingClientRect(); var k = box.clientWidth / r.width / SIDE; mouse[0] = (e.clientX - r.left) * k; mouse[1] = canvas.height - (e.clientY - r.top) * k; want = 1; });
  box.addEventListener('pointerleave', function () { want = 0; });
  // a theme switch or a resize repaints the still picture too
  new MutationObserver(repaint).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
  addEventListener('resize', repaint);
  repaint();
})();
