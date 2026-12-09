// Joshua Tree's Pi hears through /api/stt (15.5): raw 16 kHz PCM in, Whisper on Workers AI, the words out as text/plain.
import worker, { pcmToWav, HEAR_MAX } from "../worker.js";

const fail = (...a) => { console.log("FAIL", ...a); process.exit(1); };
let sent = null;
const env = { ASSETS: { fetch: () => new Response("asset") }, BUDGET: { idFromName: () => "site", get: () => ({ fetch: async () => Response.json({ ok: true }) }) },
  AI: { run: async (model, input) => { sent = { model, input }; return { text: "  open the   notes app " }; } } };
const post = (body, type = "application/octet-stream", method = "POST") =>
  worker.fetch(new Request("https://turing.jaybulb.com/api/stt", { method, headers: { "content-type": type }, body: method === "POST" ? body : undefined }), env, {});

const pcm = new Uint8Array(3200).fill(1);
let r = await post(pcm);
if (r.status !== 200 || (await r.text()) !== "open the notes app") fail("words", r.status);
if (!sent.model.includes("whisper")) fail("model", sent.model);
const wav = Uint8Array.from(atob(sent.input.audio), c => c.charCodeAt(0));
if (String.fromCharCode(...wav.subarray(0, 4)) !== "RIFF" || wav.length !== 44 + 3200) fail("wav", wav.length);
if (new DataView(wav.buffer).getUint32(24, true) !== 16000) fail("rate");
for (const [body, type, want] of [[new Uint8Array(0), undefined, 400], [new Uint8Array(3), undefined, 400],
  [new Uint8Array(HEAR_MAX + 2), undefined, 400], [pcm, "application/json", 415], [pcm, "text/plain", 415]]) {
  r = await post(body, type);
  if (r.status !== want) fail("refuse", type, body.length, r.status, "want", want);
}
if ((await post(null, undefined, "GET")).status !== 405) fail("GET");
env.AI.run = async () => { throw new Error("down"); };
if ((await post(pcm)).status !== 502) fail("AI down");
if (pcmToWav(new Uint8Array(10)).length !== 54) fail("wav size");
console.log("PASS: /api/stt turns 16 kHz PCM into a WAV for Whisper and returns one line of words; refuses empty, odd, too long, wrong type, GET; 502 when the AI is down");
