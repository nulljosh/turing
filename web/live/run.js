// Runs one of her programs (web/built) in a background thread and turns what it prints into pixels. A program draws in a
// 160x45 terminal with half blocks, so every cell is two pixels: 160 by 90. web/live.js puts them on a canvas.
'use strict';
(function () {   // nothing of the runner's may be global: her programs declare their own W, H, t and last
var W = 160, H = 90, px = new Uint8ClampedArray(W * H * 4), x = 0, y = 0, fg = [255, 255, 255], bg = [0, 0, 0], tail = '';

function dot(cx, cy, c) {
  if (cx < 0 || cx >= W || cy < 0 || cy >= H) return;
  var i = (cy * W + cx) * 4;
  px[i] = c[0]; px[i + 1] = c[1]; px[i + 2] = c[2]; px[i + 3] = 255;
}
function colour(p) {
  for (var i = 0; i < p.length; i++) {
    if (p[i] === 0) { fg = [255, 255, 255]; bg = [0, 0, 0]; }
    else if ((p[i] === 38 || p[i] === 48) && p[i + 1] === 2) { var c = [p[i + 2], p[i + 3], p[i + 4]]; if (p[i] === 38) fg = c; else bg = c; i += 4; }
  }
}
// what a terminal would do with it: move, colour, and draw half blocks. A write can stop in the middle of a command.
function feed(text) {
  var s = tail + text, i = 0, drew = false;
  tail = '';
  while (i < s.length) {
    var ch = s[i];
    if (ch === '\x1b') {
      var m = /^\x1b\[([0-9;?]*)([A-Za-z])/.exec(s.slice(i, i + 48));
      if (!m) { if (s.length - i < 48) { tail = s.slice(i); break; } i++; continue; }
      var p = m[1].split(';').map(Number);
      if (m[2] === 'm') colour(p); else if (m[2] === 'H') { y = (p[0] || 1) - 1; x = (p[1] || 1) - 1; }
      i += m[0].length; continue;
    }
    if (ch === '\n') { y++; x = 0; } else if (ch === '\r') x = 0;
    else {
      var top = bg, bottom = bg;
      if (ch === '▀') top = fg; else if (ch === '▄') bottom = fg; else if (ch === '█') top = bottom = fg;
      dot(x, y * 2, top); dot(x, y * 2 + 1, bottom); x++; drew = true;
    }
    i++;
  }
  if (drew) { var out = px.slice(); postMessage({ frame: out.buffer }, [out.buffer]); }
}
function done() { postMessage({ done: true }); }

self.onmessage = function (e) {
  var job = e.data;
  if (job.scene) {   // one of her own coder's animations (web/hers): it defines draw(t, set), twenty frames a second, black before each
    importScripts(job.scene);
    var n = 0, blank = new Uint8ClampedArray(px.length);
    for (var k = 3; k < blank.length; k += 4) blank[k] = 255;
    var set = function (cx, cy, r, g, b) { dot(Math.floor(cx), Math.floor(cy), [r, g, b]); };
    setInterval(function () { px.set(blank); draw(n++ / 20, set); var out = px.slice(); postMessage({ frame: out.buffer }, [out.buffer]); }, 50);
    return;
  }
  if (job.js) {   // her JavaScript runs as she wrote it, with just enough of node around it
    self.process = { argv: ['node', job.js].concat(job.args), stdout: { write: feed }, on: function () {}, exit: function () { done(); close(); } };
    importScripts(job.js);
    return;
  }
  importScripts('wasm_exec.js');   // her Go, built for the browser by scripts/build_live.sh
  var go = new self.Go(), text = new TextDecoder();
  go.argv = [job.wasm].concat(job.args);
  self.fs.writeSync = function (fd, buf) { if (fd === 1) feed(text.decode(buf, { stream: true })); return buf.length; };
  self.fs.write = function (fd, buf, offset, length, position, callback) { this.writeSync(fd, buf.subarray(offset, offset + length)); callback(null, length); };
  go.exit = done;
  fetch(job.wasm).then(function (r) { return r.arrayBuffer(); }).then(function (b) { return WebAssembly.instantiate(b, go.importObject); })
    .then(function (made) { return go.run(made.instance); }).catch(function (err) { postMessage({ failed: String(err) }); });
};
})();
