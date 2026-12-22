// The page's own small switches: the version numbers, the theme button, the right download for this computer, the
// installable app, the copy button and the ability clips. A file, not inline, so _headers can refuse every inline script.
fetch('stats.json').then(function(r){return r.json()}).then(function(s){if(s&&s.version){document.getElementById('footver').textContent='v'+s.version;document.getElementById('herover').textContent='v'+s.version}var t=s&&s.measured&&s.measured.tools&&s.measured.tools.after;if(t)document.querySelectorAll('[data-stat=tools]').forEach(function(e){e.textContent=t})}).catch(function(){});
document.getElementById("theme-toggle").addEventListener("click",function(){setTheme(document.documentElement.getAttribute("data-theme")==="light"?"dark":"light",true)});
(function(){var u=navigator.userAgent,p=navigator.platform||"",label=null;
if(/Android|iPhone|iPad/i.test(u))label="Get it on a computer";else if(/Win/i.test(p))label="Run on Windows";else if(/Linux|X11/i.test(p+u)&&!/Mac/i.test(p))label="Run on Linux";
if(!label)return;document.querySelectorAll(".dl-main").forEach(function(a){a.textContent=a.closest(".nav")?"Get it":label;a.href="https://github.com/nulljosh/turing#run-it";a.removeAttribute("download")})})();
(function(){var ev=null,btns=document.querySelectorAll(".install-app");
if("serviceWorker"in navigator)window.addEventListener("load",function(){navigator.serviceWorker.register("sw.js").catch(function(){})});
window.addEventListener("beforeinstallprompt",function(e){e.preventDefault();ev=e;btns.forEach(function(b){b.hidden=false})});
window.addEventListener("appinstalled",function(){btns.forEach(function(b){b.hidden=true})});
btns.forEach(function(b){b.addEventListener("click",function(){if(ev){ev.prompt();ev=null;btns.forEach(function(x){x.hidden=true})}})})})();
document.querySelectorAll(".copy-install").forEach(function(b){var t=b.textContent;b.addEventListener("click",function(){var p=navigator.platform||"",c;
if(/Win/i.test(p))c="irm https://raw.githubusercontent.com/nulljosh/turing/main/install/install.ps1 | iex";
else if(/Linux|X11/i.test(p+navigator.userAgent)&&!/Mac/i.test(p))c="curl -fsSL https://raw.githubusercontent.com/nulljosh/turing/main/install/install.sh | sh";
else c="git clone https://github.com/nulljosh/turing && cd turing && python3 -m venv .venv && ./.venv/bin/pip install mlx-lm && ./.venv/bin/python app/chat.py";
function done(){b.textContent="Copied";setTimeout(function(){b.textContent=t},1800)}
if(navigator.clipboard)navigator.clipboard.writeText(c).then(done,done);else done()})});
// The ability cards: each plays its own seconds of the trailer (the #t=start,end in its src) once whenever it scrolls into
// view, then rests on the result. Reduced motion, or a browser that refuses to play, gets that last frame as a still.
(function(){if(!("IntersectionObserver"in window))return;var still=matchMedia("(prefers-reduced-motion: reduce)").matches;
document.querySelectorAll(".clips video").forEach(function(v){var t=v.getAttribute("src").split("#t=")[1].split(","),start=+t[0],end=+t[1];
function rest(){v.pause();if(v.readyState>1)v.currentTime=end;else{v.addEventListener("loadeddata",function(){v.currentTime=end},{once:true});v.preload="auto"}}
v.addEventListener("timeupdate",function(){if(!v.paused&&v.currentTime>=end)rest()});
new IntersectionObserver(function(es){if(!es[es.length-1].isIntersecting){v.pause();return}
if(still){rest();return}
if(v.readyState)v.currentTime=start;var p=v.play();if(p&&p.catch)p.catch(function(e){if(e.name==="NotAllowedError")rest()})},{threshold:.5}).observe(v)})})();
