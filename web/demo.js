// The landing page demo. samantha.js decides what a sentence means, this file
// is the Mac it happens on. A web page cannot touch a visitor's computer, so
// the desk up top is a stand-in, and everything a browser can really do, it
// really does: speech, weather, timers, sound, the logo, the lookups.
(function () {
  var S = window.Samantha;
  var $ = function (id) { return document.getElementById(id); };
  var transcript = $('chat-transcript'), input = $('chat-input'), space = $('desk-space'), statusEl = $('chat-status');
  var reduceMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var typing = reduceMotion ? 0 : 0.24;  // characters per millisecond, about 4 a frame at 60Hz
  var isLive = false, busy = false, rush = false, queued = null, lastUser = 0, pending = null, lastCommand = null;
  var LOCAL = 'http://localhost:8127/v1/chat/completions';

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text != null) e.textContent = text;
    return e;
  }
  function load(key) { try { return JSON.parse(localStorage.getItem('samantha-' + key)) || []; } catch (e) { return []; } }
  function save(key, val) { try { localStorage.setItem('samantha-' + key, JSON.stringify(val.slice(-20))); } catch (e) {} }

  var desk = { volume: 50, playing: false, track: 0, notes: load('notes'), reminders: load('reminders'), tab: null,
               clipboard: 'turing.jaybulb.com', timerEnd: 0 };

  // ---- the desktop ----
  // hosts that allow being framed, each tried in a real Chromium (curl headers missed Hacker News, which refuses). GitHub, YouTube, Reddit, HN and most others refuse.
  var FRAMEABLE = /^(?:www\.)?(?:(?:[a-z-]+\.)?wikipedia\.org|heyitsmejosh\.com|example\.com|lobste\.rs|text\.npr\.org|info\.cern\.ch|archive\.org|gutenberg\.org|openlibrary\.org|xkcd\.com|wiby\.me)$/i;
  // the display is display.js. It belongs to no system: on a real computer she runs on Mac, Windows, Linux and Joshua Tree,
  // and this page only shows what she does
  var L = window.SamanthaLangs, N = window.SamanthaNavigate;
  var K = { el: el, desk: desk, space: space, shown: function () { Stage.shown(); } };
  var Stage = window.SamanthaStage || { yours: function () {}, busy: function () {}, live: function () {}, shown: function () {} };   // hero.js: whose turn it is, yours or the film's
  var D = null;
  function art(name, svg) { D.show('art', name, function (b) { b.appendChild(svg.cloneNode(true)); }); }

  function paintBar() {
    $('desk-vol-fill').style.width = desk.volume + '%';
    $('desk-vol').textContent = desk.volume === 0 ? 'Muted' : 'Vol ' + desk.volume;
    $('desk-music').textContent = desk.playing ? 'Playing: ' + TRACKS[desk.track][0] : '';
    $('desk-clock').textContent = new Date().toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' });
    var left = Math.max(0, Math.ceil((desk.timerEnd - Date.now()) / 1000));
    $('desk-timer').textContent = desk.timerEnd ? 'Timer ' + Math.floor(left / 60) + ':' + ('0' + left % 60).slice(-2) : '';
  }

  // ---- sound: three little loops, so play, pause, skip and volume are audible ----
  var TRACKS = [['Arpeggio in C', [261.6, 329.6, 392, 523.3]], ['Minor Loop', [220, 261.6, 329.6, 440]], ['Fifths', [196, 293.7, 392, 293.7]]];
  var audio = null, gain = null, beat = 0, step = 0;
  function tick() {
    if (!desk.playing || !audio) return;
    var t = audio.currentTime, o = audio.createOscillator(), g = audio.createGain();
    o.type = 'triangle';
    o.frequency.value = TRACKS[desk.track][1][step++ % 4];
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(0.22, t + 0.02);
    g.gain.exponentialRampToValueAtTime(0.0001, t + 0.28);
    o.connect(g); g.connect(gain); o.start(t); o.stop(t + 0.3);
  }
  function sound(on) {
    clearInterval(beat);
    if (!on) return;
    var AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    if (!audio) { audio = new AC(); gain = audio.createGain(); gain.connect(audio.destination); }
    audio.resume();
    gain.gain.value = desk.volume / 100;
    beat = setInterval(tick, 300);
  }

  // ---- logos: the same layout rules as tools._logo_layers and _complex_layers, drawn as SVG ----
  var PALETTES = { ember: ['#15110D', '#F4C893', '#E8A96A'], ink: ['#101418', '#FFFFFF', '#B5502C'], forest: ['#0F1A14', '#E9F2EA', '#6FBF73'],
                   signal: ['#16161A', '#FFFFFF', '#E5484D'], paper: ['#F3EDE2', '#1A1410', '#C2562D'] };
  var NS = 'http://www.w3.org/2000/svg';
  function svg(tag, attrs) {
    var e = document.createElementNS(NS, tag);
    Object.keys(attrs).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    return e;
  }
  function star(cx, cy, size, points, inner, fill, opacity) {
    var pts = [], R = size / 2, r = R * inner / 100;
    for (var i = 0; i < points * 2; i++) {
      var a = Math.PI * i / points - Math.PI / 2, d = i % 2 ? r : R;
      pts.push((cx + d * Math.cos(a)).toFixed(1) + ',' + (cy + d * Math.sin(a)).toFixed(1));
    }
    return svg('polygon', { points: pts.join(' '), fill: fill, opacity: opacity == null ? 1 : opacity });
  }
  function hash(s) { var h = 5381; for (var i = 0; i < s.length; i++) h = ((h * 33) ^ s.charCodeAt(i)) >>> 0; return h; }
  // Default: no letters. Cells on a golden-angle spiral, the same layout as tools_logo._bloom_layers; cell 1 sits on the centre.
  // style flower is her icon's look: packed accent petals round a dark ring and one bright core (tools_logo._flower_layers).
  function drawBloom(desc) {
    var h = hash(desc.toLowerCase()), names = Object.keys(PALETTES), palette = names[h % names.length], p = PALETTES[palette];
    var tile = p[0], ink = p[1], accent = p[2], cells = [55, 89, 144, 233][(h >>> 3) % 4], shape = (h >>> 5) % 2 ? 'square' : 'circle', lit = 1 + (h >>> 7) % 5;
    var style = (h >>> 9) % 2 ? 'flower' : 'spiral', flower = style === 'flower', span = flower ? 305 : 335, k = Math.sqrt(144 / cells) * (flower ? 1.45 * span / 335 : 1);
    var root = svg('svg', { viewBox: '0 0 1024 1024', role: 'img', 'aria-label': 'A wordless logo: a golden spiral of cells' });
    root.appendChild(svg('rect', { x: 72, y: 72, width: 880, height: 880, rx: 200, fill: tile }));
    var golden = 137.507764 * Math.PI / 180, fib = [1, 3, 8, 21, 55, 144, 233].filter(function (n) { return n <= cells; });
    var bright = flower ? [] : fib.slice(-lit).concat([1]), drawn = 1;
    for (var i = flower ? 2 : 1; i <= cells; i++) {
      var f = Math.sqrt((i - 1) / (cells - 1)), r = span * f, th = i * golden, on = bright.indexOf(i) >= 0;
      if (flower && f < 0.55) continue;  // tools_logo.FLOWER_GAP
      var size = Math.round(k * (14 + 30 * f + (on ? (i === 1 ? 44 : 16) : 0))), x = 512 + Math.round(r * Math.cos(th)), y = 512 + Math.round(r * Math.sin(th));
      var op = flower ? (85 + 15 * f) / 100 : on ? 1 : (52 + 40 * f) / 100, fill = flower || on ? accent : ink;
      drawn++;
      root.appendChild(shape === 'square'
        ? svg('rect', { x: x - size / 2, y: y - size / 2, width: size, height: size, rx: Math.max(2, Math.floor(size / 6)), fill: fill, opacity: op,
                        transform: 'rotate(' + (th * 180 / Math.PI % 360).toFixed(2) + ' ' + x + ' ' + y + ')' })
        : svg('circle', { cx: x, cy: y, r: size / 2, fill: fill, opacity: op }));
    }
    if (flower) { root.appendChild(svg('circle', { cx: 512, cy: 512, r: 80, fill: ink })); drawn++; }
    return { svg: root, text: 'I went with palette ' + palette + ', cells ' + cells + ', shape ' + shape + ', style ' + style + (flower ? '' : ', lit ' + lit) + '. ' + drawn +
             ' layers, no text. Here a hash of your words turns the dials. On the Mac her model picks them.' };
  }
  // Default: a glyph that means the subject (tools_glyphs, drawn from web/glyphs.js, which is generated from it). The keywords pick it here;
  // on the Mac her model can too. No keyword means no glyph, and the spiral draws instead.
  function pickGlyph(desc) {
    var G = window.SAMANTHA_GLYPHS, name = null, i;
    if (!G) return null;
    var plain = desc.normalize('NFD').replace(/[\u0300-\u036f]/g, '');  // cafe for café, as tools_glyphs does
    Object.keys(G.glyphs).some(function (n) {
      if (new RegExp('\\b(?:' + G.glyphs[n].words + ')(?:s|es|ing|er|ers)?\\b', 'i').test(plain)) { name = n; return true; }
      return false;
    });
    if (!name) return null;
    var names = Object.keys(G.palettes), sum = 0;
    for (i = 0; i < desc.length; i++) sum += desc.charCodeAt(i);  // the Mac's no-model pick: tools_logo._glyph_design
    return { G: G, name: name, palette: names[sum % names.length] };
  }
  function glyphShapes(root, G, name, accent) {
    G.glyphs[name].layers.forEach(function (l) {
      var c = function (v) { return accent && v === '#FFFFFF' ? accent : v; };
      if (l.type === 'path') root.appendChild(svg('path', { d: l.d, fill: 'none', stroke: c(l.stroke), 'stroke-width': l.stroke_width, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' }));
      else root.appendChild(svg('ellipse', { cx: l.cx, cy: l.cy, rx: l.width / 2, ry: l.height / 2, fill: c(l.fill) || 'none', stroke: c(l.stroke) || 'none', 'stroke-width': l.stroke_width || 0 }));
    });
  }
  function drawGlyph(desc) {
    var pick = pickGlyph(desc);
    if (!pick) return null;
    var G = pick.G, name = pick.name, palette = pick.palette;
    var root = svg('svg', { viewBox: '0 0 1024 1024', role: 'img', 'aria-label': 'A logo: a ' + name + ' glyph, no text' });
    root.appendChild(svg('rect', { x: 72, y: 72, width: 880, height: 880, rx: 200, fill: G.palettes[palette][1] }));
    glyphShapes(root, G, name, null);
    return { svg: root, text: 'I went with glyph ' + name + ', palette ' + palette + '. ' + (G.glyphs[name].layers.length + 1) + ' layers, no text. Here the words pick the glyph. On the Mac her model does too.' };
  }
  // Symbol: the glyph alone in its accent, no tile. No keyword means her flower, as on the Mac.
  var NAME = /^[A-Za-z0-9][A-Za-z0-9 .&'-]{0,23}$/;
  function drawSymbol(desc) {
    var pick = pickGlyph(desc);
    if (!pick) { var f = drawBloom(desc); return { svg: f.svg, text: 'No glyph for that, so my flower. On the Mac the symbol is a PNG and an SVG on your Desktop.' }; }
    var root = svg('svg', { viewBox: '0 0 1024 1024', role: 'img', 'aria-label': 'A symbol: a ' + pick.name + ' glyph, no text' });
    glyphShapes(root, pick.G, pick.name, pick.G.palettes[pick.palette][1]);
    return { svg: root, text: 'I went with glyph ' + pick.name + ', palette ' + pick.palette + '. The glyph alone, no tile, no text. On the Mac it is a PNG and an SVG on your Desktop.' };
  }
  // Wordmark: that symbol beside the name, set in Samantha Sans. "Name, a bakery" picks the glyph from the part after the comma.
  function drawWordmark(desc) {
    var i = desc.indexOf(','), name = (i < 0 ? desc : desc.slice(0, i)).trim().replace(/\s+/g, ' ');
    if (!NAME.test(name)) return { text: 'I can set a name of up to 24 letters, numbers and spaces.' };
    var about = i < 0 ? name : desc.slice(i + 1).trim() || name, pick = pickGlyph(about);
    var w = 460 + name.length * 120, root = svg('svg', { viewBox: '0 0 ' + w + ' 400', role: 'img', 'aria-label': 'A wordmark: ' + name });
    var g = svg('g', { transform: 'translate(10 10) scale(0.37)' });
    if (pick) glyphShapes(g, pick.G, pick.name, pick.G.palettes[pick.palette][1]); else Array.prototype.slice.call(drawBloom(about).svg.childNodes).forEach(function (n) { g.appendChild(n); });
    root.appendChild(g);
    var t = svg('text', { x: 400, y: 268, 'font-size': 200, 'font-weight': 600, 'font-family': '"Samantha Sans", system-ui, sans-serif', fill: '#111111' });
    t.textContent = name;
    root.appendChild(t);
    return { svg: root, text: 'I paired ' + (pick ? 'glyph ' + pick.name : 'my flower') + ' with ' + name + '. On the Mac it is a PNG on your Desktop.' };
  }
  // Avatar: a flat face from a name, the same face every time. The Mac picks the parts from the name's sha256; here a small hash does.
  var BACKS = ['#B5502C', '#0071E3', '#2F8F5B', '#D93A3F', '#111111', '#E0825A', '#2997FF'], SKIN = ['#FFFFFF', '#F4D9C6', '#E6B994', '#C98B65', '#8D5A3C', '#F1E4D3'];
  var MOUTH = ['M 392 640 C 452 712 572 712 632 640', 'M 392 660 L 632 660', 'M 372 620 C 432 760 592 760 652 620'];
  function drawAvatar(desc) {
    var name = desc.trim().replace(/\s+/g, ' ');
    if (!NAME.test(name)) return { text: 'I can draw an avatar for a name of up to 24 letters, numbers and spaces.' };
    var a = hash(name.toLowerCase()), b = hash(name.toLowerCase() + '!');
    var h = [a & 255, (a >>> 8) & 255, (a >>> 16) & 255, (a >>> 24) & 255, b & 255, (b >>> 8) & 255];
    var gap = 104 + h[3] % 40, eye = 44 + h[4] % 24, ink = '#111111';
    var root = svg('svg', { viewBox: '0 0 1024 1024', role: 'img', 'aria-label': 'An avatar for ' + name });
    root.appendChild(svg('ellipse', { cx: 512, cy: 512, rx: 500, ry: 500, fill: BACKS[h[0] % BACKS.length] }));
    root.appendChild(svg('ellipse', { cx: 512, cy: 540, rx: 300, ry: 320, fill: SKIN[h[1] % SKIN.length] }));
    [-1, 1].forEach(function (side) { root.appendChild(svg('ellipse', { cx: 512 + side * gap, cy: 500, rx: eye / 2, ry: eye * 1.15 / 2, fill: ink })); });
    var stroke = function (d, w) { root.appendChild(svg('path', { d: d, fill: 'none', stroke: ink, 'stroke-width': w, 'stroke-linecap': 'round', 'stroke-linejoin': 'round' })); };
    stroke(MOUTH[h[2] % MOUTH.length], 36);
    var extra = h[5] % 4;
    if (extra === 1) {
      [-1, 1].forEach(function (side) { root.appendChild(svg('ellipse', { cx: 512 + side * gap, cy: 500, rx: 75, ry: 75, fill: 'none', stroke: ink, 'stroke-width': 20 })); });
      stroke('M ' + (512 - gap + 75) + ' 500 L ' + (512 + gap - 75) + ' 500', 20);
    } else if (extra === 2) stroke('M 232 440 C 232 250 792 250 792 440', 72);
    else if (extra === 3) stroke('M 432 250 C 452 170 552 170 592 250', 60);
    return { svg: root, text: 'Drew an avatar for ' + name + '. Same name, same face, every time. On the Mac it is a round PNG and an SVG on your Desktop.' };
  }
  function show(mark) {
    if (!mark.svg) return mark.text;
    art('Logo', mark.svg);
    return { text: mark.text, node: mark.svg };
  }
  function drawLogo(desc) {
    var fancy = /\b(?:complex|intricate|detailed|elaborate|ornate|fancy|crazy|insane)\b/i.test(desc);
    var simple = !fancy && /\b(?:simple|minimal|minimalist|clean|plain)\b/i.test(desc);
    if (!fancy && !simple) return (/\b(?:spiral|flower|sunflower|bloom|petals?)\b/i.test(desc) ? null : drawGlyph(desc)) || drawBloom(desc);
    var h = hash(desc.toLowerCase()), names = Object.keys(PALETTES), palette = names[h % names.length], p = PALETTES[palette];
    var tile = p[0], ink = p[1], accent = p[2], C = 512;
    var root = svg('svg', { viewBox: '0 0 1024 1024', role: 'img', 'aria-label': 'An icon logo, no text' });
    root.appendChild(svg('rect', { x: 72, y: 72, width: 880, height: 880, rx: 200, fill: tile }));
    var chose, layers;
    if (!fancy) {
      var motif = ['ring', 'spark', 'bars', 'dot'][(h >>> 3) % 4];
      if (motif === 'ring') {
        root.appendChild(svg('circle', { cx: C, cy: C, r: 320, fill: 'none', stroke: accent, 'stroke-width': 28 }));
        root.appendChild(svg('circle', { cx: C, cy: C, r: 150, fill: accent }));
      } else if (motif === 'spark') {
        root.appendChild(star(C, C, 520, 4, 72, accent));
        root.appendChild(svg('circle', { cx: C, cy: C, r: 60, fill: ink }));
      } else if (motif === 'bars') {
        [[392, 240, accent], [512, 420, ink], [632, 320, accent]].forEach(function (b) {
          root.appendChild(svg('rect', { x: b[0] - 45, y: C - b[1] / 2, width: 90, height: b[1], rx: 45, fill: b[2] }));
        });
      } else {
        root.appendChild(svg('circle', { cx: C, cy: C, r: 180, fill: accent }));
        root.appendChild(svg('circle', { cx: 690, cy: 340, r: 55, fill: ink }));
      }
      chose = 'palette ' + palette + ', motif ' + motif;
      layers = motif === 'bars' ? 4 : 3;
    } else {
      var rings = 2 + (h >>> 3) % 4, rays = [12, 16, 20, 24, 30, 36][(h >>> 5) % 6], style = ['bars', 'dots', 'stars'][(h >>> 8) % 3];
      var orbit = [0, 6, 8, 12, 16][(h >>> 10) % 5], points = 4 + (h >>> 13) % 9, gap = Math.floor(300 / rings);
      var polar = function (r, deg) { var t = deg * Math.PI / 180; return [C + r * Math.sin(t), C - r * Math.cos(t)]; };
      for (var i = 0; i < rays; i++) {
        var deg = 360 * i / rays, long = i % 2 === 0, at = polar(long ? 372 : 384, deg), op = long ? 1 : 0.55;
        if (style === 'bars') {
          var bh = long ? 64 : 36;
          root.appendChild(svg('rect', { x: at[0] - 5, y: at[1] - bh / 2, width: 10, height: bh, rx: 5, fill: accent, opacity: op,
                                         transform: 'rotate(' + deg.toFixed(2) + ' ' + at[0].toFixed(1) + ' ' + at[1].toFixed(1) + ')' }));
        } else if (style === 'stars') root.appendChild(star(at[0], at[1], long ? 34 : 22, 4, 35, accent, op));
        else root.appendChild(svg('circle', { cx: at[0], cy: at[1], r: long ? 11 : 6, fill: accent, opacity: op }));
      }
      for (var k = 0; k < rings; k++)
        root.appendChild(svg('circle', { cx: C, cy: C, r: (620 - k * gap) / 2, fill: 'none', stroke: k % 2 ? ink : accent,
                                         'stroke-width': Math.max(4, 16 - 3 * k), opacity: (100 - 15 * k) / 100 }));
      for (var j = 0; j < orbit; j++) {
        var o = polar(310 - gap / 2, 360 * j / orbit + 180 / orbit);
        root.appendChild(svg('circle', { cx: o[0], cy: o[1], r: 9, fill: ink }));
      }
      root.appendChild(svg('circle', { cx: C, cy: C, r: 150, fill: tile }));
      root.appendChild(star(C, C, 290, points, 72, accent, 0.28));
      root.appendChild(svg('circle', { cx: C, cy: C, r: 48, fill: ink }));
      chose = 'palette ' + palette + ', rings ' + rings + ', rays ' + rays + ', ray_style ' + style +
              ', orbit_dots ' + orbit + ', star_points ' + points;
      layers = 1 + rays + rings + orbit + 3;
    }
    return { svg: root, text: 'I went with ' + chose + '. ' + layers + ' layers, no text. Here a hash of your words turns the dials. On the Mac her model picks them.' };
  }

  // ---- a small home folder, with the same rules as tools._inside_home ----
  var DIRS = { '~': ['Desktop', 'Documents', 'Downloads', 'notes.txt'], '~/Desktop': ['samantha-logo.png'], '~/Documents': ['ideas.txt', 'todo.md'], '~/Downloads': [] };
  var FILES = { '~/notes.txt': 'Facts live in the lookup. Shape lives in the weights.', '~/Documents/todo.md': '- knowledge to 60 of 65\n- her own tool-picking head\n- a timer she can cancel',
                '~/Documents/ideas.txt': 'Train the tiny from-scratch model with three-value weights.' };
  function path(p) {
    p = p.trim().replace(/^(?:my |the )/i, '').replace(/ folder$/i, '').replace(/\/+$/, '');
    if (/^(desktop|documents|downloads)$/i.test(p)) p = '~/' + p[0].toUpperCase() + p.slice(1).toLowerCase();
    return p || '~';
  }

  // ---- her tools. Each returns the sentence she says, or a promise of it ----
  // Notepad and File Explorer open here as readily as TextEdit and Finder
  var ALSO = { notepad: 'Notepad', paint: 'Paint', files: 'Finder', browser: 'Google Chrome', 'file explorer': 'File Explorer', explorer: 'File Explorer', edge: 'Microsoft Edge', 'microsoft edge': 'Microsoft Edge' };
  function also(name) { return ALSO[name.trim().toLowerCase().replace(/^(?:the|my) |(?: app)$/g, '')]; }
  function appOf(name) { return also(name) || S.appMatch(name); }
  function link(b, url, text) { var a = el('a', 'win-link', text); a.href = url; a.target = '_blank'; a.rel = 'noopener'; b.appendChild(a); }
  var TOOLS = {
    open_app: function (name) {
      var app = appOf(name);
      var A = window.SamanthaApps, old = !app && A && A.find(name);
      var to = old && (old[4] || old[0]).split(',')[0];
      if (to && appOf(to)) return (A.became(name) + ' ' + TOOLS.open_app(to)).trim();   // iTunes is Music now
      if (!app) return 'No app called "' + name + '" here.' + (old ? ' ' + A.about_app(name) : '');
      if (!D.has(app)) return 'On your computer that opens ' + app + '. Here I only have a display, so ask me for a page, a picture or some music.';
      D.open(app);
      return 'Opened ' + app + '.';
    },
    open_url: function (target) {
      var url = S.urlOf(target);
      if (!url) return TOOLS.web_search(target);
      var host = '';
      try { host = new URL(url).hostname; } catch (e) {}
      var framed = FRAMEABLE.test(host);
      desk.tab = { title: url.replace(/^https?:\/\//, ''), url: url };
      D.show('page', host.replace(/^www\./, ''), function (b) {
        if (framed) {
          // the real page, live, on the display. Sandboxed, and a different origin from this page, so it cannot reach it.
          var f = el('iframe', 'win-frame');
          f.setAttribute('sandbox', 'allow-scripts allow-same-origin allow-popups allow-forms');  // same-origin here means the framed site's OWN origin, never ours
          f.setAttribute('referrerpolicy', 'no-referrer');
          f.setAttribute('loading', 'lazy'); f.setAttribute('title', 'Live page: ' + host);
          f.src = url;  // last, so the rules above hold for the very first request
          b.appendChild(f);
        } else {
          b.appendChild(el('p', '', host.replace(/^www\./, '') + ' does not let itself be shown inside another page.'));
        }
        link(b, url, framed ? 'Open it in its own tab' : 'Open it for real');
      });
      // a command you typed is a click, so the browser lets it open a real tab.
      var mine = Date.now() - lastUser < 4000;
      if (!framed && mine) { try { window.open(url, '_blank', 'noopener'); } catch (e) {} }
      return framed ? 'Opened ' + url + ' in the browser. That is the live page.' : mine ? 'Opened ' + url + ' in a new tab, because that site does not allow being shown here.' : 'Opened ' + url + ' in the browser.';
    },
    web_search: function (q) {
      var url = 'https://duckduckgo.com/?q=' + encodeURIComponent(q).replace(/%20/g, '+');
      desk.tab = { title: q + ' at DuckDuckGo', url: url };
      D.show('page', 'Search', function (b) { b.appendChild(el('p', '', q)); link(b, url, 'Run this search for real'); });
      var opened = "Searching for '" + q + "' in the browser.";
      // same as tools.search_answer: a searched question is answered too, with its source. A list to browse is not.
      if (!/\?$/.test(q.trim()) && !/^(?:who|what|why|when|where|which|how|is|are|was|were|does|do|did)\b/i.test(q.trim())) return opened;
      return fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ q: q }) })
        .then(function (r) { return r.json(); })
        .then(function (d) { return d && d.answer && d.source ? d.answer + ' (Source: ' + d.source + '.)\n' + opened : opened; })
        .catch(function () { return opened; });
    },
    current_tab: function () { return desk.tab ? desk.tab.title + '\n' + desk.tab.url : 'The browser has no window open.'; },
    screenshot: function () {
      if (!reduceMotion) { space.classList.remove('flash'); void space.offsetWidth; space.classList.add('flash'); }
      return 'Saved ~/Desktop/samantha-shot.png.';
    },
    clipboard: function () { return desk.clipboard || 'The clipboard is empty.'; },
    set_volume: function (level) {
      var n = level === 'up' ? desk.volume + 15 : level === 'down' ? desk.volume - 15 : parseInt(level, 10);
      desk.volume = Math.max(0, Math.min(100, isNaN(n) ? desk.volume : n));
      if (gain) gain.gain.value = desk.volume / 100;
      return 'Volume at ' + desk.volume + '.';
    },
    battery: function () {
      if (!navigator.getBattery) return 'This desktop is plugged in. Your own battery is hidden by this browser.';
      return navigator.getBattery().then(function (b) {
        return 'Your battery: ' + Math.round(b.level * 100) + '%, ' + (b.charging ? 'charging' : 'on battery') + '. Read from your own device, not the stand-in.';
      });
    },
    say: function (text) {
      if (window.speechSynthesis) {
        var u = new SpeechSynthesisUtterance(text.slice(0, 500));
        u.volume = desk.volume / 100;
        speechSynthesis.speak(u);
      }
      return 'Saying: ' + text.slice(0, 80);
    },
    list_dir: function (p) {
      var full = path(p);
      if (full.indexOf('~') !== 0 || full.indexOf('..') >= 0 || !DIRS[full]) return 'No folder at "' + p + '" inside your home folder.';
      D.open('Files', full);
      return DIRS[full].join(', ') || 'Empty folder.';
    },
    read_file: function (p) {
      var full = path(p);
      if (full.split('/').some(function (part) { return part[0] === '.' && part !== '..'; })) return "I don't read hidden files.";
      if (full.indexOf('~') !== 0 || full.indexOf('..') >= 0 || FILES[full] == null) return 'No file at "' + p + '" inside your home folder.';
      D.card(full.split('/').pop(), FILES[full]);
      return FILES[full];
    },
    make_logo: function (desc) {
      var logo = drawLogo(desc);
      art('Logo', logo.svg);
      return { text: logo.text, node: logo.svg };
    },
    make_symbol: function (desc) { return show(drawSymbol(desc)); },
    make_wordmark: function (desc) { return show(drawWordmark(desc)); },
    make_avatar: function (desc) { return show(drawAvatar(desc)); },
    music: function (c) {
      if (/^(?:shuffle$|song\t|playlist\t|artist\t)/.test(c)) return 'On your Mac I play that from your Music library. This page only has a few songs of its own: try "play some music".';
      if (/^(?:shuffle off|repeat|repeat off)$/.test(c)) return 'On your Mac I change that in the Music app. This page only plays its own songs in order.';
      if (c === 'playing') return desk.playing ? TRACKS[desk.track][0] + ' by Samantha' : 'Nothing is playing.';
      if (c === 'play') desk.playing = true;
      if (c === 'pause') desk.playing = false;
      if (c === 'next') { desk.track = (desk.track + 1) % TRACKS.length; desk.playing = true; }
      if (c === 'previous') { desk.track = (desk.track + TRACKS.length - 1) % TRACKS.length; desk.playing = true; }
      sound(desk.playing); D.open('Music');
      return { play: 'Playing.', pause: 'Paused.', next: 'Skipped.', previous: 'Went back one.' }[c];
    },
    weather: function (place) {
      // wttr.in serves its one-line format as a whole HTML page to browsers, so ask for JSON. Its nearest area can be a suburb, so a named place keeps its name.
      var where = place.trim();
      return fetch('https://wttr.in/' + encodeURIComponent(where) + '?format=j1').then(function (r) { return r.json(); })
        .then(function (d) {
          var c = d.current_condition[0];
          return (where ? where.replace(/\b\w/g, function (l) { return l.toUpperCase(); }) : d.nearest_area[0].areaName[0].value) +
            ': ' + c.weatherDesc[0].value.trim() + ', ' + c.temp_C + '°C, feels ' + c.FeelsLikeC + '°C';
        })
        .catch(function () { return where ? 'No weather for "' + where + '".' : "Couldn't get the weather."; });
    },
    timer: function (minutes) {
      var secs = (/^[\d.]+$/.test(String(minutes).trim()) ? parseFloat(minutes) : S.duration(minutes)) * 60;
      if (!(secs > 0 && secs <= 86400)) return 'A timer runs from a second to a day.';
      desk.timerEnd = Date.now() + secs * 1000;
      return secs >= 60 ? 'Timer set for ' + (secs / 60) + ' minutes.' : 'Timer set for ' + secs + ' seconds.';
    },
    new_note: function (text) {
      desk.notes.push(text);
      save('notes', desk.notes);
      TOOLS.open_app('Notes');
      return 'Noted: ' + text.slice(0, 80);
    },
    new_reminder: function (text) {
      desk.reminders.push(text);
      save('reminders', desk.reminders);
      TOOLS.open_app('Reminders');
      return "I'll remind you: " + text.slice(0, 80);
    },
    calendar_today: function () { TOOLS.open_app('Calendar'); return 'Nothing on the calendar today.'; }
  };

  // ---- the page is hers too. Every change is local to this visitor and undone by "reset the page". ----
  var wrap = document.querySelector('.wrap'), h1 = document.querySelector('h1'), tagline = document.querySelector('header .sub');
  // page effects: filter is what goes on .wrap, over is the overlay class, moves marks the ones that animate
  var FX = {
    dither: { name: 'dither', filter: 'grayscale(1) contrast(40)', said: 'Dithered: every pixel is black or white now, ordered like an old Mac.' },
    scanlines: { name: 'scanlines', over: 'scan', said: 'Scanlines on.' },
    crt: { name: 'CRT', filter: 'contrast(1.25) saturate(1.35) blur(.4px)', over: 'scan vig flicker', moves: true, said: 'Old tube monitor: scanlines, glow and a little flicker.' },
    halftone: { name: 'halftone', filter: 'grayscale(1) contrast(1.5)', over: 'dots', said: 'Halftone, like newsprint.' },
    grayscale: { name: 'black and white', filter: 'grayscale(1) contrast(1.12)', said: 'Black and white.' },
    sepia: { name: 'sepia', filter: 'sepia(.85) contrast(1.05)', said: 'Sepia, like an old photo.' },
    invert: { name: 'invert', filter: 'invert(1) hue-rotate(180deg)', said: 'Inverted.' },
    blur: { name: 'blur', filter: 'blur(3px)', said: 'Blurred. Say "remove blur" when your eyes need it back.' },
    pixelate: { name: 'pixelate', filter: 'url(#fx-pixel)', said: 'Pixelated, 8-bit style.' },
    vhs: { name: 'VHS', filter: 'url(#fx-rgb) saturate(1.5) contrast(1.1)', over: 'scan grain wobble', moves: true, said: 'VHS: colour bleed, tape grain and a wobble.' },
    glitch: { name: 'glitch', filter: 'url(#fx-rgb)', over: 'glitch', moves: true, said: 'Glitching.' },
    thermal: { name: 'thermal', filter: 'url(#fx-thermal)', said: 'Thermal camera.' },
    nightvision: { name: 'night vision', filter: 'url(#fx-night)', over: 'scan grain vig', said: 'Night vision.' },
    duotone: { name: 'duotone', filter: 'url(#fx-duo)', said: 'Duotone, in my silver.' },
    grain: { name: 'film grain', over: 'grain', moves: true, said: 'Film grain on.' }
  };
  var fx = [], fxLayer = null;
  function applyFx() {
    wrap.style.filter = fx.map(function (k) { return FX[k].filter || ''; }).filter(Boolean).join(' ');
    if (!fxLayer) { fxLayer = document.createElement('div'); fxLayer.setAttribute('aria-hidden', 'true'); fxLayer.innerHTML = '<i class="s"></i><i class="g"></i><i class="d"></i><i class="v"></i>'; document.body.appendChild(fxLayer); }
    var over = {}; fx.forEach(function (k) { (FX[k].over || '').split(' ').forEach(function (c) { if (c) over[c] = 1; }); });
    fxLayer.className = 'fx-layer' + Object.keys(over).map(function (c) { return ' fx-' + c; }).join('');
    wrap.classList.toggle('fx-wobble', !!over.wobble || !!over.glitch);
    var dith = fx.indexOf('dither') >= 0, bay = wrap.querySelector(':scope > .fx-bayer');
    wrap.classList.toggle('fx-dither', dith);
    if (dith && !bay) { bay = document.createElement('div'); bay.className = 'fx-bayer'; bay.setAttribute('aria-hidden', 'true'); wrap.appendChild(bay); }
    if (!dith && bay) bay.remove();
    document.documentElement.setAttribute('data-fx', fx.join(' '));
  }
  var narr = statusEl;   // her running commentary sits under the chat
  var original = { h1: h1.textContent, tagline: tagline.textContent, narr: narr.textContent };
  var paintNames = ['Mona Lisa', 'Chess on her Mac', 'The ENIAC'];
  function sections() { return Array.prototype.slice.call(document.querySelectorAll('section')).filter(function (x) { return x.querySelector('h2'); }); }
  function names() { return sections().map(function (x) { return x.querySelector('h2').textContent; }); }
  function find(arg) {
    var name = S.section(arg, names());
    if (name === 'top') return document.querySelector('header');
    if (name === 'bottom') return document.querySelector('footer') || sections().pop();
    if (name) return sections().filter(function (x) { return x.querySelector('h2').textContent === name; })[0];
    var plain = S.section(arg, sections().map(function (x) { return x.dataset.name; }));   // "install" still finds a section whose heading says it another way
    return sections().filter(function (x) { return x.dataset.name === plain; })[0] || null;
  }
  function label(node) { var h = node.querySelector('h2'); return h ? h.textContent : node.tagName === 'HEADER' ? 'the top' : 'the bottom'; }
  function go(node) { node.scrollIntoView({ behavior: reduceMotion ? 'auto' : 'smooth', block: 'start' }); }
  function title() { go($('try')); }
  var zoom = 1;
  var lastPaintIndex = 0;
  var PAGE = {
    paint: function (cmd) {
      var text = (cmd || '').toLowerCase().trim();
      // "as a mosaic", "in pencil style", "like stained glass": the same six styles as scripts/pixelmator/styles.py
      var STYLE_WORDS = { mosaic: 'mosaic', tiles: 'mosaic', dots: 'dots', dot: 'dots', pointillism: 'dots', poster: 'poster', 'pop art': 'poster', sketch: 'sketch', pencil: 'sketch', drawing: 'sketch', 'stained glass': 'glass', glass: 'glass', squares: 'squares' };
      var how = 'squares', styleMatch = /\s+(?:as|in|like)\s+(?:a |an )?(stained glass|pop art|pointillism|mosaic|tiles|dots?|poster|sketch|pencil|drawing|glass|squares)(?:\s+(?:style|painting))?[.!?]*$/.exec(text);
      if (styleMatch) { how = STYLE_WORDS[styleMatch[1]]; text = text.slice(0, styleMatch.index); }
      var subject = text.replace(/^(?:me |us )?(?:an? |the |some )?(?:picture|painting|drawing|image|photo|sketch|illustration) of /, '').replace(/^(?:me |an? |the |some )+/, '').replace(/[.!?]+$/, '').trim();
      var index = -1;
      if (/mona|lisa/.test(text)) index = 0;
      else if (/chess|screenshot/.test(text)) index = 1;
      else if (/eniac/.test(text)) index = 2;
      if (index < 0 && subject.length > 1 && !/^(?:it|that|this|again|another|something|anything)$/.test(subject)) return PAGE.draw(String(cmd).trim());
      if (index < 0) index = (lastPaintIndex + 1) % paintNames.length;
      lastPaintIndex = index;
      if (typeof window.samanthaPaint === 'function') window.samanthaPaint(index, how);
      D.painting();
      var named = paintNames[index].replace(/^The /, 'the ').replace(/^Mona/, 'the Mona');
      return how === 'squares' ? 'Painting ' + named + ' from 30,000 squares.' : 'Painting ' + named + (how === 'glass' ? ' as stained glass.' : how === 'dots' ? ' in dots, like pointillism.' : ' as a ' + how + '.');
    },
    // Anything at all. An image model on Cloudflare imagines it, then she rebuilds the picture from 30,000 squares in front of you.
    draw: function (what) {
      var subject = String(what).trim().replace(/^(?:an? |the |some )?(?:picture|image|pic) of /i, '').replace(/[.!?]+$/, '').slice(0, 200);
      if (!subject) return 'Draw what? Try "draw a lighthouse at dusk".';
      narrate('draw', subject);
      var was = statusEl.textContent;
      statusEl.textContent = 'Imagining ' + subject + '...';
      function ask() {
        return fetch('/api/draw', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ q: subject }) })
          .then(function (r) { return r.json().then(function (d) { return { ok: r.ok, d: d }; }); });
      }
      // A dropped request, an error page (not JSON) or the Worker's own "my image model didn't answer" (fallback) gets more
      // tries before she gives up on the asked picture: one more after a reply, two after no reply at all. If the extra try
      // after a reply brings no picture either, the first reply stands.
      // Each try waits a few seconds: asked again at once, a model or a network that just failed tends to fail the same way.
      // The last waits longer, so a slow picture the Worker kept in its cache can be picked up.
      function again(ms) { return new Promise(function (done) { setTimeout(done, ms); }).then(ask); }
      return ask().then(function (x) {
          return x.d.fallback ? again(4000).then(function (y) { return y.ok && y.d.image ? y : x; }, function () { return x; }) : x;
        }, function () { return again(4000).catch(function () { return again(12000); }); })
        .then(function (x) {
          statusEl.textContent = was;
          if (!x.ok || !x.d.image) return x.d.fallback ? fromMemory(x.d.answer) : x.d.answer || 'I could not draw that one.';
          D.painting(); window.samanthaPaintSrc(x.d.image, subject);
          return 'Here it is: ' + subject + '.';
        })
        .catch(function () { statusEl.textContent = was; return fromMemory("I couldn't reach my image model, so here's one I know by heart."); });
      // The image model is out (Workers AI's free daily allowance, or the network): paint a picture she knows instead of stopping.
      function fromMemory(why) {
        lastPaintIndex = (lastPaintIndex + 1) % paintNames.length;
        if (typeof window.samanthaPaint === 'function') window.samanthaPaint(lastPaintIndex, 'squares');
        D.painting();
        return why + ' ' + paintNames[lastPaintIndex].replace(/^The /, 'The ') + ', from 30,000 squares.';
      }
    },
    set_heading: function (text) { h1.textContent = text.slice(0, 60); title(); return 'The title now says "' + h1.textContent + '". Only on your screen.'; },
    set_tagline: function (text) { userTagline = true; clearTimeout(heroTyping); clearTimeout(backTimer); tagline.textContent = text.slice(0, 120); title(); return 'Tagline changed.'; },
    scroll_to: function (where) {
      var w = where.toLowerCase().trim();
      if (w === 'down' || w === 'up') { window.scrollBy({ top: (w === 'down' ? 1 : -1) * window.innerHeight * 0.8, behavior: reduceMotion ? 'auto' : 'smooth' }); return 'Scrolled ' + w + '.'; }
      var node = find(where);
      if (!node) return "I don't see a part of this page called \"" + where + '".';
      go(node);
      return 'Scrolled to ' + label(node) + '.';
    },
    theme: function (mode) { window.setTheme(mode); return mode === 'dark' ? 'Lights off.' : 'Lights on.'; },
    text_size: function (dir) {
      zoom = Math.max(0.8, Math.min(1.5, zoom + (dir === 'bigger' ? 0.15 : -0.15)));
      wrap.style.zoom = zoom;
      return 'Text is ' + (dir === 'bigger' ? 'bigger.' : 'smaller.');
    },
    set_color: function (name) { h1.style.color = S.COLORS[name.toLowerCase()]; title(); return 'The title is ' + name.toLowerCase() + ' now.'; },
    hide: function (what) { var n = find(what); if (!n || n === sections()[0]) return "I'll keep that one where it is."; n.style.display = 'none'; return 'Hid ' + label(n) + '. Say "show ' + label(n).toLowerCase() + '" to bring it back.'; },
    show: function (what) { var n = find(what); if (!n) return "I don't see that part."; n.style.display = ''; go(n); return label(n) + ' is back.'; },
    highlight: function (what) {
      var n = find(what);
      if (!n) return "I don't see that part.";
      go(n); n.classList.remove('lit'); void n.offsetWidth; n.classList.add('lit');
      return 'Highlighted ' + label(n) + '.';
    },
    read_aloud: function (what) {
      var n = find(what);
      if (!n) return "I don't see that part.";
      go(n);
      var text = n.innerText.replace(/\s+/g, ' ').slice(0, 600);
      if (window.speechSynthesis) { speechSynthesis.cancel(); var u = new SpeechSynthesisUtterance(text); u.volume = desk.volume / 100; speechSynthesis.speak(u); }
      return 'Reading ' + label(n) + ' out loud. Say "pause" style commands won\'t stop me, "reset the page" will.';
    },
    // effects stack: each adds a CSS or SVG filter on the page and maybe an overlay (scanlines, grain, vignette)
    effect: function (name) {
      var n = String(name || '').toLowerCase();
      if (n === 'none') { var had = fx.length; fx = []; applyFx(); return had ? 'Effects off. Clean page.' : 'There were no effects on. Try "add scanlines" or "dither the page".'; }
      if (n.charAt(0) === '-') { n = n.slice(1); var i = fx.indexOf(n); if (i < 0) return 'No ' + FX[n].name + ' on right now.'; fx.splice(i, 1); applyFx(); return FX[n].name.charAt(0).toUpperCase() + FX[n].name.slice(1) + ' off.'; }
      if (!FX[n]) return "I don't know that effect. I can do " + Object.keys(FX).map(function (k) { return FX[k].name; }).join(', ') + '.';
      if (fx.indexOf(n) >= 0) return FX[n].name.charAt(0).toUpperCase() + FX[n].name.slice(1) + ' is already on. Say "remove the effects" for a clean page.';
      if (reduceMotion && FX[n].moves) return "Your system asked for less motion, so I'll leave " + FX[n].name + ' off.';
      fx.push(n); applyFx();
      return FX[n].said + (fx.length > 1 ? ' Stacked on ' + fx.slice(0, -1).map(function (k) { return FX[k].name; }).join(' and ') + '.' : '') + ' Say "remove the effects" to undo it.';
    },
    barrel_roll: function () {
      if (reduceMotion) return "Your system asked for less motion, so I'll sit this one out.";
      wrap.classList.remove('roll'); void wrap.offsetWidth; wrap.classList.add('roll');
      return 'Wheee.';
    },
    // the craziest thing she can do, chained: a painting rebuilt as stained glass, the page dithered, then glitching, a logo, a roll, and back to normal
    showtime: function () {
      if (reduceMotion) return "Your system asked for less motion, so no showtime. Try \"paint her screenshot as a mosaic\".";
      var steps = ['paint her screenshot as stained glass', 'dither the page', 'add scanlines', 'glitch the page', 'make me a logo for a nuclear sushi bar', 'do a barrel roll', 'remove the effects'];
      (function next(i) { if (i < steps.length && !isLive) setTimeout(function () { send(steps[i], function () { next(i + 1); }); }, 1500); })(0);
      return 'Showtime: stained glass, dither, scanlines, glitch, a logo and a barrel roll, then a clean page.';
    },
    reset_page: function () {
      h1.textContent = original.h1; userTagline = false; clearTimeout(heroTyping); clearTimeout(backTimer); tagline.textContent = original.tagline; h1.style.color = ''; zoom = 1; wrap.style.zoom = '';
      window.setTheme((function () { try { return localStorage.getItem('turing-theme'); } catch (e) { return null; } })() || window.systemTheme());
      sections().forEach(function (x) { x.style.display = ''; });
      fx = []; applyFx();
      if (window.speechSynthesis) speechSynthesis.cancel();
      return 'Page is back to how Joshua left it.';
    }
  };
  Object.keys(PAGE).forEach(function (k) { TOOLS[k] = PAGE[k]; });
  // the utility tools run for real here, the same code as tools_util.py (eval/util_diff.py keeps the two honest)
  Object.keys(S.util).forEach(function (k) { if (typeof S.util[k] === 'function') TOOLS[k] = S.util[k]; });
  // the demo's desktop has no real disk or network, but a demo that answers "that one reads your real Mac" shows nothing. These return what a Mac mini would
  // say, labelled as the stand-in's own numbers. The real tools answer on a real Mac, and samantha.js keeps its honest answer for anything not listed here.
  var STANDIN = {
    disk_space: function () { return '412 GB free of 994 GB.'; }, uptime: function () { return 'Up 3 days, 4 hours.'; },
    memory_usage: function () { return '9.8 GB of 16 GB in use.'; }, cpu_load: function () { return 'The processor is at 14 percent.'; },
    ip_address: function () { return '192.168.1.24 on Wi-Fi.'; }, wifi_name: function () { return 'Connected to Home-5G.'; },
    system_info: function () { return 'Mac mini, Apple M4, 16 GB, macOS 26.'; }, bluetooth_status: function () { return 'Bluetooth is on. Keyboard and trackpad connected.'; },
    running_apps: function () { return 'Running: Finder, Chrome, Notes, Music, Samantha.'; }, list_tabs: function () { return '1. Samantha  2. Alan Turing, Wikipedia  3. GitHub'; },
    list_shortcuts: function () { return 'Good Morning, Focus Mode, Clean Downloads, Send Standup.'; }, recent_downloads: function () { return 'Newest first: receipt.pdf, sunset.jpg, notes-oct.txt.'; },
    list_reminders: function () { return desk.reminders.length ? desk.reminders.slice(-3).join('; ') : 'Nothing yet. Ask me to remind you of something.'; },
    add_event: function (q) { return 'Added to the calendar: ' + String(q || 'dentist').replace(/^\s+|\s+$/g, '') + '.'; },
    unread_mail: function () { return '3 unread: Mom, Landlord, App Store Connect.'; },
    find_file: function (q) { return 'Found ~/Documents/' + String(q || 'budget.pdf').replace(/^\s+|\s+$/g, '') + '.'; },
    folder_size: function (q) { return String(q || '~/Downloads') + ' is 1.8 GB.'; },
    jt_status: function () { return 'Joshua Tree 2.41.0: 1 open pull request, qemu not running.'; },
    jt_boot: function () { return 'Booting Joshua Tree headless; its serial log is ~/.samantha/jt-serial.log. On a real Mac this asks first.'; },
    jt_stop: function () { return 'Stopped Joshua Tree (1 qemu process). On a real Mac this asks first.'; },
    jt_log: function () { return 'Joshua Tree 2.41.0 booting\\nnet: rtl8139 up, 10.0.2.15\\nfs: dotfiles mounted\\ndesktop ready'; },
    jt_type: function (q) { return 'Typed ' + JSON.stringify(String(q || '').replace(/\\n$/, '')) + ' into Joshua Tree' + (/\\n$/.test(String(q || '')) ? ' and pressed Return.' : '.') + ' On a real Mac this asks first.'; },
    jt_screenshot: function () { return "Saved Joshua Tree's screen to ~/Pictures/jt-screen.png. Say \"what's in ~/Pictures/jt-screen.png\" and she looks at it."; },
    jt_look: function () { return 'A desktop with a dock along the bottom: Apps, Files, Mail, Calendar, Notes, Reminders. A terminal window is open with a prompt. On a real Mac this asks first and her own eyes answer.'; }
  };
  Object.keys(STANDIN).forEach(function (k) { var f = STANDIN[k]; TOOLS[k] = function () { var r = f.apply(null, arguments); return k === 'list_reminders' || k === 'add_event' ? r : r + ' (made up for this page)'; }; });

  setInterval(function () {
    if (desk.timerEnd && Date.now() >= desk.timerEnd) {
      desk.timerEnd = 0;
      say(null, [], 'Time is up.');
      TOOLS.say('Time is up');
    }
    paintBar();
  }, 500);

  // ---- the transcript ----
  function addUser(text) {
    var d = el('div', 'chat-message chat-user', text);
    transcript.appendChild(d);
    transcript.scrollTop = transcript.scrollHeight;
  }
  function say(_, calls, text, extra, done) {
    text = String(text || '').replace(/^#{1,6} .*\n+/gm, '');  // the stand-in likes a markdown header; a chat reply has none
    var code = text.indexOf('```') >= 0;
    text = text.slice(0, code ? 2400 : 1200); // no upstream gets to fill the transcript
    var d = el('div', 'chat-message');
    (calls || []).forEach(function (c) { d.appendChild(el('div', 'chat-tool-call', c)); });
    var body = el('div', 'chat-message-content');
    body.style.whiteSpace = 'pre-line';
    d.appendChild(body);
    transcript.appendChild(d);
    var i = 0;
    // Model text goes in as text nodes only, never innerHTML. Every ``` fence becomes a code box with a Copy button,
    // the same as the Mac and iPhone apps; a fence left open by the length cap still renders as code.
    function fill(t) {
      body.textContent = '';
      t.split('```').forEach(function (part, k) {
        if (k % 2 === 0) { if (part.replace(/^\n+|\n+$/g, '')) body.appendChild(document.createTextNode(part.replace(/^\n+|\n+$/g, ''))); return; }
        var fence = part.match(/^([\w+-]*)\n/), src = part.replace(/^[\w+-]*\n/, '').replace(/\n$/, ''), box = el('div', 'chat-code');
        var btn = el('button', 'chat-copy', 'Copy'); btn.type = 'button'; btn.setAttribute('aria-label', 'Copy this code');
        btn.onclick = function () {
          var done = function () { btn.textContent = 'Copied'; setTimeout(function () { btn.textContent = 'Copy'; }, 1500); };
          if (navigator.clipboard) navigator.clipboard.writeText(src).then(done, done); else done();
        };
        var pre = el('pre', ''); Highlight.paint(pre, src, fence ? fence[1] : ''); box.appendChild(btn); box.appendChild(pre); body.appendChild(box);
      });
    }
    // One step per painted frame, sized by the time since the last one, so the pace is even on any screen.
    // A step counts at most 32ms: after a stall (a painting, a hidden tab) she types on instead of dumping a chunk.
    var last = 0;
    (function type(now) {
      var ms = now && last ? Math.min(now - last, 32) : 16;
      last = now;
      i = typing && !rush && !document.hidden ? Math.min(text.length, i + ms * typing * (code ? 2.5 : 1)) : text.length;
      fill(text.slice(0, i));
      transcript.scrollTop = transcript.scrollHeight;
      if (i < text.length) return requestAnimationFrame(type);
      if (extra && extra.node) { var pic = el('div', 'chat-logo'); pic.appendChild(extra.node); d.appendChild(pic); }
      if (extra && extra.source) d.appendChild(el('div', 'chat-source', extra.source));
      var all = transcript.querySelectorAll('.chat-message');
      for (var k = 0; k < all.length - 14; k++) all[k].remove();
      transcript.scrollTop = transcript.scrollHeight;
      if (done) done();
    })();
  }

  var SMALLTALK = [
    [/^(?:hi|hello|hey|yo|good (?:morning|evening|afternoon))\b/i, "Hi. Ask me something, or tell me to do something and watch the display."],
    [/^(?:thanks|thank you|cheers|nice|cool)\b/i, 'Any time.'],
    [/^(?:who are you|what are you)\b/i, "I'm Samantha, a few small models trained to run your computer. I look facts up instead of guessing, and I have hands for the Mac I live on."],
    [/^(?:what can you do|help|what do you do)\b/i, 'Open apps and sites, search, set the volume, play and skip music, timers, notes, reminders, weather, screenshots, logos, arithmetic, and look things up. Try "set a timer for 1 minute" or "who painted the mona lisa".']
  ];
  var faq = null;
  function fromFaq(q) {
    if (!faq) return null;
    var kq = S.keywords(q), best = null, top = 0;
    faq.forEach(function (f) {
      var kh = S.keywords(f.q), shared = kq.filter(function (k) { return kh.indexOf(k) >= 0; }).length;
      var score = shared / Math.sqrt((kq.length || 1) * (kh.length || 1));
      if (score > top) { top = score; best = f; }
    });
    return top >= 0.5 ? best.a : null;
  }

  // ---- the hero line narrates the demo: what she is doing right now, typed out, then back to the tagline. Joshua Tree's eyebrow does the same. ----
  var heroTyping = 0, backTimer = 0, userTagline = false;
  function say_hero(text) {
    clearTimeout(heroTyping); clearTimeout(backTimer);
    if (reduceMotion) { narr.textContent = text; return; }
    var i = 0;
    (function type() { narr.textContent = text.slice(0, ++i); if (i < text.length) heroTyping = setTimeout(type, 16); })();
  }
  var STORY = {
    navigate: function (a) { return 'Using ' + a + ' for you, step by step. On your computer she shows the steps first.'; },
    paint: function () { return 'Rebuilding a painting from 30,000 squares.'; },
    draw: function (a) { return 'Imagining ' + (a.length > 50 ? a.slice(0, 50).replace(/\s+\S*$/, '') : a) + ', then rebuilding it square by square.'; },
    make_logo: function () { return 'Designing a logo dial by dial. Her model picks, the code draws.'; },
    set_volume: function () { return 'Turning the volume.'; },
    open_app: function () { return 'Opening an app.'; },
    open_url: function () { return 'Opening a site.'; },
    web_search: function () { return 'Searching the web for you.'; },
    weather: function () { return 'Checking the weather live.'; },
    timer: function () { return 'Starting a timer.'; },
    jt_status: function () { return 'Looking at Joshua Tree: version, open pull requests, whether its test machine is up.'; },
    jt_boot: function () { return 'Booting Joshua Tree in qemu, no window. On a real Mac it asks first.'; },
    jt_stop: function () { return 'Stopping Joshua Tree. On a real Mac it asks first.'; },
    jt_log: function () { return 'Reading the last lines of Joshua Tree\'s serial log.'; },
    jt_type: function () { return 'Typing into Joshua Tree key by key. On a real Mac it asks first.'; },
    jt_screenshot: function () { return 'Asking qemu for a picture of Joshua Tree\'s screen.'; },
    jt_look: function () { return 'Screenshotting Joshua Tree, then looking at it. On a real Mac it asks first.'; },
    new_note: function () { return 'Writing a note. On a real Mac it asks first.'; },
    new_reminder: function () { return 'Adding a reminder. On a real Mac it asks first.'; },
    music: function () { return 'Driving the music player.'; },
    screenshot: function () { return 'Taking a screenshot.'; },
    set_heading: function () { return 'Rewriting this page. Only on your screen.'; },
    scroll_to: function () { return 'Scrolling this page for you.'; },
    theme: function () { return 'Switching this page between light and dark.'; },
    effect: function (a) { return a === 'none' ? 'Taking the effects off this page.' : 'Putting an effect over this page. Only on your screen.'; },
    reset_page: function () { return 'Putting the page back the way Joshua left it.'; }
  };
  function narrate(tool, arg) {
    if (userTagline || tool === 'set_tagline') return;
    var line = (STORY[tool] || function () { return 'Using her ' + tool.replace(/_/g, ' ') + ' tool. No model needed.'; })(String(arg || ''));
    say_hero(line);
    backTimer = setTimeout(function () { say_hero(original.narr); }, 7000);
  }

  // ---- computer use: the display, walking the live Wikipedia ----
  function drawPage(p) {
    return function (page, at, mark) {
      D.show('walk', page ? page.url : 'wikipedia.org', function (b) {
        var steps = el('ol', 'nav-steps');
        p.steps.forEach(function (s, i) { steps.appendChild(el('li', i < at ? 'done' : i === at ? 'now' : '', N.words(s))); });
        b.appendChild(steps);
        if (!page) return;
        b.appendChild(el('b', 'nav-title', page.title));
        var text = mark && mark.para || page.paras.filter(function (t) { return t.length > 80; })[0] || '', row = el('p', 'nav-text');
        var from = mark && mark.name ? text.indexOf(mark.name) : -1, start = from > 160 ? from - 120 : 0;
        text = (start ? '\u2026' : '') + text.slice(start, start + 340); from = mark && mark.name ? text.indexOf(mark.name) : -1;
        if (from >= 0) { row.append(text.slice(0, from), el('mark', 'nav-hit', mark.name), text.slice(from + mark.name.length)); }
        else if (mark && mark.para) row.appendChild(el('mark', '', text)); else row.textContent = text;
        b.appendChild(row);
      });
    };
  }
  function pause() { return new Promise(function (go) { setTimeout(go, reduceMotion || rush ? 0 : 1100); }); }
  function navigate(p, lang) {
    var call = 'navigate(' + p.target + ': ' + p.steps.map(N.words).join(' \u2192 ') + ')';
    narrate('navigate', p.target);
    if (p.kind === 'site') {
      if (!/^(?:[a-z]{2}\.)?wikipedia(?:\.org)?$/.test(p.target)) return Promise.resolve({ calls: [call], text: 'A web page may not steer other sites, so here I can only walk Wikipedia. On your computer I do this on any site: I show you those steps, you say yes once, and I stop if anything is not where you said.' });
      return N.walk(p, lang, drawPage(p), pause).then(function (o) { return { calls: [call], text: o.text, source: o.source && 'Read live on ' + o.source }; });
    }
    var typed = '';
    p.steps.forEach(function (s) {
      if (s[0] === 'type') { typed = s[1]; if (p.target === 'Notes') { desk.notes.push(typed); save('notes', desk.notes); } }
    });
    var shown = p.target === 'Calculator' && typed ? S.util.calculate(typed) : typed;
    if (p.target === 'Notes') D.open('Notes'); else D.card(p.target, shown || 'Done.');
    return pause().then(function () { return { calls: [call], text: (shown ? (p.target === 'Calculator' ? shown : 'Typed "' + shown + '" into ' + p.target + '.') : 'Done in ' + p.target + '.') + ' On your computer I show the steps first and wait for your yes.' }; });
  }

  function runTool(tool, arg) {
    narrate(tool, arg);
    var call = tool + '(' + String(arg == null ? '' : arg).trim() + ')';  // as her apps show it
    return Promise.resolve(TOOLS[tool](arg)).then(function (out) {
      return typeof out === 'string' ? { call: call, text: out } : { call: call, text: out.text, node: out.node };
    });
  }

  // multi-step: on the Mac her model drives this. Here, steps that each route on their own run in order.
  function agent(q) {
    if (/\b(?:hacker news|hn)\b/i.test(q)) {
      return fetch('https://hacker-news.firebaseio.com/v0/topstories.json').then(function (r) { return r.json(); }).then(function (ids) {
        return Promise.all(ids.slice(0, 3).map(function (id) {
          return fetch('https://hacker-news.firebaseio.com/v0/item/' + id + '.json').then(function (r) { return r.json(); });
        }));
      }).then(function (items) {
        return { calls: ['read_page(https://news.ycombinator.com)'], source: 'Live from Hacker News, just now',
                 text: 'Top of Hacker News right now:\n' + items.map(function (it, i) { return (i + 1) + '. ' + it.title + ' (' + it.score + ' points)'; }).join('\n') };
      }).catch(function () { return { calls: [], text: "I couldn't reach Hacker News." }; });
    }
    var parts = S.bare(q).split(/\s*(?:,? and then |,? then |,? and )\s*/i).map(function (p) {
      return S.route(p.replace(/^(?:tell me|show me|give me|read me)\s+(?:my |the )?/i, ''));
    });
    if (parts.length < 2 || !parts.every(function (r) { return r && r.tool; }))
      return lookup(q);   // not steps after all ("play it cool", "make the dog bigger"): she answers it like anything else
    var calls = [], last = '';
    return parts.reduce(function (chain, r) {
      return chain.then(function () { return runTool(r.tool, r.arg); }).then(function (o) { calls.push(o.call); last = o.text; });
    }, Promise.resolve()).then(function () { return { calls: calls, text: last }; });
  }

  // Real feedback (feedback.py) writes to a file only the real Mac has; the landing page has nowhere private to put
  // it, so it says so instead of pretending, same words either way. Caught here first, before any route or tool.
  var FEEDBACK_UP = /^(?:good|thanks,? that'?s right|👍|\+1)[.!]*$/i;
  var FEEDBACK_DOWN = /^(?:bad|wrong|that'?s not what i meant|👎|-1)[.!]*$/i;
  var FEEDBACK_CORRECTION = /^wrong,?\s*i meant\s+.+$/i;
  var FEEDBACK_SUMMARY = /^(?:how am i rating you|show my feedback)\??$/i;
  // "again" here is the same follow-up as followup.py, kept simple on purpose: the page has no server-side
  // history to rebuild "again for X" from, so it only repeats the last real demo command outright.
  var AGAIN = /^(?:again|do (?:that|it) again|one more time|repeat that|same again|once more)$/i;

  // said to her, not to the desktop: "start over" opens no app and "say something nice" is not read out word for word
  var HERS = /^(?:say something(?: \w+)?|make me (?:laugh|smile)|cheer me up|open up(?: to me)?|start over)$/i;
  // "take a photo of a fox", "make me a wide picture of the sea", "draw a fox as a sketch": what to picture, in the person's own words, or ''
  var PICTURE = /^(?:(?:paint|repaint|draw|imagine|sketch|illustrate)(?: me| us)? |(?:generate|make|create|take|show|give|get|do)(?: me| us)? (?=(?:an? |the |some |another )?(?:[\w-]+ ){0,3}(?:image|picture|painting|drawing|photo|photograph|pic|portrait|illustration)s? of ))(.+)$/i;
  function picture(plain) { var m = PICTURE.exec(plain); return m ? m[1].trim() : ''; }

  function answer(q) {
    // someone may be in danger: before anything else reads the words. She answers a crisis herself, and when she can't, or leaves the number out, the fixed words are here
    var help = S.urgent(q);
    if (help) return /findahelpline/.test(help) ? lookup(q).then(function (a) { return /\b988\b/.test(a.text) ? a : { text: help }; }) : Promise.resolve({ text: help });
    var bareQ = S.bare(q);
    if (AGAIN.test(bareQ))
      return lastCommand ? answer(lastCommand) : Promise.resolve({ text: 'Nothing to do again yet.' });
    if (FEEDBACK_UP.test(bareQ) || FEEDBACK_DOWN.test(bareQ) || FEEDBACK_CORRECTION.test(bareQ) || FEEDBACK_SUMMARY.test(bareQ))
      return Promise.resolve({ text: "On her real Mac that rating is saved locally so she learns from it." });
    lastCommand = q;
    if (HERS.test(bareQ)) return lookup(q);
    if (/^(?:show me|switch to|try|be on)(?: you on| yourself on| the)? (?:mac|windows|linux|joshua tree)$/i.test(bareQ))
      return Promise.resolve({ calls: [], text: 'This page is no system in particular. On your own computer I run on Mac, Windows, Linux and Joshua Tree.' });
    // Spanish, French, German, Portuguese, Italian: the English command it means, then the same road, and a reply in that language
    var spoken = !S.route(q) && !S.exact(q) && L.english(q);
    if (spoken) {
      var p2 = N.plan(spoken[0], appOf);
      return (p2 ? navigate(p2, spoken[1]) : answer(spoken[0])).then(function (a) {
        lastCommand = q;
        return { calls: [L.names[spoken[1]] + ': ' + spoken[0]].concat(a.calls || []), text: L.reply(a.text || '', spoken[1]), node: a.node, source: a.source };
      });
    }
    var p1 = N.plan(q, appOf);
    if (p1) return navigate(p1);
    var exact = S.exact(q);
    if (exact) return Promise.resolve({ text: exact, big: true });
    // bare() strips "can you", "please" and the rest, the same as every other command
    var pic = picture(S.bare(q));
    if (pic) return runTool('paint', pic).then(function (o) { return { calls: [o.call], text: o.text, node: o.node }; });
    var steps = S.chain(q);
    if (steps) return steps.reduce(function (chain, r) {
      return chain.then(function (acc) { return runTool(r.tool, r.arg).then(function (o) { acc.calls.push(o.call); acc.text.push(o.text); return acc; }); });
    }, Promise.resolve({ calls: [], text: [] })).then(function (a) { return { calls: a.calls, text: a.text.join('\n') }; });
    var r = S.pageRoute(q, names()) || S.route(q);
    if (r && r.tool === 'edit_last_draft') return lookup(q);   // "make it night time", "make it shorter": she knows what it is, from the turns before
    if (r && r.tool === 'open_url' && also(r.arg)) r = { tool: 'open_app', arg: r.arg };   // "open file explorer" is an app, not a site
    if (r && r.tool) return runTool(r.tool, r.arg).then(function (o) { return { calls: [o.call], text: o.text, node: o.node }; });
    if (r && r.agent) return agent(q);
    for (var i = 0; i < SMALLTALK.length; i++) if (SMALLTALK[i][0].test(q.trim())) return Promise.resolve({ text: SMALLTALK[i][1] });
    if (S.isProject(q)) {
      var known = fromFaq(q);
      if (known) return Promise.resolve({ text: known, source: 'From the project FAQ' });
    }
    // No rule matched: talk. She answers, looks it up, or names something to do, and only then does a model pick a tool.
    return lookup(q);
  }

  // "make it night time" comes back as "draw a red fox in the snow at night": the rules get it first, then the picker, whose pick has to pass the guard.
  function act(cmd, q) {
    var r = S.pageRoute(cmd, names()) || S.route(cmd), pic = picture(S.bare(cmd));
    if (pic) return runTool('paint', pic).then(function (o) { return { calls: [o.call], text: o.text, node: o.node }; });
    if (r && r.tool) return runTool(r.tool, r.arg).then(function (o) { return { calls: [o.call], text: o.text, node: o.node }; });
    return fetch('/api/pick', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ q: cmd, sections: names() }) })
      .then(function (res) { return res.json(); })
      .then(function (p) {
        if (p && p.tool && TOOLS[p.tool] && S.sound(p.tool, p.arg, cmd, names()))
          return runTool(p.tool, String(p.arg || '')).then(function (o) { return { calls: ['no rule for that, so a model picked:', o.call], text: o.text, node: o.node }; });
        return { text: "I can't do that one on this page. On your own computer I might." };
      }).catch(function () { return { text: "I couldn't reach my tools just now." }; });
  }

  // What was said on this page, so "how old is he" has a he. It lives here, goes with the next message, and is gone when the page closes.
  var turns = [];
  function said(q, text) {
    turns.push({ role: 'user', content: q }, { role: 'assistant', content: String(text || '').slice(0, 600) });
    turns = turns.slice(-12);
  }
  function lookup(q, handsUsed) {
    return fetch('/api/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ q: q, turns: turns, hands: !handsUsed }) })
      .then(function (res) { return res.json(); })
      .then(function (d) {
        if (d.do && !handsUsed) return act(d.do, q);
        return { text: d.answer, source: d.source ? d.source + (d.read ? ', read by the 70B stand-in' : '') : '' };
      })
      .catch(function () { return { text: "I couldn't reach my lookup just now." }; });
  }

  // Typed while she answers: held, shown above the box like Claude Code's queue. Typing again overwrites it;
  // Send now finishes her current reply at once and sends it.
  function showQueued() {
    if (!queued) {
      queued = el('div', 'chat-queued');
      queued.style.cssText = 'display:none;align-items:center;gap:8px;font-size:13px;color:var(--muted);padding:4px 2px';
      var now = el('button', 'chat-send-now', 'Send now'); now.type = 'button';
      now.style.cssText = 'font:inherit;font-size:13px;padding:2px 10px;border:1px solid var(--line);border-radius:var(--r-pill);background:var(--bg);color:var(--fg);cursor:pointer';
      now.onclick = function () { rush = true; };
      queued.appendChild(el('span', 'chat-queued-text')); queued.appendChild(now);
      input.parentNode.parentNode.insertBefore(queued, input.parentNode);
    }
    queued.style.display = pending ? 'flex' : 'none';
    if (pending) queued.firstChild.textContent = 'Queued: ' + pending.q;
  }

  // what goes on the display when a tool has no picture of its own: the code she wrote, or what she found, big.
  // Talk stays in the chat, and so does anything about the page, the sound or the display itself
  var QUIET = /^(?:set_volume|music|say|screenshot|current_tab|clipboard|open_app|open_url|paint|draw)$/;
  function screen(q, a) {
    var text = a.text || '', call = (a.calls || []).slice(-1)[0] || '', tool = call.split('(')[0], fence = /```([\w+-]*)\n([\s\S]*?)(?:```|$)/.exec(text);
    if (fence) return D.code(fence[2].replace(/\n$/, ''), fence[1]);
    if (/^\s*(?:def|function|class|import|from|const|let|var|func|#include|public|int main)\b.*[({:;]/.test(text) || /^#include/.test(text)) return D.code(text);   // code sent without a fence
    if (!text || PAGE[tool] || QUIET.test(tool) || !(call || a.source || a.big)) return;
    D.card(q, text, a.source);
  }

  function send(question, done) {
    var q = (question || input.value).trim().slice(0, 200);
    if (!q) return;
    // She is still answering: don't drop what was typed, hold it and send it the moment she's free.
    if (busy) { pending = { q: q, done: done }; input.value = ''; showQueued(); return; }
    busy = true; Stage.yours(); Stage.busy(true);
    input.value = '';
    addUser(q);
    var finish = function () {
      busy = false; Stage.busy(false); rush = false; paintBar(); if (done) done();
      if (pending) { var p = pending; pending = null; showQueued(); send(p.q, p.done); }
    };
    var built = !isLive && BUILT.filter(function (b) { return b[0].test(q); })[0];
    if (built) {   // one of the programs in the film: show the recording, and say plainly what it is
      D.film('reel/code/' + built[1] + '.mp4', built[2], 'A recording from samantha code. A big hosted model wrote this one.');
      said(q, built[3]);
      return say(null, ['samantha code'], built[3], null, finish);
    }
    var ours = !isLive && WORKSHOP.filter(function (b) { return b[0].test(q); })[0];
    if (ours) {
      D.film('reel/play/' + ours[1] + '.mp4?v=1', ours[2], 'An experiment by Claude, who helps build her.', 'play/' + ours[1] + '.html', 'Try it yourself');
      said(q, ours[3]);
      return say(null, [], ours[3], null, finish);
    }
    if (isLive) {
      fetch(LOCAL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model: 'samantha', messages: [{ role: 'user', content: q }] }) })
        .then(function (r) { return r.json(); })
        .then(function (d) { say(null, [], ((d.choices || [])[0] || { message: { content: 'No response.' } }).message.content, null, finish); })
        .catch(function (e) { say(null, [], 'Error: ' + e, null, finish); });
      return;
    }
    var seen = D.views();
    answer(q).then(function (a) { said(q, a.text); if (D.views() === seen) screen(q, a); say(null, a.calls, a.text || '', { node: a.node, source: a.source }, finish); });
  }

  // The programs in the hero film (web/reel/code, recorded with trailer/film/terminal.py): asked for here, the recording
  // plays on her display. [what the request looks like, the clip, the window's title, what she says]. docs/BUILT.md has each
  // request word for word, how long it took and the code she wrote.
  var BUILT = [
    [/firework/i, '1-go', 'Fireworks, in Go', 'Fireworks over a city, written in Go. Two requests, two and a half minutes.'],
    [/mountain.*\bin c\b|\bin c\b.*mountain/i, '2-c', 'Sunrise flight, in C', 'A flight over mountains at sunrise, in one file of C. Two requests, six and a half minutes.'],
    [/dungeon.*\bawk\b|\bawk\b.*dungeon/i, '3-awk', 'A dungeon, in awk', 'A dungeon to walk through, in awk, a tool made for text files. Two requests, five and a half minutes.'],
    [/\bglim\b|(invent|make up|your own) .*language/i, '4-glim', 'Glim, a new language', 'A language called Glim, its compiler in Rust, and this ray tracer written in Glim. Two requests, eleven minutes.'],
    [/nand/i, '5-nand', 'A computer from NAND gates', 'A small computer made of 2,734 NAND gates. Its own program paints the picture on the left. Four requests, thirteen minutes.'],
    [/rubik/i, '6-cube', 'A cube, in JavaScript', "A Rubik's cube that mixes itself up and turns itself back, in JavaScript. Four requests, twelve and a half minutes."],
    [/storm|lighthouse.*\bswift\b|\bswift\b.*lighthouse/i, '7-storm', 'A storm, in Swift', 'A lighthouse in a storm, written in Swift. Five requests, six minutes.']
  ];

  // Claude's experiments (workshop/): asked for, the recording plays with a link to the real thing. [request, name, title, her line]
  var WORKSHOP = [
    [/two sheets|three words from two/i, 'sheets', 'Two sheets, three words', 'Claude made this one. Open it to type your own and print them.'],
    [/sound that is two pictures|one sound,? two pictures/i, 'sound', 'One sound, two pictures', 'Claude made this one. The clip is silent; open it to hear it.'],
    [/words hidden in (four )?blocks|word blocks/i, 'shadow', 'Three words, four blocks', 'Claude made these. One set of blocks, three shadows, three words.'],
    [/frozen in dust|gallop.*dust/i, 'dust', 'A gallop frozen in dust', 'Claude made this one, not me. Eleven photographs from 1878 are in that dust at once.'],
    [/hidden in clear glass/i, 'glass', 'A picture hidden in clear glass', 'Claude made this one. Its ripples bend sunlight into the picture.'],
    [/tree from one seed/i, 'tree', 'A tree from one seed', 'Claude made this one. One cell, one rule of 8,320 numbers.'],
    [/snake that draws itself|ouroboros/i, 'snake', 'The snake that draws itself', "Claude's. Its scales are the program that draws it."]
  ];

  // what the box offers as you type, the things that show most first. Nothing here moves the visitor's page
  var OFFER = [
    'open wikipedia, search for alan turing and tell me when he was born',
    'abre es.wikipedia.org', 'draw a lighthouse at dusk',
    'in notes, type buy milk', 'take a screenshot', 'quelle heure est-il à Londres',
    'play some music', 'open wikipedia, search for enigma machine, click rotor and read it', 'wie ist das Wetter in Berlin',
    'what is 17*23',
    'remind me to call mom tomorrow at 9', 'show me the files in ~/Documents', 'set a timer for 1 minute', 'set the volume to 40',
    'make me a logo for a surf school', 'paint the mona lisa', 'write a python function that reverses a string',
    'abre wikipedia.org, busca Ada Lovelace y lee la página', 'who painted the mona lisa', 'translate hello to french', "what's the weather in tokyo",
    'convert 72 f to c', 'is 91 prime', 'make a password', 'morse code sos', 'boot joshua tree', 'draw a fox in the snow', 'que horas são em Tóquio',
    'write a JavaScript function that debounces another function', 'paint the eniac', 'grayscale cat.png'];
  var MORE = ['open textedit and type hello from Samantha', 'in calculator, type 17*23', 'convert 5 miles to km', 'what is on my clipboard', 'define serendipity', 'uptime', 'what apps are running', 'word count of the quick brown fox', 'scroll to the questions', 'reset the page', 'boot joshua tree', 'what did joshua tree say', 'type ls into joshua tree and press enter', 'screenshot joshua tree', 'what is joshua tree showing', 'stop joshua tree', 'what are my reminders', 'search notes for eggs', 'what apps are running', 'turn on dark mode', 'git status', 'recent commits', 'take a note pick up milk', 'set a timer for 1 minute', 'open chrome and go to github.com', 'change the title to Hello there', 'draw a robot reading a book', 'draw a sailboat on a calm lake', 'imagine a city on the moon', 'do a barrel roll', 'tip on 45', 'roman numerals for 2026', 'sha256 of turing', 'base64 encode hello', 'morse sos', 'flip a coin', 'generate a strong password',
              'make a uuid', 'random number between 1 and 100', 'count words in the quick brown fox', 'reverse the text hello', 'what day is it',
              'convert 5 km to miles', 'calculate 15% of 80', 'factor 84', 'time in london', 'days until halloween', 'how much disk space do i have', 'edit notes.md: make it shorter', 'write a python script that prints the date to today.py'];

  function startDemo() {
    statusEl.textContent = 'Live demo. Bigger models on Cloudflare stand in for the small ones that run on your computer.'; original.narr = statusEl.textContent;
    say(null, [], "Ask me anything. Everyday commands work in six languages. What I do shows on the display.");
    var suggest = $('chat-suggest');
    OFFER.concat(MORE).forEach(function (q) { var o = document.createElement('option'); o.value = q; suggest.appendChild(o); });
    fetch('faq.json').then(function (r) { return r.json(); }).then(function (f) { faq = f; }).catch(function () {});
  }

  $('chat-send').addEventListener('click', function () { lastUser = Date.now(); send(); });
  input.addEventListener('keydown', function (e) { if (e.key === 'Enter') { e.preventDefault(); lastUser = Date.now(); send(); } });
  // the examples further down the page: a tap says one to her, up in the hero
  document.querySelectorAll('[data-say]').forEach(function (b) {
    b.addEventListener('click', function () { lastUser = Date.now(); go($('try')); send(b.dataset.say); });
  });
  // you clicked the film itself: something to do is waiting, and the cursor is in her box
  $('try').addEventListener('samantha:hello', function (e) {
    if (e.detail.focus) input.focus({ preventScroll: true });
  });

  // ---- borrowed from Joshua Tree's landing: sections ease in on scroll, and the demo can fill the screen ----
  (function () {
    document.documentElement.classList.add('js');
    var secs = Array.prototype.slice.call(document.querySelectorAll('section'));
    if ('IntersectionObserver' in window && !reduceMotion) {
      var io = new IntersectionObserver(function (es) {
        es.forEach(function (e) { if (e.isIntersecting) { e.target.classList.add('in'); io.unobserve(e.target); } });
      }, { threshold: 0.06, rootMargin: '0px 0px -6% 0px' });
      secs.forEach(function (s) { s.classList.add('reveal'); io.observe(s); });
    }
    var btn = $('demo-full'), card = btn && btn.closest('.hero');
    function setFull(on) {
      card.classList.toggle('full', on); document.documentElement.classList.toggle('noscroll', on);
      btn.textContent = on ? 'Exit full screen' : 'Full screen'; btn.setAttribute('aria-pressed', on ? 'true' : 'false');
      if (on) input.focus();
    }
    if (btn && card) {
      btn.addEventListener('click', function () { setFull(!card.classList.contains('full')); });
      document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && card.classList.contains('full')) setFull(false); });
    }
  })();

  K.tracks = TRACKS; K.dirs = DIRS;
  D = window.SamanthaDisplay(K);
  paintBar();
  // Joshua's own Mac runs the real thing on a local port. Only look for it when asked (?local) or when the page itself is
  // local: probing localhost from a public page shows every visitor a connection error, or a permission prompt in newer Chrome.
  if (!/[?&]local\b/.test(location.search) && !/^(?:localhost|127\.0\.0\.1)$/.test(location.hostname)) { startDemo(); return; }
  fetch(LOCAL, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ model: 'samantha', messages: [{ role: 'user', content: 'hi' }] }) })
    .then(function (r) {
      if (!r.ok) return startDemo();
      isLive = true;
      document.querySelector('.computer').classList.add('live'); Stage.live();
      statusEl.textContent = 'Live, talking to Samantha on this Mac';
      say(null, [], "I'm Samantha. Live on this Mac. Ask me anything.");
    }).catch(startDemo);
})();
