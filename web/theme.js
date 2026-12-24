/* Theme: saved choice wins, else follow the system and keep following it. setTheme(mode, save) is shared with demo.js. */
(function () {
  var mq = window.matchMedia('(prefers-color-scheme: light)'), root = document.documentElement;
  function saved() { try { return localStorage.getItem('turing-theme'); } catch (e) { return null; } }
  window.systemTheme = function () { return mq.matches ? 'light' : 'dark'; };
  window.setTheme = function (mode, save) {
    root.setAttribute('data-theme', mode);
    var m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = mode === 'light' ? '#f7fafe' : '#001a35';
    var b = document.getElementById('theme-toggle');
    if (b) { b.setAttribute('aria-pressed', mode === 'light'); b.setAttribute('aria-label', mode === 'light' ? 'Switch to dark mode' : 'Switch to light mode'); }
    if (save) { try { localStorage.setItem('turing-theme', mode); } catch (e) {} }
    window.dispatchEvent(new Event('resize'));  // charts read the colours at draw time, so redraw them
  };
  root.setAttribute('data-theme', saved() || window.systemTheme());
  mq.addEventListener('change', function () { if (!saved()) window.setTheme(window.systemTheme()); });
  document.addEventListener('DOMContentLoaded', function () { window.setTheme(root.getAttribute('data-theme')); });
})();
