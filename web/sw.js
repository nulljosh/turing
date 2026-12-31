/* Offline shell for the installed app. Network first so a deploy is never stale, cache as the fallback.
   The API, the promo video and anything cross-origin are left alone. */
var CACHE = "samantha-shell-v23";
var SHELL = ["/", "index.html", "theme.js", "page.js", "macapps.js", "samantha.js", "highlight.js", "langs.js", "navigate.js", "hers.js", "hero.js", "display.js", "demo.js", "footer.js", "landing.css", "paint.js", "faq.json", "stats.json", "status.json", "icon.svg", "logo.svg", "icon-192.png", "icon-512.png", "fonts/SamanthaSans-Regular.woff2", "fonts/SamanthaSans-Medium.woff2", "fonts/SamanthaSans-Semibold.woff2"];
self.addEventListener("install", function (e) { e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(SHELL); }).then(function () { return self.skipWaiting(); })); });
self.addEventListener("activate", function (e) {
  e.waitUntil(caches.keys().then(function (ks) { return Promise.all(ks.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); })); }).then(function () { return self.clients.claim(); }));
});
self.addEventListener("fetch", function (e) {
  var u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin || u.pathname.indexOf("/api/") === 0 || /\.(mp4|vtt)$/.test(u.pathname)) return;
  e.respondWith(fetch(e.request).then(function (r) {
    if (r.ok) { var copy = r.clone(); caches.open(CACHE).then(function (c) { c.put(e.request, copy); }); }
    return r;
  }).catch(function () { return caches.match(e.request).then(function (m) { return m || caches.match("/"); }); }));
});
