/* The computer in the demo: a small desktop nobody in particular makes. Windows you can drag, raise and close, a dock whose
   icons are the cells of her tape, and nine apps that really work, for you and for her: demo.js runs her tools through the
   same win() and the same files. Nothing here leaves the page. All text goes in as text nodes, never as HTML. */
(function () {
  // what each system calls its own apps, and the one window they share here
  var SAME = { 'Google Chrome': 'Browser', Safari: 'Browser', Chrome: 'Browser', 'Microsoft Edge': 'Browser', Edge: 'Browser', Firefox: 'Browser', Arc: 'Browser', Brave: 'Browser',
               Finder: 'Files', 'File Explorer': 'Files', TextEdit: 'Text', Notepad: 'Text', iTerm: 'Terminal', Ghostty: 'Terminal', Logo: 'Logo' };
  var CELL = { Browser: '#3352ff', Notes: '#ffc21a', Files: '#1aa7ff', Paint: '#ff2f7d', Calculator: '#087a6d', Music: '#7a3ff2', Terminal: '#0d1230', Reminders: '#cf1f68', Calendar: '#0b6cbd' };
  var ICON = { Browser: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18', Notes: 'M6 4h12v16H6zM9 9h6M9 13h6', Files: 'M3 7h7l2 2h9v10H3z',
               Paint: 'M5 19c4 1 5-1 5-3l8-9-2-2-9 8c-2 0-3 2-2 6', Calculator: 'M6 3h12v18H6zM9 7h6M9 12h.01M12 12h.01M15 12h.01M9 16h.01M12 16h.01M15 16h.01', Music: 'M9 18V6l10-2v12M9 18a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0M19 16a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0',
               Terminal: 'M4 6l5 6-5 6M12 18h8', Reminders: 'M4 7l2 2 3-4M4 16l2 2 3-4M13 7h7M13 17h7', Calendar: 'M4 6h16v14H4zM4 10h16M8 3v5M16 3v5' };
  var INKS = ['#0d1230', '#3352ff', '#7a3ff2', '#cf1f68', '#ffc21a', '#087a6d', '#ffffff'];

  window.SamanthaDesktop = function (K) {
    var el = K.el, desk = K.desk, space = K.space, top = 1, APPS = {}, yours = false;   // yours: what is happening right now came from your own hand
    var paint = document.getElementById('win-Paint'), canvas = document.getElementById('paint-c');

    function button(cls, text, label, run) {
      var b = el('button', cls, text); b.type = 'button';
      if (label) b.setAttribute('aria-label', label);
      b.addEventListener('click', function (e) { mine(run, e); });
      return b;
    }
    function mine(run, a, b) { yours = true; try { run(a, b); } finally { yours = false; } }
    function field(label, value, run) {   // one line you type in, sent with Return
      var i = el('input', 'win-field'); i.type = 'text'; i.value = value || ''; i.setAttribute('aria-label', label); i.placeholder = label; i.autocomplete = 'off'; i.spellcheck = false;
      i.addEventListener('keydown', function (e) { if (e.key === 'Enter' && i.value.trim()) { e.preventDefault(); mine(run, i.value.trim(), i); } });
      return i;
    }
    // a page you write on. A plain element, so her notes and yours read the same way back
    function paper(label, text, changed) {
      var p = el('div', 'win-paper', text); p.setAttribute('role', 'textbox'); p.setAttribute('aria-multiline', 'true'); p.setAttribute('aria-label', label); p.tabIndex = 0; p.spellcheck = false;
      p.contentEditable = 'true';
      p.addEventListener('paste', function (e) { e.preventDefault(); document.execCommand('insertText', false, (e.clipboardData || window.clipboardData).getData('text/plain')); });
      p.addEventListener('input', function () { changed(p.innerText.replace(/\n$/, '')); });
      return p;
    }

    // ---- windows ----
    function raise(w) { w.style.zIndex = ++top; }
    function shut(w) { if (w === paint) space.classList.remove('painting'); else w.remove(); lights(); }
    function closeAll() { space.querySelectorAll('.win').forEach(shut); }
    function frame(w) {
      var bar = w.querySelector('.win-bar'), from = null;
      bar.insertBefore(button('win-x', '', 'Close', function (e) { e.stopPropagation(); shut(w); }), bar.firstChild);
      w.addEventListener('pointerdown', function () { raise(w); keep(w); });
      bar.addEventListener('pointerdown', function (e) {
        if (e.target.closest('button')) return;
        from = { x: e.clientX - w.offsetLeft, y: e.clientY - w.offsetTop }; bar.setPointerCapture(e.pointerId);
      });
      bar.addEventListener('pointermove', function (e) {
        if (!from) return;
        w.style.left = Math.max(0, Math.min(space.clientWidth - w.offsetWidth, e.clientX - from.x)) + 'px';
        w.style.top = Math.max(0, Math.min(space.clientHeight - 40, e.clientY - from.y)) + 'px';
      });
      ['pointerup', 'pointercancel'].forEach(function (n) { bar.addEventListener(n, function () { from = null; }); });
    }
    function keep(w) { clearTimeout(w._away); }
    function win(id, title, build) {
      var name = SAME[id] || id, w = document.getElementById('win-' + name);
      if (!w) {
        w = el('div', 'win'); w.id = 'win-' + name; w.setAttribute('role', 'group');
        var bar = el('div', 'win-bar'); bar.appendChild(el('span', 'win-title')); w.appendChild(bar); w.appendChild(el('div', 'win-body')); frame(w);
        var open = Array.prototype.slice.call(space.querySelectorAll('.win:not(.win-paint)'));
        while (open.length > 3) open.shift().remove();   // four at most, the oldest goes
        var n = open.length, step = Math.min(56, space.clientWidth / 14);
        w.style.left = 16 + ((n * 2 + Object.keys(CELL).indexOf(name) + 1) % 4) * step + 'px'; w.style.top = 14 + (n % 4) * 34 + 'px';
      }
      w.classList.remove('browser');
      w.querySelector('.win-title').textContent = SAME[title] || title; w.setAttribute('aria-label', SAME[title] || title);
      var body = w.querySelector('.win-body'); body.textContent = ''; build(body);
      if (!w.parentNode) {   // a new window always lands whole, on a phone too
        space.appendChild(w); w.style.left = Math.max(6, Math.min(parseFloat(w.style.left), space.clientWidth - w.offsetWidth - 6)) + 'px';
        w.style.top = Math.max(6, Math.min(parseFloat(w.style.top), space.clientHeight - w.offsetHeight - 6)) + 'px';
      }
      keep(w); lights();
      // the tour was mid-step when you took over: its last window stays under yours and goes
      if (K.late() && !yours) { w.style.zIndex = 0; w._away = setTimeout(function () { shut(w); }, 4000); return w; }
      raise(w);
      // on her own tour a window is a glance; one that you opened stays until you close it
      if (K.touring()) w._away = setTimeout(function () { shut(w); }, name === 'Browser' ? 30000 : 9000);
      return w;
    }
    function rows(body, items, empty) {
      if (!items.length) { body.appendChild(el('div', 'win-empty', empty)); return; }
      items.slice(-8).forEach(function (t) { body.appendChild(el('div', 'win-row', t)); });
    }

    // ---- the apps ----
    APPS.Notes = function (b) {
      b.appendChild(paper('Notes', desk.notes.join('\n'), function (t) { desk.notes = t.split('\n'); K.save('notes', desk.notes.filter(function (x) { return x.trim(); })); }));
    };
    APPS.Reminders = function (b) {
      desk.reminders.slice(-8).forEach(function (t) {
        var row = el('div', 'win-do'); row.appendChild(button('win-tick', '', 'Done: ' + t, function () {
          desk.reminders.splice(desk.reminders.indexOf(t), 1); K.save('reminders', desk.reminders); open('Reminders');
        })); row.appendChild(el('span', '', t)); b.appendChild(row);
      });
      b.appendChild(field('Add a reminder', '', function (t) { desk.reminders.push(t); K.save('reminders', desk.reminders); open('Reminders').querySelector('.win-field').focus(); }));
    };
    APPS.Music = function (b) {
      b.appendChild(el('b', 'win-now', desk.playing ? K.tracks[desk.track][0] : 'Paused'));
      var keys = el('div', 'win-keys three');
      [['Back', 'previous'], [desk.playing ? 'Pause' : 'Play', desk.playing ? 'pause' : 'play'], ['Next', 'next']].forEach(function (k) {
        keys.appendChild(button('', k[0], null, function () { K.tools.music(k[1]); K.bar(); open('Music'); }));
      });
      b.appendChild(keys);
      K.tracks.forEach(function (t, i) { b.appendChild(button('win-line' + (desk.playing && i === desk.track ? ' on' : ''), t[0], null, function () { desk.track = i; K.tools.music('play'); K.bar(); open('Music'); })); });
    };
    APPS.Calendar = function (b) {
      var d = new Date(), first = new Date(d.getFullYear(), d.getMonth(), 1).getDay(), days = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate(), g = el('div', 'win-month');
      b.appendChild(el('b', 'win-now', d.toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' })));
      'SMTWTFS'.split('').forEach(function (x) { g.appendChild(el('i', '', x)); });
      for (var i = 0; i < first; i++) g.appendChild(el('span'));
      for (i = 1; i <= days; i++) g.appendChild(el('span', i === d.getDate() ? 'on' : '', String(i)));
      b.appendChild(g);
    };
    APPS.Calculator = function (b, start) {
      var out = el('output', 'win-sum', start || '0'), sum = start || '', keys = el('div', 'win-keys');
      function press(k) {
        if (k === 'C') sum = '';
        else if (k === '=') { var r = K.sum(sum); if (/^-?\d/.test(r)) out.textContent = sum = r; return; }   // half a sum stays as it is
        else sum = (sum + k).slice(0, 24);
        out.textContent = sum || '0';
      }
      '789/456*123-0.=+'.split('').forEach(function (k) { keys.appendChild(button(/[\d.]/.test(k) ? '' : k === '=' ? 'go' : 'op', { '/': '\u00f7', '*': '\u00d7', '-': '\u2212' }[k] || k, { '/': 'Divide', '*': 'Times', '-': 'Minus', '+': 'Plus', '=': 'Equals', '.': 'Point' }[k], function () { press(k); })); });
      b.tabIndex = 0; b.setAttribute('role', 'group'); b.setAttribute('aria-label', 'Calculator: type, or press the keys');
      b.onkeydown = function (e) { var k = e.key === 'Enter' ? '=' : e.key === 'Escape' || e.key === 'Backspace' ? 'C' : e.key; if (/^[\d.+*/=C-]$/.test(k)) { e.preventDefault(); e.stopPropagation(); press(k); } };
      b.appendChild(out); b.appendChild(button('win-clear', 'Clear', null, function () { press('C'); })); b.appendChild(keys);
    };
    APPS.Files = function (b, at) {
      at = at || '~';
      if (at !== '~') b.appendChild(button('win-line', '\u2190 Back', null, function () { files(at.slice(0, at.lastIndexOf('/'))); }));
      K.dirs[at].forEach(function (n) {
        var full = at + '/' + n, dir = K.dirs[full];
        b.appendChild(button('win-line' + (dir ? ' dir' : ''), n, dir ? 'Folder ' + n : 'File ' + n, function () { if (dir) files(full); else if (K.files[full] != null) text(full); else K.ask('make me a logo for turing'); }));
      });
      if (!K.dirs[at].length) b.appendChild(el('div', 'win-empty', 'Empty folder.'));
    };
    APPS.Text = function (b, full) { full = full || '~/notes.txt'; b.appendChild(paper(full, K.files[full], function (t) { K.files[full] = t; })); };
    APPS.Browser = function (b) {
      b.appendChild(address(''));
      ['en.wikipedia.org/wiki/Alan_Turing', 'text.npr.org', 'xkcd.com', 'info.cern.ch'].forEach(function (u) { b.appendChild(button('win-line', u, null, function () { K.touched(); K.tools.open_url(u); })); });
    };
    APPS.Terminal = function (b) {
      var log = el('div', 'win-log'), at = '~', past = [], back = 0, line = el('div', 'win-prompt'), here = el('span', '', '~ $');
      function put(t, cls) { log.appendChild(el('div', cls || '', t)); b.scrollTop = b.scrollHeight; }
      function where(p) { return !p ? at : p === '..' ? (at === '~' ? '~' : at.slice(0, at.lastIndexOf('/'))) : p[0] === '~' ? p.replace(/\/+$/, '') : at + '/' + p.replace(/\/+$/, ''); }
      var SH = {
        help: function () { return 'ls, cd, cat, pwd, echo, date, whoami, clear. Anything else goes to Samantha.'; },
        ls: function (a) { var d = K.dirs[where(a)]; return d ? d.join('  ') || '(empty)' : 'No folder called ' + a; },
        cd: function (a) { var d = a ? where(a) : '~'; if (!K.dirs[d]) return 'No folder called ' + a; at = d; here.textContent = at + ' $'; return ''; },
        cat: function (a) { var f = K.files[where(a)]; return f == null ? 'No file called ' + a : f; },
        pwd: function () { return at; }, echo: function (a) { return a; }, date: function () { return new Date().toString(); }, whoami: function () { return 'you'; },
        clear: function () { log.textContent = ''; return ''; }
      };
      var type = field('Type a command, or just ask', '', function (q, i) {
        put(at + ' $ ' + q, 'you'); past.push(q); back = past.length; i.value = '';
        var m = /^(\S+)\s*(.*)$/.exec(q), f = SH.hasOwnProperty(m[1]) && SH[m[1]];
        if (f) { var said = f(m[2]); if (said) put(said); return; }
        K.answer(q.replace(/^(?:samantha|turing)\s+/i, '')).then(function (a) { (a.calls || []).forEach(function (c) { put(c, 'tool'); }); put(a.text || 'Done.'); type.focus({ preventScroll: true }); });
      });
      type.addEventListener('keydown', function (e) { if ((e.key === 'ArrowUp' || e.key === 'ArrowDown') && past.length) { e.preventDefault(); back = Math.max(0, Math.min(past.length, back + (e.key === 'ArrowUp' ? -1 : 1))); type.value = past[back] || ''; } });
      put('Type help, or ask for something: what is 17*23'); line.appendChild(here); line.appendChild(type); b.appendChild(log); b.appendChild(line); b.classList.add('term');
    };
    function address(url) { return field('Type an address or a search', url.replace(/^https?:\/\//, ''), function (t) { K.touched(); if (/^\S+\.\S+$/.test(t)) K.tools.open_url(t); else K.tools.web_search(t); }); }
    function files(at) { return win('Files', at === '~' ? 'Files' : 'Files: ' + at.slice(2), function (b) { APPS.Files(b, at); }); }
    function text(full) { return win('Text', full.split('/').pop(), function (b) { APPS.Text(b, full); }); }
    function open(name, arg) {
      if (name === 'Paint') { easel(); return paint; }
      if (name === 'Files') return files(arg || '~');
      return win(name, name, function (b) { APPS[name](b, arg); });
    }

    // ---- Paint: her pictures land here, and it's yours to draw on ----
    var ink = INKS[1], last = null;
    function easel() {
      if (!space.classList.contains('painting')) {
        if (!canvas.dataset.used) { canvas.width = 640; canvas.height = 400; var c = canvas.getContext('2d'); c.fillStyle = '#fff'; c.fillRect(0, 0, 640, 400); document.getElementById('paint-title').textContent = 'yours to draw on'; document.getElementById('paint-n').textContent = '0'; }
        space.classList.add('painting');
      }
      raise(paint); lights();
    }
    function at(e) { var r = canvas.getBoundingClientRect(); return [(e.clientX - r.left) * canvas.width / r.width, (e.clientY - r.top) * canvas.height / r.height]; }
    canvas.addEventListener('pointerdown', function (e) { last = at(e); canvas.setPointerCapture(e.pointerId); canvas.dataset.used = '1'; draw(e); });
    canvas.addEventListener('pointermove', function (e) { if (last) draw(e); });
    ['pointerup', 'pointercancel'].forEach(function (n) { canvas.addEventListener(n, function () { last = null; }); });
    function draw(e) {
      var p = at(e), c = canvas.getContext('2d'); c.save(); c.setTransform(1, 0, 0, 1, 0, 0); c.globalAlpha = 1; c.strokeStyle = ink; c.lineWidth = Math.max(3, canvas.width / 90); c.lineCap = 'round';
      c.beginPath(); c.moveTo(last[0], last[1]); c.lineTo(p[0] + .01, p[1]); c.stroke(); c.restore(); last = p;
    }
    var inks = paint.querySelector('.inks');
    INKS.forEach(function (c, i) {
      var b = button('ink', '', ['Navy', 'Cobalt', 'Violet', 'Pink', 'Yellow', 'Teal', 'White'][i], function () { ink = c; inks.querySelectorAll('button').forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); });
      b.style.background = c; b.setAttribute('aria-pressed', String(c === ink)); inks.appendChild(b);
    });
    inks.appendChild(button('ink-new', 'New', 'New empty picture', function () { delete canvas.dataset.used; space.classList.remove('painting'); easel(); }));
    frame(paint);

    // ---- the dock ----
    var dock = document.getElementById('dock');
    Object.keys(CELL).forEach(function (name) {
      var b = button('app', '', name, function () { K.touched(); open(name); }), s = K.svg('svg', { viewBox: '0 0 24 24', 'aria-hidden': 'true' });
      s.appendChild(K.svg('path', { d: ICON[name] })); b.style.setProperty('--cell', CELL[name]); b.dataset.app = name; b.title = name; b.appendChild(s); dock.appendChild(b);
    });
    function lights() { dock.querySelectorAll('.app').forEach(function (b) { b.classList.toggle('open', b.dataset.app === 'Paint' ? space.classList.contains('painting') : !!document.getElementById('win-' + b.dataset.app)); }); }
    var icons = document.getElementById('desk-icons');
    [['notes.txt', '~/notes.txt'], ['todo.md', '~/Documents/todo.md'], ['ideas.txt', '~/Documents/ideas.txt']].forEach(function (f) { icons.appendChild(button('desk-icon', f[0], 'Open ' + f[0], function () { K.touched(); text(f[1]); })); });

    return { win: win, rows: rows, open: open, files: files, text: text, address: address, closeAll: closeAll, easel: easel, has: function (n) { return !!APPS[SAME[n] || n] || n === 'Paint'; }, name: function (n) { return SAME[n] || n; } };
  };
})();
