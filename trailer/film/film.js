// The trailer, drawn one frame at a time: draw(seconds) paints the whole picture, so render.py can ask for any frame.
// Every screen in it is a real capture (shots/, made by record.py and by the GitHub jobs). 120 beats to the minute, cut
// on the beat to score.py's music. Open index.html?play to watch it run.
(function () {
  var W = 1920, H = 1080, cv = document.getElementById('c'), g = cv.getContext('2d');
  // the site's palette: black and white. The only colour is the small cells of the tape, the pictures she paints and the programs she builds
  var C = { night: '#000000', dark: '#17171a', pale: '#e9e9ec', white: '#ffffff', ink: '#000000' };
  function on(c) { return c === C.night || c === C.dark ? '#fff' : C.ink; }
  function soft(c) { return on(c) === '#fff' ? 'rgba(255,255,255,.85)' : 'rgba(0,0,0,.72)'; }
  var CELL = ['#35bfb8', '#56a3e8', '#ff9a3d', '#f47a6a', '#f8d03c'], FONT = '"Samantha Sans"', BIG = '"Samantha Display", ' + FONT;
  var NAMES = ['wiki-01', 'wiki-02', 'wiki-03', 'py-01', 'py-02', 'draw-fox', 'draw-reef', 'draw-light', 'windows', 'linux', 'mac', 'ios', 'android', 'android-ask', 'jt'], pic = {}, ART = 16;
  // the programs she built, a second of each: [clip in web/reel/code, what to call it]. render.py cuts the frames out of the clips
  var BUILT = [['1-go', 'Go'], ['2-c', 'C'], ['3-awk', 'awk'], ['6-cube', 'JavaScript'], ['7-storm', 'Swift'], ['4-glim', 'A new language'], ['5-nand', 'NAND gates']], TAKE = 15;
  var clamp = function (x, a, b) { return Math.max(a === undefined ? 0 : a, Math.min(b === undefined ? 1 : b, x)); };
  var ease = function (x) { x = clamp(x); return x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2; };
  var out = function (x) { return 1 - Math.pow(1 - clamp(x), 4); };
  var pop = function (x) { x = clamp(x); return x === 0 ? 0 : 1 + 2.2 * Math.pow(x - 1, 3) + 1.2 * Math.pow(x - 1, 2); };
  var mix = function (a, b, x) { return a + (b - a) * x; };

  function fill(c) { g.fillStyle = c; g.fillRect(0, 0, W, H); }
  function box(x, y, w, h, r) { g.beginPath(); g.roundRect(x, y, w, h, r); }
  function font(size, weight) { var big = size > 60 && (weight || 600) === 600; g.font = (weight || 600) + ' ' + size + 'px ' + (big ? BIG : FONT); g.letterSpacing = -size * (big ? .014 : .008) + 'px'; }
  function text(s, x, y, size, color, align, weight) { font(size, weight); g.fillStyle = color || '#fff'; g.textAlign = align || 'center'; g.textBaseline = 'alphabetic'; g.fillText(s, x, y); }

  // a picture seen by a camera: which part of it fills the screen, [centre x, centre y, width], in 1280-wide page points
  function camera(im, from, to, p, base, colour) {
    var s = (im.naturalWidth || im.width) / (base || 1280), c = [0, 1, 2].map(function (i) { return mix(from[i], to[i], p); });
    var w = c[2] * s, h = w * H / W, x = c[0] * s - w / 2, y = c[1] * s - h / 2;
    x = clamp(x, 0, Math.max(0, im.width - w)); y = clamp(y, 0, Math.max(0, im.height - h));
    g.imageSmoothingQuality = 'high'; if (!colour) g.filter = 'grayscale(1)'; g.drawImage(im, x, y, w, h, 0, 0, W, H); g.filter = 'none';
    return function (px, py) { return [(px * s - x) * W / w, (py * s - y) * H / h]; };
  }

  // the machine from the icon, as wide as the screen. u is one icon unit, (cx, top) the middle of the head
  function machine(cx, top, u, step, look) {
    var X = function (v) { return cx + (v - 32) * u; }, Y = function (v) { return top + (v - 8) * u; };
    var body = new Path2D(); body.rect(0, Y(11.5), W, 18 * u); body.roundRect(X(22), Y(8), 20 * u, 44 * u, 4.5 * u);
    if (look.art) { g.save(); g.clip(body); g.drawImage(look.art, 0, 0, W, H); g.restore(); return; }
    g.fillStyle = '#fff'; g.fill(body);
    var gap = 17.5 * u, size = 12 * u, at = Math.floor(step), go = ease(clamp((step - at) * 2.2)), n = Math.ceil(W / gap / 2) + 2;
    for (var i = -n; i <= n; i++) {
      var k = i - go, grow = clamp(1 - Math.abs(k)), s = size * (1 + .28 * grow) * (look.cells === undefined ? 1 : pop(look.cells * 6 - Math.abs(i))), col = CELL[(((i + at + 2) % 5) + 5) % 5];
      if (s <= 0) continue;
      g.fillStyle = col; box(cx + k * gap - s / 2, Y(20.5) - s / 2, s, s, s * .25); g.fill();
    }
    // the head's own frame around the cell it is reading
    g.strokeStyle = C.ink; g.lineWidth = Math.max(2, .55 * u); box(X(22), Y(8), 20 * u, 25 * u, 4.5 * u);
    if (look.frame) g.stroke();
  }

  // what you say to her, typed, in the white bar the site uses
  var BARE = /bare/.test(location.search);   // the hero loop: her screen only, the page types the words itself
  function say(words, t, y, tint) {
    if (BARE) return;
    if (t < 0) return;
    var up = out(t / .3), shown = words.slice(0, Math.floor(clamp((t - .15) * 34, 0, words.length))), size = 46;
    font(size, 500); var w = Math.min(W - 160, g.measureText(words).width + 150), x = (W - w) / 2; y = y + (1 - up) * 180;
    g.fillStyle = tint || 'rgba(0,0,0,.28)'; box(x + 10, y + 10, w, 104, 30); g.fill();
    g.fillStyle = '#fff'; box(x, y, w, 104, 30); g.fill(); g.strokeStyle = C.ink; g.lineWidth = 5; g.stroke();
    text(shown, x + 48, y + 68, size, C.ink, 'left', 500);
    if (shown.length < words.length || t % 1 < .5) { font(size, 500); g.fillStyle = C.ink; g.fillRect(x + 54 + g.measureText(shown).width, y + 28, 5, 50); }
  }
  // what she says back, on a solid colour tile
  function answer(big, small, t, color, y) {
    if (BARE) return;
    if (t < 0) return;
    font(92); var w = g.measureText(big).width; font(38, 500); w = Math.max(w, g.measureText(small).width) + 110;
    var k = pop(t / .28), x = 90; y = y || 740; g.save(); g.translate(x, y + 230); g.scale(k, k); g.translate(-x, -y - 230);
    g.fillStyle = 'rgba(0,0,0,.28)'; box(x + 12, y + 12, w, 230, 34); g.fill(); g.fillStyle = color; box(x, y, w, 230, 34); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 4; g.stroke();
    text(big, x + 52, y + 118, 92, on(color), 'left'); text(small, x + 54, y + 182, 38, soft(color), 'left', 500); g.restore();
  }
  function pointer(from, to, p, press) {
    var x = mix(from[0], to[0], ease(p)), y = mix(from[1], to[1], ease(p));
    if (press > 0 && press < 1) { g.strokeStyle = C.ink; g.lineWidth = 9 * (1 - press); g.beginPath(); g.arc(x, y, 20 + 90 * out(press), 0, 7); g.stroke(); }
    g.save(); g.translate(x, y); var s = press > 0 && press < .3 ? 2.5 : 2.9; g.scale(s, s); g.beginPath();
    [[0, 0], [0, 21], [5, 16.5], [8.4, 24], [12, 22.4], [8.7, 15], [15.4, 14.6]].forEach(function (q, i) { g[i ? 'lineTo' : 'moveTo'](q[0], q[1]); }); g.closePath();
    g.fillStyle = C.ink; g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 2; g.lineJoin = 'round'; g.stroke(); g.restore();
  }
  function label(s, t, color) {   // the name of a thing, bottom left
    font(120); var w = g.measureText(s).width + 110, x = 80, y = 830 + (1 - out(t / .22)) * 260;
    g.fillStyle = C.ink; box(x + 12, y + 12, w, 176, 36); g.fill(); g.fillStyle = color; box(x, y, w, 176, 36); g.fill(); g.strokeStyle = '#fff'; g.lineWidth = 6; g.stroke(); text(s, x + 54, y + 128, 120, on(color), 'left');
  }
  function spoken(lines, words, t, y, size, ground) {   // her words, each as she says it
    var k = 0; lines.forEach(function (line, i) {
      font(size); g.textAlign = 'left'; var x = (W - g.measureText(line).width) / 2;
      line.split(' ').forEach(function (w) {
        var at = words[k++], a = clamp((t - at) / .12); font(size); var full = g.measureText(w + ' ').width;
        if (a > 0) { g.globalAlpha = a; text(w, x, y + i * size * 1.12 + (1 - out((t - at) / .3)) * 34, size, on(ground || C.night), 'left'); g.globalAlpha = 1; }
        x += full;
      });
    });
  }
  function slab(p, color) { if (p > 0 && p < 1) { var x = mix(-W * 1.15, W * 1.15, ease(p)); g.fillStyle = color; g.fillRect(x, 0, W * 1.1, H); } }

  var LANG = [['Español', 'abre la calculadora', 'Abrí Calculadora.', C.pale], ['Français', 'quelle heure est-il à Londres', 'Il est 04:14 à Londres.', C.night], ['Deutsch', 'wie ist das Wetter in Berlin', 'Leichter Regen, 5 °C.', C.white],
    ['Português', 'que horas são em Tóquio', 'São 13:14 em Tóquio.', C.dark], ['Italiano', 'quanto fa 17 per 23', '391', C.pale], ['English', 'flip 3 coins', 'Heads, tails, heads.', C.night]];

  // [beats, painter(t seconds into it, p 0 to 1)]
  var SHOTS = [
    [8, function (t) {   // the mark, and sixteen pictures through it
      var k = Math.min(ART - 1, Math.floor(t / .25)); fill(C.night); var z = 1 + t * .035; g.save(); g.translate(W / 2, H * .45); g.scale(z, z); g.translate(-W / 2, -H * .45);
      machine(W / 2, 150, 17.5, 0, { art: pic['art' + k] }); g.restore();
    }],
    [4, function (t) { fill(C.night); machine(W / 2, 150, 17.5, t * 2, { cells: clamp(t / .7) }); }],
    [8, function (t) {   // she says who she is
      fill(C.night); var p = ease(t / .6); machine(W / 2, mix(150, 96, p), mix(17.5, 9.4, p), t * 2, {});
      spoken(["Hi. I'm Samantha,", 'and I live on your computer.'], [.2, .85, 1.1, 1.95, 2.1, 2.2, 2.45, 2.65, 2.9], t, 760, 138);
    }],
    [10, function (t) {   // a real website, by request
      var see = camera(pic['wiki-01'], [640, 270, 960], [640, 306, 760], ease(t / 4)); say('open wikipedia.org, search for Alan Turing and tell me when he was born', t - .7, 900);
      if (t > 3.4) pointer([1500, 1160], see(560, 372), (t - 3.4) / 1.3, (t - 4.75) * 4);
    }],
    [4, function (t) {
      var im = pic['wiki-01'], see = camera(im, [640, 306, 760], [640, 326, 640], ease(t / 2)), typed = clamp((t - .15) / .9), a = see(418, 335), b = see(mix(418, 520, typed), 385);
      g.save(); g.beginPath(); g.rect(a[0], a[1], b[0] - a[0], b[1] - a[1]); g.clip(); camera(pic['wiki-02'], [640, 306, 760], [640, 326, 640], ease(t / 2)); g.restore();
      pointer(see(560, 372), see(837, 362), (t - 1.1) / .5, (t - 1.65) * 4);
    }],
    [8, function (t) { camera(pic['wiki-03'], [716, 226, 700], [748, 234, 610], ease((t - .5) / 1.5)); answer('Born 23 June 1912', 'Maida Vale, London, from Wikipedia', t - 2, C.night); }],
    [6, function (t) {
      var see = camera(pic['py-01'], [640, 228, 800], [560, 228, 760], ease(t / 3)); say('open python.org, click Downloads and tell me the latest version', t - .1, 900); pointer([1500, 1160], see(363, 190), (t - 1.6) / .8, (t - 2.45) * 4);
    }],
    [6, function (t) { camera(pic['py-02'], [600, 330, 1080], [470, 400, 800], ease(t / 1.4)); answer('Python 3.15.3', 'out 8 December 2026, from python.org', t - .8, C.night); }],
    [6, function (t) {   // the words appear as she types them: white over the rest, and a cursor
      var see = camera(pic.windows, [800, 450, 1500], [500, 250, 860], ease(t / 2.2), pic.windows.width), n = Math.floor(clamp((t - .7) / 1.5) * 44), a = see(90 + n * 8, 129), b = see(446, 148);
      if (n < 44) { g.fillStyle = '#fff'; g.fillRect(a[0], a[1], b[0] - a[0], b[1] - a[1]); g.fillStyle = '#111'; g.fillRect(a[0], a[1], 3, b[1] - a[1]); }
      say('in notepad, type "Hello from Samantha. She typed this herself."', t - .1, 900);
    }],
    [8, function (t) {   // she asks
      fill(C.dark); var im = pic['android-ask'], w = 860, k = w / im.width, p = out((t - 1.35) / .6), x = 960 + (1 - p) * 1000, y = -330;
      if (t < 1.35) { spoken(['I always ask first.'], [.2, .45, .85, 1.0], t, 610, 210); return; }
      text('I always', 110, 520, 170, '#fff', 'left'); text('ask first.', 110, 710, 170, '#fff', 'left');
      g.save(); box(x, y, w, im.height * k, 150); g.clip(); g.drawImage(im, x, y, w, im.height * k); g.restore();
      pointer([700, 1000], [x + 730 * k, y + 1358 * k], (t - 2) / .7, (t - 2.75) * 4);
    }],
    [2, function (t, p) { camera(pic['draw-fox'], [512, 470, 1000], [512, 440, 900], p, 1024, true); say('draw a fox in the snow', t + .6, 900); }],
    [3, function (t, p) { camera(pic['draw-reef'], [512, 512, 1000], [512, 540, 860], p, 1024, true); say('a coral reef full of bright fish', t + .8, 900); }],
    [3, function (t, p) { camera(pic['draw-light'], [512, 560, 1000], [512, 500, 860], p, 1024, true); say('a lighthouse at dusk', t + .8, 900); }]
  ].concat(LANG.map(function (l) {
    return [2, function (t) { fill(l[3]); text(l[0], 110, 190, 60, soft(l[3]), 'left', 500); font(150); var w = g.measureText(l[1]).width, s = Math.min(1, 1700 / w); text(l[1], 110, 560, 150 * s, on(l[3]), 'left'); if (t > .34) { g.save(); g.translate((1 - out((t - .34) / .25)) * 80, 0); text(l[2], 110, 560 + 190 * s + 30, 104, on(l[3]), 'left', 500); g.restore(); } }];
  }), [
    [4, function (t) { fill(C.night); spoken(['I build things.'], [.15, .4, .65], t, 560, 230); if (t > .9) { g.globalAlpha = clamp((t - .9) / .3); text('In samantha code, with a big hosted model.', W / 2, 720, 60, soft(C.night), 'center', 500); g.globalAlpha = 1; } }]
  ], BUILT.map(function (b) {   // each program as it runs, on hard square pixels
    return [2, function (t) { g.imageSmoothingEnabled = false; g.drawImage(pic[b[0] + '-' + Math.min(TAKE - 1, Math.floor(t * TAKE))], 0, 0, W, H); g.imageSmoothingEnabled = true; label(b[1], t, C.white); }];
  }), [
    [2, function (t, p) { fill(C.night); var im = pic.mac, w = 1360 + p * 50, h = w * im.height / im.width, x = W / 2 - w / 2, y = H / 2 - h / 2; g.save(); box(x + 16, y + 16, w, h, 26); g.fillStyle = C.ink; g.fill(); box(x, y, w, h, 26); g.clip(); g.filter = 'grayscale(1)'; g.drawImage(im, x, y, w, h); g.filter = 'none'; g.restore(); label('Mac', t, C.white); }],
    [2, function (t, p) { fill(C.pale); var im = pic.ios, w = 720 + p * 40, h = w * im.height / im.width; g.save(); box(W / 2 - w / 2 + 14, 74, w, h, 90); g.fillStyle = C.ink; g.fill(); box(W / 2 - w / 2, 60, w, h, 90); g.save(); g.clip(); g.filter = 'grayscale(1)'; g.drawImage(im, W / 2 - w / 2, 60, w, h); g.filter = 'none'; g.restore(); g.restore(); label('iPhone', t, C.white); }],
    [2, function (t, p) { fill(C.night); var im = pic.android, w = 720 + p * 40, h = w * im.height / im.width; g.save(); box(W / 2 - w / 2, 60, w, h, 70); g.clip(); g.drawImage(im, W / 2 - w / 2, 60, w, h); g.restore(); label('Android', t, C.white); }],
    [2, function (t, p) { camera(pic.windows, [960, 540, 1920], [960, 540, 1800], p, pic.windows.width); label('Windows', t, C.white); }],
    [2, function (t, p) { camera(pic.linux, [pic.linux.width / 2, pic.linux.height / 2, pic.linux.width], [pic.linux.width / 2, pic.linux.height / 2, pic.linux.width * .94], p, pic.linux.width); label('Linux', t, C.white); }],
    [2, function (t, p) { camera(pic.jt, [500, 340, 1000], [500, 350, 940], p, 1000); label('Joshua Tree', t, C.white); }],
    [2.3, function (t) { fill(C.night); spoken(['Free.'], [.1], t, 650, 340); }],
    [2.1, function (t) { fill(C.pale); spoken(['Private.'], [.02], t, 650, 340, C.pale); }],
    [2.6, function (t) { fill(C.white); spoken(['Yours.'], [.02], t, 650, 340, C.white); }],
    [8, function (t) {   // the icon lands on the tape, and the name
      fill(C.night); var k = pop(t / .35), s = 430 * k, im = pic.icon; g.globalAlpha = 1;
      var tape = out((t - .1) / .8); g.save(); g.beginPath(); g.rect(W / 2 - W / 2 * tape, 0, W * tape, H); g.clip(); g.fillStyle = '#fff'; g.fillRect(0, 226, W, 168);
      for (var i = -9; i <= 9; i++) { var x = W / 2 + i * 150 - (ease(clamp((t % .5) * 2.4)) + Math.floor(t / .5)) * 150 % 750, y = 310; for (var j = 0; j <= 1; j++) { g.fillStyle = CELL[(((i + j * 5) % 5) + 5) % 5]; box(x + j * 2850 - 54, y - 54, 108, 108, 27); if (j === 0 || i < -4) g.fill(); } } g.restore();
      g.drawImage(im, W / 2 - s / 2, 310 - s / 2, s, s);
      g.globalAlpha = clamp((t - .5) / .4); text('Turing', W / 2, 770 + (1 - out((t - .5) / .6)) * 40, 220); g.globalAlpha = clamp((t - 1.2) / .5); text('turing.jaybulb.com', W / 2, 900, 66, C.pale, 'center', 500); g.globalAlpha = 1;
      var end = clamp((t - 3.3) / .7); if (end) { g.globalAlpha = end; fill('#000'); g.globalAlpha = 1; }
    }]
  ]);
  var at = 0, CUT = SHOTS.map(function (s) { var a = at; at += s[0] * .5; return a; });
  window.SECONDS = at;
  window.draw = function (sec) {
    var i = CUT.length - 1; while (i && sec < CUT[i] - 1e-6) i--;
    g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; var len = SHOTS[i][0] * .5, t = sec - CUT[i]; SHOTS[i][1](t, clamp(t / len));
  };
  window.frame = function (sec) { window.draw(sec); return cv.toDataURL('image/jpeg', .93).slice(23); };
  function load(key, src, spare) { return new Promise(function (ok, no) { var im = new Image(); im.onload = function () { pic[key] = im; im.decode().then(ok, ok); }; im.onerror = function () { if (!spare) return no(new Error(src)); var c = document.createElement('canvas'), x = c.getContext('2d'); c.width = 1920; c.height = 1080; x.fillStyle = C.night; x.fillRect(0, 0, 1920, 1080); x.fillStyle = '#8a8a90'; x.font = '500 60px ' + FONT; x.textAlign = 'center'; x.fillText(spare, 960, 400); pic[key] = c; ok(); }; im.src = src; }); }
  var jobs = NAMES.map(function (n) { return load(n, 'shots/' + n + '.webp', 'picture on its way: ' + n); }); for (var i = 0; i < ART; i++) jobs.push(load('art' + i, 'art/' + i + '.webp')); BUILT.forEach(function (b) { for (var f = 0; f < TAKE; f++) jobs.push(load(b[0] + '-' + f, 'frames/' + b[0] + '-' + f + '.jpg', 'program on its way: ' + b[1])); }); jobs.push(load('icon', '../../web/samantha-logo.png'));
  window.ready = Promise.all(jobs.concat(['400', '500', '600'].map(function (w) { return document.fonts.load(w + ' 80px ' + FONT); }).concat([document.fonts.load('600 80px "Samantha Display"')]))).then(function () { return SECONDS; });
  if (/play/.test(location.search)) window.ready.then(function () { var a = performance.now(); (function go(n) { draw(((n - a) / 1000) % SECONDS); requestAnimationFrame(go); })(a); });
})();
