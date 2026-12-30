// Her programs, running in the page: the real source from web/built in a background thread (live/run.js), its output on a
// canvas as hard square pixels. hero.js asks for one at a time and stops it when the page is yours.
(function () {
  var worker = null, canvas = null, ctx = null;
  function stop() { if (worker) worker.terminate(); worker = null; if (canvas && canvas.classList.contains('live-screen')) canvas.hidden = true; }
  function run(job, into, failed) {
    stop();
    canvas = into; ctx = canvas.getContext('2d'); ctx.clearRect(0, 0, canvas.width, canvas.height); canvas.hidden = false;
    worker = new Worker('live/run.js?v=3');
    worker.onmessage = function (e) {
      if (e.data.frame) ctx.putImageData(new ImageData(new Uint8ClampedArray(e.data.frame), canvas.width, canvas.height), 0, 0);
      else if (e.data.failed) failed(e.data.failed);
    };
    worker.onerror = function (e) { failed(e.message); };
    worker.postMessage(job);
  }
  window.SamanthaLive = { run: run, stop: stop };
})();
