"""A browser window of her own, on a Mac, Windows or Linux: Chrome, Edge, Brave or Chromium with its own profile in
~/.samantha/browser, driven over the DevTools protocol with nothing but the standard library. Your own windows, tabs
and sign-ins are never touched. It stays open between commands, so "click Pricing" can follow "open example.com".

tools_navigate.py decides what to do here; this file only does it. SAMANTHA_BROWSER_HEADLESS=1 runs it with no window
(the tests), SAMANTHA_BROWSER names another binary, SAMANTHA_BROWSER_DIR another profile folder.
"""
import base64
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.parse
import urllib.request

PROFILE = os.environ.get("SAMANTHA_BROWSER_DIR") or os.path.join(os.path.expanduser("~"), ".samantha", "browser")
MAC = ("Google Chrome", "Microsoft Edge", "Brave Browser", "Chromium")
LINUX = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge", "brave-browser")
WINDOWS = (r"Google\Chrome\Application\chrome.exe", r"Microsoft\Edge\Application\msedge.exe",
           r"BraveSoftware\Brave-Browser\Application\brave.exe")
NONE_HERE = "I need Chrome, Edge, Brave or Chromium on this computer to use a website for you."
KEYS = {"enter": ("Enter", 13, "\r"), "return": ("Enter", 13, "\r"), "tab": ("Tab", 9, ""), "escape": ("Escape", 27, ""),
        "esc": ("Escape", 27, ""), "space": (" ", 32, " "), "backspace": ("Backspace", 8, ""), "delete": ("Backspace", 8, ""),
        "up": ("ArrowUp", 38, ""), "down": ("ArrowDown", 40, ""), "left": ("ArrowLeft", 37, ""), "right": ("ArrowRight", 39, ""),
        "page up": ("PageUp", 33, ""), "page down": ("PageDown", 34, ""), "home": ("Home", 36, ""), "end": ("End", 35, "")}

# Everything on the page a person could use, with the name a person would call it by. Kept on window.__samantha so a
# click can find the same element again. Open shadow roots are walked too; many sites build their buttons in one.
_ELEMENTS = r"""(() => {
  const out = [], els = [];
  const sel = 'a[href],button,input,textarea,select,summary,[role=button],[role=link],[role=tab],[role=menuitem],[role=checkbox],[role=radio],[role=option],[role=switch],[role=combobox],[role=searchbox],[role=textbox],[contenteditable=true],[onclick]';
  const clean = s => (s || '').replace(/\s+/g, ' ').trim().slice(0, 160);
  const byIds = (e, ids) => ids.split(/\s+/).map(i => { const x = e.getRootNode().getElementById && e.getRootNode().getElementById(i); return x ? x.innerText || x.textContent : ''; }).join(' ');
  const name = e => {
    const t = e.tagName, field = /^(INPUT|TEXTAREA|SELECT)$/.test(t);
    let n = clean(e.getAttribute('aria-label')) || clean(byIds(e, e.getAttribute('aria-labelledby') || ''));
    if (!n && field && e.labels && e.labels.length) n = clean(e.labels[0].innerText);
    if (!n && t === 'INPUT' && /^(submit|button|reset)$/.test(e.type)) n = clean(e.value) || e.type;
    if (!n && field) n = clean(e.placeholder) || clean(e.title) || clean(e.name);
    if (!n && !field) n = clean(e.innerText);
    if (!n) { const i = e.querySelector && e.querySelector('img[alt],svg title,[aria-label]'); n = clean(e.title) || (i ? clean(i.alt || i.getAttribute('aria-label') || i.textContent) : ''); }
    return n;
  };
  const walk = root => {
    for (const e of root.querySelectorAll('*')) {
      if (e.shadowRoot) walk(e.shadowRoot);
      if (!e.matches(sel) || e.disabled || e.type === 'hidden') continue;
      const r = e.getBoundingClientRect(), s = getComputedStyle(e);
      if (r.width < 2 || r.height < 2 || s.visibility === 'hidden' || s.display === 'none' || s.opacity === '0' && e.type !== 'checkbox' && e.type !== 'radio') continue;
      const t = e.tagName, role = e.getAttribute('role') || '';
      const kind = t === 'SELECT' ? 'choice' : /^(checkbox|radio)$/.test(e.type || role) ? 'tick'
        : t === 'TEXTAREA' || e.isContentEditable || /^(searchbox|textbox)$/.test(role) || t === 'INPUT' && !/^(submit|button|reset|image|file|range|color)$/.test(e.type) ? 'field'
        : t === 'A' || role === 'link' ? 'link' : 'button';
      const hint = [e.type, e.name, e.id, role, e.getAttribute('autocomplete')].join(' ').toLowerCase();
      els.push(e);
      out.push({ i: els.length - 1, name: name(e), kind, hint, href: t === 'A' ? e.href : '',
                 main: !e.closest('nav,header,footer,aside,[role=navigation],[role=banner],[role=contentinfo]'),
                 options: t === 'SELECT' ? Array.from(e.options).map(o => clean(o.text)) : [] });
    }
  };
  walk(document);
  window.__samantha = els;
  return out;
})()"""
_SPOT = """(() => { const e = (window.__samantha || [])[%d]; if (!e || !e.isConnected) return null;
  if (e.tagName === 'A' && e.target) e.target = '_self';
  e.scrollIntoView({ block: 'center', inline: 'center', behavior: 'instant' });
  const r = e.getBoundingClientRect(), x = r.x + r.width / 2, y = r.y + r.height / 2;
  let hit = document.elementFromPoint(x, y); while (hit && hit.shadowRoot && hit.shadowRoot.elementFromPoint(x, y) && hit.shadowRoot.elementFromPoint(x, y) !== hit) hit = hit.shadowRoot.elementFromPoint(x, y);
  return { x, y, clear: !!hit && (e === hit || e.contains(hit) || hit.contains(e) && hit !== document.body) }; })()"""
_FOCUS = """(() => { const e = (window.__samantha || [])[%d]; if (!e) return false; e.scrollIntoView({ block: 'center', behavior: 'instant' }); e.focus();
  if (e.select) e.select(); else if (e.isContentEditable) getSelection().selectAllChildren(e); return true; })()"""
_CHOOSE = """(() => { const e = (window.__samantha || [])[%d]; if (!e) return false; e.selectedIndex = %d;
  e.dispatchEvent(new Event('input', { bubbles: true })); e.dispatchEvent(new Event('change', { bubbles: true })); return true; })()"""
_TEXT = """(() => { const m = document.querySelector('main,[role=main],article'), t = m && m.innerText.trim().length > 200 ? m : document.body;
  return t ? t.innerText : ''; })()"""


class BrowserError(Exception):
    """The browser could not do it. The message is the plain sentence she says."""


def binary():
    """The browser to run: SAMANTHA_BROWSER, else the first one installed. None when there is none."""
    if os.environ.get("SAMANTHA_BROWSER"):
        return os.environ["SAMANTHA_BROWSER"]
    if sys.platform == "darwin":
        paths = [f"{top}/{n}.app/Contents/MacOS/{n}" for top in ("/Applications", os.path.expanduser("~/Applications")) for n in MAC]
    elif sys.platform == "win32":
        tops = [os.environ.get(v, "") for v in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA")]
        paths = [os.path.join(top, n) for n in WINDOWS for top in tops if top]
    else:
        paths = [shutil.which(n) or "" for n in LINUX]
    return next((p for p in paths if p and os.path.exists(p)), None)


class Socket:
    """The smallest WebSocket client that can talk to a browser on this computer."""

    def __init__(self, url, timeout=20):
        """Connect and shake hands."""
        u = urllib.parse.urlparse(url)
        self.sock = socket.create_connection((u.hostname, u.port), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall((f"GET {u.path} HTTP/1.1\r\nHost: {u.hostname}:{u.port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                           f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            got = self.sock.recv(1)  # one at a time, so no byte of the first message is swallowed
            if not got:
                break
            head += got
        if b" 101 " not in head.split(b"\r\n")[0]:
            raise BrowserError("The browser would not let me in.")

    def send(self, text):
        """Send one text message, masked as a client must."""
        self._frame(0x81, text.encode())

    def _frame(self, first, data):
        """Write one masked frame."""
        n, mask = len(data), os.urandom(4)
        size = bytes([0x80 | n]) if n < 126 else b"\xfe" + struct.pack(">H", n) if n < 65536 else b"\xff" + struct.pack(">Q", n)
        long_mask = (mask * (n // 4 + 1))[:n]
        body = (int.from_bytes(data, "big") ^ int.from_bytes(long_mask, "big")).to_bytes(n, "big") if n else b""
        self.sock.sendall(bytes([first]) + size + mask + body)

    def _read(self, n):
        """Exactly n bytes."""
        out = bytearray()
        while len(out) < n:
            got = self.sock.recv(min(65536, n - len(out)))
            if not got:
                raise BrowserError("The browser window was closed.")
            out += got
        return bytes(out)

    def recv(self):
        """The next whole text message; pings are answered on the way."""
        whole = b""
        while True:
            a, b = self._read(2)
            n = b & 0x7F
            n = struct.unpack(">H", self._read(2))[0] if n == 126 else struct.unpack(">Q", self._read(8))[0] if n == 127 else n
            data, op = self._read(n), a & 0x0F
            if op == 8:
                raise BrowserError("The browser window was closed.")
            if op == 9:
                self._frame(0x8A, data)
                continue
            if op == 10:
                continue
            whole += data
            if a & 0x80:
                return whole.decode("utf-8", "replace")

    def close(self):
        """Hang up."""
        try:
            self.sock.close()
        except OSError:
            pass


class Browser:
    """Her window: one tab, the last one she used."""

    def __init__(self):
        """Attach to the window she left open, or start one."""
        self.ids, self.ws = 0, None
        self.port = self._running() or self._start()
        self._attach()

    def _running(self):
        """The port of her browser from last time, or None when it is gone."""
        try:
            with open(os.path.join(PROFILE, "DevToolsActivePort")) as f:
                port = int(f.readline())
            self._http(port, "/json/version")
            return port
        except (OSError, ValueError):
            return None

    @staticmethod
    def _http(port, path):
        """One question to the browser's own local port."""
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(f"http://127.0.0.1:{port}{path}", timeout=5) as r:
            return json.load(r)

    def _start(self):
        """Start the browser with her own profile and wait for its port."""
        exe = binary()
        if not exe:
            raise BrowserError(NONE_HERE)
        os.makedirs(PROFILE, mode=0o700, exist_ok=True)
        mark = os.path.join(PROFILE, "DevToolsActivePort")
        if os.path.exists(mark):
            os.unlink(mark)
        argv = [exe, "--remote-debugging-port=0", f"--user-data-dir={PROFILE}", "--no-first-run", "--no-default-browser-check",
                "--window-size=1280,860", "--disable-features=Translate"]
        if os.environ.get("SAMANTHA_BROWSER_HEADLESS") == "1":
            argv += ["--headless=new", "--mute-audio"]
            if sys.platform.startswith("linux"):
                argv.append("--no-sandbox")  # tests only: a CI container has no user namespaces
        subprocess.Popen([*argv, "about:blank"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        for _ in range(300):  # a cold start on an old disk takes a while
            port = self._running()
            if port:
                return port
            time.sleep(0.1)
        raise BrowserError("The browser did not start.")

    def _attach(self):
        """Talk to the front tab."""
        if self.ws:
            self.ws.close()
        for _ in range(50):
            pages = [t for t in self._http(self.port, "/json/list") if t["type"] == "page" and not t["url"].startswith("devtools:")]
            if pages:
                break
            time.sleep(0.1)
        else:
            raise BrowserError("The browser has no window open.")
        self.ws = Socket(pages[0]["webSocketDebuggerUrl"])
        self.call("Page.enable")

    def call(self, method, **params):
        """One DevTools command and its result."""
        self.ids += 1
        self.ws.send(json.dumps({"id": self.ids, "method": method, "params": params}))
        while True:
            try:
                got = json.loads(self.ws.recv())
            except socket.timeout:
                raise BrowserError("The page stopped answering.") from None
            if got.get("method") == "Page.javascriptDialogOpening":  # an alert freezes the page: close it, never accept
                self.ids += 1
                self.ws.send(json.dumps({"id": self.ids, "method": "Page.handleJavaScriptDialog", "params": {"accept": False}}))
            if got.get("id") == self.ids or got.get("id") and "error" in got:
                if "error" in got:
                    raise BrowserError("The page would not do that: " + got["error"].get("message", ""))
                return got.get("result", {})

    def js(self, code):
        """Run a script in the page and return its value."""
        return self.call("Runtime.evaluate", expression=code, returnByValue=True, awaitPromise=True).get("result", {}).get("value")

    def settle(self, timeout=12):
        """Wait until the page has loaded and its address has stopped changing."""
        end, last, still = time.time() + timeout, None, 0
        while time.time() < end and still < 3:
            time.sleep(0.15)
            try:
                now = self.js("document.readyState + ' ' + location.href + ' ' + document.querySelectorAll('*').length")
            except BrowserError as e:
                if "closed" in str(e) or "stopped" in str(e):
                    raise
                now = None  # between two pages there is nothing to ask
            still = still + 1 if now and now == last and now.startswith("complete") else 0
            last = now

    def goto(self, url):
        """Load an address."""
        got = self.call("Page.navigate", url=url)
        if got.get("errorText"):
            raise BrowserError(f"I could not open {url}. The browser said {got['errorText']}.")
        self.settle()

    def where(self):
        """(title, address) of the page."""
        return tuple(self.js("[document.title, location.href]") or ("", ""))

    def elements(self):
        """Everything usable on the page, in reading order."""
        return self.js(_ELEMENTS) or []

    def click(self, item):
        """Click one element the way a mouse does; when something lies over it, press it directly."""
        spot = self.js(_SPOT % item["i"])
        if not spot:
            raise BrowserError(f"{item['name']} went away before I could click it.")
        if spot["clear"]:
            for kind in ("mouseMoved", "mousePressed", "mouseReleased"):
                self.call("Input.dispatchMouseEvent", type=kind, x=spot["x"], y=spot["y"],
                          button="none" if kind == "mouseMoved" else "left", clickCount=0 if kind == "mouseMoved" else 1)
        else:
            self.js(f"(window.__samantha[{item['i']}]).click(), true")
        self.settle()

    def fill(self, item, text):
        """Replace what is in a field with text."""
        if not self.js(_FOCUS % item["i"]):
            raise BrowserError(f"{item['name']} went away before I could type in it.")
        self.call("Input.insertText", text=text)

    def choose(self, item, index):
        """Pick one option of a drop-down."""
        self.js(_CHOOSE % (item["i"], index))
        self.settle()

    def press(self, name):
        """Press one key."""
        key, code, text = KEYS[name]
        for kind in ("keyDown", "keyUp"):
            more = {"text": text} if text and kind == "keyDown" else {}
            self.call("Input.dispatchKeyEvent", type=kind, key=key, code="Space" if key == " " else key, windowsVirtualKeyCode=code, **more)
        self.settle()

    def scroll(self, way):
        """Scroll a screenful up or down, or to an end."""
        self.js({"down": "scrollBy(0, innerHeight * .85)", "up": "scrollBy(0, -innerHeight * .85)", "top": "scrollTo(0, 0)",
                 "bottom": "scrollTo(0, document.documentElement.scrollHeight)"}[way])
        time.sleep(0.3)

    def history(self, step):
        """Back (-1), forward (1) or reload (0)."""
        if not step:
            self.call("Page.reload")
            return self.settle()
        got = self.call("Page.getNavigationHistory")
        at = got["currentIndex"] + step
        if not 0 <= at < len(got["entries"]) or got["entries"][at]["url"] == "about:blank":
            raise BrowserError("There is no page to go " + ("back" if step < 0 else "forward") + " to.")
        self.call("Page.navigateToHistoryEntry", entryId=got["entries"][at]["id"])
        self.settle()

    def text(self):
        """What the page says, as a person reads it."""
        return self.js(_TEXT) or ""

    def show(self, line, after=""):
        """Bring a line of the page into view and select it, so you can see where an answer came from. `after` is the line
        it follows, for a short one ("23 June 1912") that a page can say in many places."""
        self.js("""((want, after) => { const flat = s => s.replace(/\\s+/g, ' ').trim(); want = flat(want).slice(0, 60); after = flat(after).slice(0, 60); if (!want) return;
          const all = [...document.querySelectorAll('p,li,tr,h1,h2,h3,h4,dt,dd,pre,blockquote,td,div')].filter(e => e.checkVisibility());
          const last = (list, words) => list.filter(e => flat(e.innerText || '').includes(words)).pop();
          let hit = last(all, want); const from = after && last(all, after);
          if (from) { const first = all.slice(all.indexOf(from)).find(e => flat(e.innerText || '').includes(want)); if (first) hit = last(all.filter(e => first.contains(e)), want); }
          if (!hit) return; hit.scrollIntoView({block: 'center', behavior: 'instant'}); getSelection().selectAllChildren(hit); })(""" + json.dumps(line) + "," + json.dumps(after) + ")")

    def picture(self, path):
        """Save what the window shows as a PNG."""
        with open(path, "wb") as f:
            f.write(base64.b64decode(self.call("Page.captureScreenshot", format="png")["data"]))
        return path

    def quit(self):
        """Close her window."""
        try:
            self.call("Browser.close")
        except (BrowserError, OSError):
            pass
        self.ws.close()
