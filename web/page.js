// The page's own small switches: the version numbers, the theme button, the right download for this computer, the
// installable app, the copy button. A file, not inline, so _headers can refuse every inline script.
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
// The recordings of her apps play only while you can see them, never under reduced motion, and stop or start when you press one.
(function(){var still=matchMedia("(prefers-reduced-motion: reduce)").matches,all=document.querySelectorAll("video.loop");if(!all.length)return;
function play(v){var p=v.play();if(p&&p.catch)p.catch(function(){})}
function flip(v){if(v.paused){v.dataset.held="";play(v)}else{v.dataset.held="1";v.pause()}}
all.forEach(function(v){if(still)v.dataset.held="1";v.addEventListener("click",function(){flip(v)});
v.addEventListener("keydown",function(e){if(e.key===" "||e.key==="Enter"){e.preventDefault();flip(v)}})});
if(!("IntersectionObserver"in window))return;
var eye=new IntersectionObserver(function(es){es.forEach(function(e){if(!e.isIntersecting)e.target.pause();else if(!e.target.dataset.held)play(e.target)})},{threshold:.35});
all.forEach(function(v){eye.observe(v)})})();
