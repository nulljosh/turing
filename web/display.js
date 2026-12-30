/* Her display: the one window under the headline. It runs the film of her until she does something for you, then it shows
   that: a live page, a picture, a logo, a list, an answer, a recording of a program she built. Nothing on it opens, drags or closes; you ask in the chat.
   Everything here stays on the page. All text goes in as text nodes, never as HTML. */
(function () {
  // what each system calls the few things she can show here
  var SAME = { Finder: 'Files', 'File Explorer': 'Files' };

  window.SamanthaDisplay = function (K) {
    var el = K.el, desk = K.desk, space = K.space, hero = space.closest('.hero'), views = 0, APPS = {};
    var body = document.getElementById('screen-body'), title = document.getElementById('screen-title');

    function up() { views++; hero.classList.add('showing'); K.shown(); }
    // kind picks the look in landing.css: page, art, list, card
    function show(kind, heading, build) {
      if (window.SamanthaLive) window.SamanthaLive.stop();   // an animation of hers ends when something else is shown
      space.classList.remove('painting');
      title.textContent = heading; body.className = 'v-' + kind; body.textContent = ''; build(body); body.scrollTop = 0;
      up();
    }
    function list(heading, items, empty) {
      show('list', heading, function (b) {
        if (!items.length) b.appendChild(el('p', 'none', empty));
        items.slice(-8).forEach(function (t) { b.appendChild(el('p', '', t)); });
      });
    }
    // one answer, big. A long one is set smaller and scrolls
    function card(heading, text, small) {
      show('card' + (text.length > 160 ? ' long' : ''), heading, function (b) { b.appendChild(el('p', '', text)); if (small) b.appendChild(el('small', '', small)); });
    }
    function code(src, lang) { show('code', lang || 'Code', function (b) { var pre = el('pre'); Highlight.paint(pre, src, lang || ''); b.appendChild(pre); }); }
    // one of her own coder's animations (web/hers), running here and now, until the display shows something else
    function live(job, heading, note) {
      var c = document.createElement('canvas');
      show('film', heading, function (b) {
        c.width = 160; c.height = 90; c.className = 'live-win'; c.setAttribute('role', 'img'); c.setAttribute('aria-label', heading);
        b.appendChild(c); b.appendChild(el('small', '', note));
      });
      window.SamanthaLive.run(job, c, function (why) { console.warn(heading, why); });   // after show: that stops what ran before
    }
    // something she built in her coding terminal: the recording plays here, with a line under it saying what it is
    function film(src, heading, note, url, label) {
      show('film', heading, function (b) {
        var v = document.createElement('video'), still = matchMedia('(prefers-reduced-motion: reduce)').matches;
        v.src = src; v.muted = true; v.loop = true; v.playsInline = true; v.controls = still; v.setAttribute('playsinline', ''); v.setAttribute('aria-label', note);
        b.appendChild(v); b.appendChild(el('small', '', note));
        if (url) { var go = el('a', 'win-link', label); go.href = url; go.target = '_blank'; go.rel = 'noopener'; b.appendChild(go); }
        if (!still) { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
      });
    }
    function painting() { space.classList.add('painting'); up(); }   // paint.js draws it and names it

    APPS.Notes = function () { list('Notes', desk.notes.filter(function (t) { return t.trim(); }), 'No notes yet.'); };
    APPS.Reminders = function () { list('Reminders', desk.reminders, 'No reminders yet.'); };
    APPS.Files = function (at) { at = at || '~'; list(at === '~' ? 'Home folder' : at.slice(2), K.dirs[at], 'Empty folder.'); };
    APPS.Music = function () { card('Music', K.tracks[desk.track][0], desk.playing ? 'Playing now' : 'Paused'); };
    APPS.Calendar = function () {
      var d = new Date(), first = new Date(d.getFullYear(), d.getMonth(), 1).getDay(), days = new Date(d.getFullYear(), d.getMonth() + 1, 0).getDate();
      show('month', d.toLocaleDateString([], { weekday: 'long', month: 'long', day: 'numeric' }), function (b) {
        'SMTWTFS'.split('').forEach(function (x) { b.appendChild(el('i', '', x)); });
        for (var i = 0; i < first; i++) b.appendChild(el('span'));
        for (i = 1; i <= days; i++) b.appendChild(el('span', i === d.getDate() ? 'on' : '', String(i)));
      });
    };

    return { show: show, card: card, code: code, film: film, live: live, painting: painting, views: function () { return views; },
             has: function (n) { return !!APPS[SAME[n] || n]; }, open: function (n, at) { APPS[SAME[n] || n](at); } };
  };
})();
