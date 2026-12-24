// Hero: one scene. Her real screen (reel/hero-loop.mp4, cut from the trailer by trailer/film/render.py --loop, with no
// words on it) is the picture, and the title lies over it. The readout follows the video: the command she was given and
// what she said back, typed out. Anything marked data-trailer plays the whole trailer in the same place, with sound,
// then the loop comes back. The corner button pauses the loop, or closes the trailer. Reduced motion: a still picture.
(function () {
  var still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  var hero = document.querySelector('.hero'), v = document.querySelector('.hero-video'), stop = document.querySelector('.hero-stop');
  var cmd = document.getElementById('rCmd'), said = document.getElementById('rSaid');
  if (!hero || !v || !stop || !cmd || !said) return;

  // what happens in the loop, by second (LOOP in trailer/film/render.py, from the shots in film.js)
  var CUES = [
    [0, 'open wikipedia and search for Alan Turing', 'She shows her plan first. One yes, and she goes'],
    [7, 'tell me when he was born', '23 June 1912, in Maida Vale, London'],
    [11, 'open python.org, click Downloads and tell me the latest version', 'Python 3.15.3, out 8 December 2026'],
    [17, 'in notepad, type "Hello from Samantha"', 'Typed it on Windows, and read it back'],
    [20, 'draw a fox in the snow', 'Here it is'],
    [21, 'a coral reef full of bright fish', 'And this one'],
    [22.5, 'a lighthouse at dusk', 'Last one, at dusk']
  ];
  var shown = -1, typing = 0, loop = v.getAttribute('src');
  function cueAt(t) { var i = 0; while (i + 1 < CUES.length && CUES[i + 1][0] <= t) i++; return i; }
  function show(i) {
    if (i === shown) return;
    shown = i; cmd.textContent = CUES[i][1]; clearInterval(typing);
    var text = CUES[i][2], n = 0;
    if (still) { said.textContent = text; return; }
    said.textContent = '';
    typing = setInterval(function () { said.textContent = text.slice(0, ++n); if (n >= text.length) clearInterval(typing); }, 22);
  }
  function play() { var p = v.play(); if (p && p.catch) p.catch(function () {}); }
  function playing() { return hero.classList.contains('playing'); }
  function label() { stop.textContent = playing() ? 'Close' : v.paused ? 'Play' : 'Pause'; }

  if (still) { v.removeAttribute('autoplay'); v.pause(); show(1); } else { play(); show(0); }
  v.addEventListener('timeupdate', function () { if (!playing()) show(cueAt(v.currentTime)); });
  v.addEventListener('play', label); v.addEventListener('pause', label); label();

  // with no JavaScript the link opens the file
  function trailer(on) {
    hero.classList.toggle('playing', on); v.controls = on; v.loop = !on; v.muted = !on;
    v.src = on ? 'reel/trailer.mp4' : loop;
    if (on || !still) play();
    label();
  }
  document.querySelectorAll('[data-trailer]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      e.preventDefault(); trailer(true); stop.focus({ preventScroll: true });
      scrollTo({ top: 0, behavior: still ? 'auto' : 'smooth' });
    });
  });
  stop.addEventListener('click', function () { if (playing()) trailer(false); else if (v.paused) play(); else v.pause(); });
  v.addEventListener('ended', function () { if (playing()) trailer(false); });
  addEventListener('keydown', function (e) { if (e.key === 'Escape' && playing() && !document.fullscreenElement) trailer(false); });
})();
