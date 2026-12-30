// The top of the page is one display and her chat, in one of three states:
//   auto     the film runs in a window under the headline (reel/hero-loop.mp4, cut from the trailer by trailer/film/render.py --loop) and
//            her chat shows what she was asked in it
//   yours    you clicked or typed: the chat is yours, and the film gives way to what she does the moment she does something
//            (hero has the class "showing": display.js, demo.js)
//   playing  the whole trailer, with sound, in the same place
// After a quiet while the film takes over again. Her last screen and your chat are kept, and the next click brings them back.
(function () {
  var QUIET = 20000, WRITING = 45000;   // how long nothing has to happen before the film returns; longer in the middle of a sentence
  var PACE = 0.75;   // the silent film runs at three quarters speed, so each picture and its line can be read; the trailer has sound and keeps its own
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches, fine = matchMedia('(pointer: fine)').matches;
  var hero = document.querySelector('.hero'), v = document.querySelector('.hero-video'), stop = document.querySelector('.hero-stop'), chat = document.getElementById('film-chat');
  if (!hero || !v || !stop || !chat) return;

  // what happens in the loop, by second (LOOP in trailer/film/render.py, from the shots in film.js)
  var CUES = [
    // the first 35 seconds are web/reel/code, recordings of programs built in samantha code, five seconds each (docs/BUILT.md)
    [0, 'fireworks over a city, in Go', 'Built in samantha code, with a big hosted model.'],
    [5, 'fly over mountains at sunrise, in C', 'One file of C. It draws this in the terminal.'],
    [10, 'a dungeon to walk through, in awk', 'awk is made for text files. It runs anyway.'],
    [15, 'invent a language, then ray trace in it', 'I named it Glim. This picture is a Glim program.'],
    [20, 'build a computer out of NAND gates', '2,734 gates. Its own program paints the left side.'],
    [25, "a Rubik's cube that solves itself, in JavaScript", 'Twelve turns to mix it, twelve to put it right.'],
    [30, 'a lighthouse in a storm, in Swift', 'Rain, lightning and one small boat.'],
    [35, 'open wikipedia and search for Alan Turing', 'I show the steps first. One yes, and I go.'],
    [42, 'tell me when he was born', '23 June 1912, in Maida Vale, London.'],
    [46, 'open python.org, click Downloads and tell me the latest version', 'Python 3.15.3, out 8 December 2026.'],
    [52, 'in notepad, type "Hello from Samantha"', 'Typed it on Windows, and read it back.'],
    [55, 'draw a fox in the snow', 'Here it is.'],
    [56, 'a coral reef full of bright fish', 'And this one.'],
    [57.5, 'a lighthouse at dusk', 'Last one, at dusk.'],
    [59, 'do you speak anything else?', 'Everyday commands, in six languages.'],
    [65, 'where do you run?', 'Mac, iPhone, Android, Windows, Linux and Joshua Tree.']
  ];
  // what takes the screen ahead of the film: [the file, how it starts, seconds on screen, what was asked, what she says]. Her own
  // programs run live on the canvas; Claude's experiments (workshop/) are short recordings, and say whose they are
  var FILM = 5, CUBE = [24.8, 30];   // the film is picked up after its fireworks, and skips its recording of the cube: both just ran here
  var RUNS = [
    ['fireworks.go', { wasm: 'fireworks.wasm?v=1', args: ['9'] }, 9, 'fireworks over a city, in Go', 'Her Go, running in your browser now. She wrote it with a big hosted model.'],
    ['Two sheets, three words, by Claude', { clip: 'reel/play/sheets.mp4?v=1', poster: 'play/sheets-card.jpg' }, 7, 'two sheets that read as a third word', 'Claude built these sheets. Each reads as a word; stacked they read as another.'],
    ['One sound, two pictures, by Claude', { clip: 'reel/play/sound.mp4?v=1', poster: 'play/sound-card.jpg' }, 9, 'a sound that draws a snake and spells words', 'Claude made this sound. Plot it and a snake appears; lay out its pitches and words do.'],
    ['Three words, four blocks, by Claude', { clip: 'reel/play/shadow.mp4?v=1', poster: 'play/shadow-card.jpg' }, 10, 'three words hidden in four blocks', 'Claude made these. Light them three ways and they spell dawn, noon and dusk.'],
    ['A gallop frozen in dust, by Claude', { clip: 'reel/play/dust.mp4?v=1', poster: 'play/dust-card.jpg' }, 9, 'a horse that runs in still dust', 'Claude made this one, not me. No speck moves. Turn the cloud and the horse runs.'],
    ['Hidden in clear glass, by Claude', { clip: 'reel/play/glass.mp4?v=1', poster: 'play/glass-card.jpg' }, 7, 'a picture hidden in clear glass', 'Claude again. Set the glass at the right distance and sunlight draws the picture.'],
    ['A tree from one seed, by Claude', { clip: 'reel/play/tree.mp4?v=1', poster: 'play/tree-card.jpg' }, 9, 'a tree grown from one seed', "Claude's too. One cell grew that. Prune a branch and it comes back."],
    ['The snake that draws itself, by Claude', { clip: 'reel/play/snake.mp4?v=1', poster: 'play/snake-card.jpg' }, 6, 'a snake that draws itself', "Also Claude's. Take a bite, and what is left draws it whole again."],
    ['cube.js', { js: '../built/cube.js', args: ['12'] }, 11, "a Rubik's cube that solves itself, in JavaScript", 'Her own file, running here. Twelve turns to mix it, twelve to put it right.']
  ];
  var screen = document.querySelector('.live-screen'), clip = document.querySelector('.clip-screen'), title = document.querySelector('.film-title'), filmTitle = title.textContent;
  var at = -1, next = 0, broken = !window.SamanthaLive || !window.Worker || !window.WebAssembly;
  var shown = -1, typing = 0, loop = v.getAttribute('src'), last = Date.now(), busy = false, live = false, seen = true;
  function has(c) { return hero.classList.contains(c); }
  function cueAt(t) { var i = 0; while (i + 1 < CUES.length && CUES[i + 1][0] <= t) i++; return i; }
  function line(cls, text) { var p = document.createElement('p'); p.className = cls; p.textContent = text; chat.appendChild(p); return p; }
  function ask(you, she) {
    clearInterval(typing);
    line('film-you', you);
    var said = line('film-she', still ? she : ''), n = 0;
    while (chat.children.length > 8) chat.removeChild(chat.firstChild);
    if (!still) typing = setInterval(function () { said.textContent = she.slice(0, ++n); if (n >= she.length) clearInterval(typing); }, 22);
  }
  function show(i) {
    if (i === shown) return;
    if (i < shown) chat.textContent = '';
    shown = i; ask(CUES[i][1], CUES[i][2]);
  }
  function film() { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
  // one of her programs on the canvas, for its turn; after the last one, the film
  function run(i) {
    halt();
    if (i >= RUNS.length || broken) { next = 0; shown = -1; if (!broken) v.currentTime = FILM; film(); return; }
    var r = RUNS[i];
    next = i; v.pause(); title.textContent = r[1].clip ? r[0] : r[0] + ', running right here';
    if (i === 0) chat.textContent = '';
    ask(r[3], r[4]);
    if (r[1].clip) { clip.poster = r[1].poster; clip.src = r[1].clip; clip.hidden = false;   // the still shows where a phone won't autoplay
      var p = clip.play(); if (p && p.catch) p.catch(function () {}); }
    else window.SamanthaLive.run(r[1], screen, function (why) { console.warn(r[0], why); broken = true; run(RUNS.length); });
    at = setTimeout(function () { at = -1; run(i + 1); }, r[2] * 1000);
  }
  function halt() { if (at !== -1) clearTimeout(at); at = -1; if (window.SamanthaLive) window.SamanthaLive.stop(); clip.pause(); clip.hidden = true; title.textContent = filmTitle; }
  function running() { return at !== -1; }
  function pause() { halt(); v.pause(); }
  function play() {
    if (!seen && !has('playing')) return;
    if (has('playing') || broken) return film();
    if (running()) return;
    if (v.currentTime < FILM) run(next); else film();
  }

  // ---- whose turn it is ----
  function touch() { last = Date.now(); }
  function yours() { touch(); if (!has('auto')) return false; hero.classList.remove('auto'); if (has('showing')) pause(); return true; }
  function auto() {
    if (live || has('playing')) return;
    var a = document.activeElement; if (a && hero.contains(a) && a.id !== 'demo-full') a.blur();   // or a phone would keep its keyboard up over the film
    hero.classList.add('auto'); if (!still) play();
  }
  function writing() { var a = document.activeElement; return !!a && hero.contains(a) && (a.isContentEditable ? !!a.textContent : a.tagName === 'INPUT' && !!a.value); }
  setInterval(function () {
    if (still || busy || document.hidden || has('auto') || has('playing')) return;
    if (Date.now() - last > (writing() ? WRITING : QUIET)) auto();
  }, 1000);
  // a tap takes over, a scroll never does: on a phone a thumb scrolling the page lands here all the time, and only a real tap is a click
  hero.addEventListener('click', function (e) {
    if (has('playing') || e.target.closest('.hero-copy a, .hero-copy button, .hero-stop')) return;
    var bare = !e.target.closest('button, input, .sam');
    if (yours() && bare) hero.dispatchEvent(new CustomEvent('samantha:hello', { detail: { focus: fine } }));
  });
  hero.addEventListener('input', yours);
  ['pointermove', 'pointerdown', 'keydown', 'wheel'].forEach(function (n) { hero.addEventListener(n, touch, { passive: true }); });
  document.addEventListener('visibilitychange', touch);
  // demo.js: she is answering, or she is the real one on this Mac
  window.SamanthaStage = { yours: yours, busy: function (on) { busy = on; touch(); }, shown: function () { if (!has('auto') && !has('playing')) pause(); }, live: function () { live = true; hero.classList.remove('auto'); pause(); } };

  // ---- the film ----
  v.removeAttribute('autoplay');
  v.defaultPlaybackRate = v.playbackRate = PACE;
  if (still) { v.pause(); show(1); } else { v.pause(); play(); if (broken) show(0); }
  v.addEventListener('timeupdate', function () {
    if (!has('auto') || has('playing') || running()) return;
    if (v.currentTime < FILM && !broken && !still) { if (seen) run(0); return; }   // the film came round again: her programs first
    if (!broken && !still && v.currentTime >= CUBE[0] && v.currentTime < CUBE[1]) { v.currentTime = CUBE[1]; return; }
    show(cueAt(v.currentTime));
  });
  if ('IntersectionObserver' in window) new IntersectionObserver(function (e) {
    seen = e[0].isIntersecting;
    if (has('playing') || still || (has('showing') && !has('auto'))) return;
    if (seen) play(); else pause();
  }).observe(hero);

  // ---- the trailer: anything marked data-trailer. With no JavaScript the link opens the file ----
  function trailer(on) {
    halt(); next = 0;
    hero.classList.toggle('playing', on); v.controls = on; v.loop = !on; v.muted = !on;
    stop.hidden = !on;
    v.defaultPlaybackRate = on ? 1 : PACE;   // a new src starts at this speed
    v.src = on ? 'reel/trailer.mp4?v=3' : loop;
    if (on) play(); else { shown = -1; chat.textContent = ''; if (still) show(1); auto(); }
  }
  document.querySelectorAll('[data-trailer]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault(); trailer(true); stop.focus({ preventScroll: true });
      scrollTo({ top: 0, behavior: still ? 'auto' : 'smooth' });
    });
  });
  stop.addEventListener('click', function () { trailer(false); });
  v.addEventListener('ended', function () { if (has('playing')) trailer(false); });
  addEventListener('keydown', function (e) { if (e.key === 'Escape' && has('playing') && !document.fullscreenElement) trailer(false); });
})();
