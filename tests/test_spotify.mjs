// Joshua Tree's Pi (15.7) runs its Spotify remote through /api/spotify/page: commands parsed as spotify.py did, the
// card's refresh token spent for an access token, the page built, a rotated token handed back. Spotify itself is faked.
import worker, { spotifyParse, spotifyHtml } from "../worker.js";

const fail = (...a) => { console.log("FAIL", ...a); process.exit(1); };
const U = "spotify:track:" + "a".repeat(22);
for (const [c, want] of [["now", ["now", ""]], ["  pause ", ["pause", ""]], ["play " + U, ["play", U]], ["search daft punk", ["search", "daft punk"]]])
  if (JSON.stringify(spotifyParse(c)) !== JSON.stringify(want)) fail("parse", c, spotifyParse(c));
for (const c of ["", "dance", "pause now", "play https://evil", "search " + "x".repeat(101), "search"]) if (spotifyParse(c)) fail("not a command", c);
const h = spotifyHtml({ is_playing: true, device: { name: "Kitchen" }, item: { name: "One <More> Time", artists: [{ name: "Daft Punk" }], album: { name: "Discovery" } } },
  { tracks: { items: [{ uri: U, name: "Aerodynamic", artists: [{ name: "Daft Punk" }] }, { uri: "javascript:x", name: "bad" }] } });
for (const w of ["One &lt;More&gt; Time", "Daft Punk - Discovery", "Playing on Kitchen", 'href="spotify:pause"', `href="spotify:play ${U}"`]) if (!h.includes(w)) fail("page", w, h);
if (h.includes("javascript:")) fail("a bad uri became a link");

const calls = [];
let rotate = "", player = 200;
globalThis.fetch = async (url, init = {}) => {
  calls.push([init.method || "GET", String(url), init.body ? String(init.body) : ""]);
  if (String(url).startsWith("https://accounts.spotify.com/api/token"))
    return Response.json({ access_token: "AT", expires_in: 3600, ...(rotate ? { refresh_token: rotate } : {}) });
  if (init.headers?.Authorization !== "Bearer AT") return new Response("no", { status: 401 });
  if (String(url).endsWith("/me/player") && (init.method || "GET") === "GET")
    return player === 200 ? Response.json({ is_playing: true, item: { name: "Song", artists: [{ name: "Band" }] } }) : new Response("", { status: player });
  return new Response(null, { status: 204 });
};
const env = { ASSETS: { fetch: () => new Response("asset") }, BUDGET: { idFromName: () => "site", get: () => ({ fetch: async () => Response.json({ ok: true }) }) } };
const post = b => worker.fetch(new Request("https://turing.jaybulb.com/api/spotify/page", { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(b) }), env, { waitUntil() {} });
const login = { client_id: "0123456789abcdef0123456789abcdef", refresh_token: "R1" };

let r = await post({ cmd: "now", ...login });
if (r.status !== 200 || !(await r.text()).includes("<h1>Song</h1>") || r.headers.get("X-Spotify-Refresh")) fail("now", r.status);
if (!calls[0][2].includes("refresh_token=R1") || !calls[0][2].includes("grant_type=refresh_token")) fail("token form", calls[0]);
calls.length = 0; rotate = "R2";
r = await post({ cmd: "next", ...login });
if (r.status !== 200 || r.headers.get("X-Spotify-Refresh") !== "R2") fail("rotated token not handed back", r.status, await r.text());
if (!calls.some(c => c[0] === "POST" && c[1].endsWith("/me/player/next"))) fail("next not sent", calls);
calls.length = 0; rotate = "";
r = await post({ cmd: "play " + U, ...login });
if (!calls.some(c => c[0] === "PUT" && c[2] === JSON.stringify({ uris: [U] }))) fail("play uri", calls);
if ((await post({ cmd: "dance", ...login })).status !== 400) fail("bad command");
if ((await post({ cmd: "now" })).status !== 401) fail("no login");
player = 404;
r = await post({ cmd: "now", ...login });
if (r.status !== 502 || !(await r.text()).includes("no active device")) fail("no device");
console.log("PASS: /api/spotify/page parses spotify.py's commands, spends the card's refresh token, sends play/next/search, builds the page, hands back a rotated token, refuses bad commands and no login");
