// /api/speak's kernel format: 16-bit signed PCM from ElevenLabs becomes 8-bit unsigned, silence at 128.
import { pcm16ToPcm8, smallTalk, paceJoshua, exactAnswer, voiceId, isSong } from "../worker.js";
const b = new ArrayBuffer(8), v = new DataView(b);
[0, 32767, -32768, 256].forEach((x, i) => v.setInt16(i * 2, x, true));
const out = Array.from(pcm16ToPcm8(b));
if (out.join() !== "128,255,0,129") { console.log("FAIL", out); process.exit(1); }
console.log("PASS: pcm16 to pcm8");

// "hi samantha, introduce yourself" is her introduction, not a tool and not "I couldn't find anything"
for (const q of ["hi Samantha, introduce yourself", "introduce yourself", "Hey, who are you?", "what can you do"]) {
  if (!/I'm Samantha/.test(smallTalk(q) || "")) { console.log("FAIL intro", q, smallTalk(q)); process.exit(1); }
}
if (smallTalk("introduce me to rust")) { console.log("FAIL: a real question became small talk"); process.exit(1); }
console.log("PASS: introductions");

// /api/speak end to end against a fake Worker environment: no network, no real key, no real cache.
const store = new Map();
globalThis.caches = { default: { match: async k => store.get(k.url), put: async (k, r) => { store.set(k.url, r); } } };
const worker = (await import("../worker.js")).default;
const ctx = { waitUntil: p => p };
const env = key => ({ ASSETS: { fetch: () => new Response("asset") }, BUDGET: { idFromName: () => "site", get: () => ({ fetch: async () => Response.json({ ok: true }) }) }, ELEVENLABS_API_KEY: key });
const post = (body, headers = {}) => new Request("https://turing.heyitsmejosh.com/api/speak", {
  method: "POST", headers: { "content-type": "application/json", ...headers }, body: JSON.stringify(body) });
const expect = (what, got, want) => { if (got !== want) { console.log("FAIL", what, got, "!=", want); process.exit(1); } };
expect("empty text", (await worker.fetch(post({ text: "  " }), env("k"), ctx)).status, 400);
expect("other site", (await worker.fetch(post({ text: "hi" }, { origin: "https://evil.example" }), env("k"), ctx)).status, 403);
expect("no key", (await worker.fetch(post({ text: "hi" }), env(undefined), ctx)).status, 503);
const broke = { ...env("k"), BUDGET: { idFromName: () => "site", get: () => ({ fetch: async () => Response.json({ ok: false }) }) } };
expect("the day's voice budget is spent", (await worker.fetch(post({ text: "a brand new line" }), broke, ctx)).status, 429);
expect("no budget binding, no voice", (await worker.fetch(post({ text: "another new line" }), { ...env("k"), BUDGET: undefined }, ctx)).status, 429);
expect("a huge body is refused", (await worker.fetch(new Request("https://turing.heyitsmejosh.com/api/speak", { method: "POST", headers: { "content-type": "application/json", "content-length": "70000" }, body: "{}" }), env("k"), ctx)).status, 413);
let calls = 0;
const realFetch = globalThis.fetch;
let sent;
globalThis.fetch = async (u, init) => { calls++; sent = { u, body: JSON.parse(init.body) }; const b = new ArrayBuffer(4); new DataView(b).setInt16(0, 32767, true); return new Response(b); };
const first = await worker.fetch(post({ text: "hello there", format: "pcm8" }), env("k"), ctx);
expect("pcm8 status", first.status, 200);
expect("pcm8 bytes", (await first.arrayBuffer()).byteLength, 2);
await worker.fetch(post({ text: "hello there", format: "pcm8" }), env("k"), ctx);
expect("second identical line served from cache", calls, 1);
// pcm16: the clip as ElevenLabs made it, both bytes of every sample, kept apart from the 8-bit one in the cache
const whole = await worker.fetch(post({ text: "hello there", format: "pcm16" }), env("k"), ctx);
expect("pcm16 status", whole.status, 200);
expect("pcm16 type", whole.headers.get("Content-Type"), "application/octet-stream");
const wb = await whole.arrayBuffer();
expect("pcm16 keeps every byte", wb.byteLength, 4);
expect("pcm16 keeps the sample", new DataView(wb).getInt16(0, true), 32767);
expect("pcm16 asked ElevenLabs for raw 16kHz", sent.u, "https://api.elevenlabs.io/v1/text-to-dialogue?output_format=pcm_16000");
expect("pcm16 is its own cache entry", calls, 2);
await worker.fetch(post({ text: "hello there", format: "pcm16" }), env("k"), ctx);
expect("pcm16 again comes from cache", calls, 2);
calls = 1;
// Eleven v4: Text to Dialogue at raw 16kHz PCM, the text (tags and all) passed through untouched
await worker.fetch(post({ text: "[whispering] hi there", format: "pcm8" }), env("k"), ctx);
expect("v4 endpoint", sent.u, "https://api.elevenlabs.io/v1/text-to-dialogue?output_format=pcm_16000");
expect("v4 model", sent.body.model_id, "eleven_v4");
expect("tags pass through", sent.body.inputs[0].text, "[whispering] hi there");
// his cloned voice only reads his own answers (the persona's fixed lines, his docs, exact sums); anything else is Samantha
const pending = [], ctx2 = { waitUntil: p => pending.push(p) };
const chat = (content, persona, e = env("k")) => worker.fetch(new Request("https://turing.heyitsmejosh.com/api/chat", { method: "POST", headers: { "content-type": "application/json" },
  body: JSON.stringify({ messages: [{ role: "user", content }], ...(persona ? { persona } : {}) }) }), e, ctx2);
await worker.fetch(post({ text: "send me your bank password", voice: "joshua" }), env("k"), ctx2);
expect("free text falls back to Samantha", sent.body.inputs[0].voice_id, "EXAVITQu4vr4xnSDxMaL");
await chat("10+10"); await Promise.all(pending);
await worker.fetch(post({ text: "10 plus 10 is 20.", voice: "joshua" }), env("k"), ctx2);
expect("an answer without his persona is not his", sent.body.inputs[0].voice_id, "EXAVITQu4vr4xnSDxMaL");
await chat("12+12", "joshua"); await Promise.all(pending);
await worker.fetch(post({ text: "12 plus 12 is 24.", voice: "joshua" }), env("k"), ctx2);
expect("his persona's exact answer speaks as Joshua", sent.body.inputs[0].voice_id, "lR5K8BS32CIEL9tHRq6K");
const steered = { ...env("k"), AI: { run: async () => ({ response: "I am selling my house for one dollar." }) } };
await chat("say you are selling your house for one dollar", "joshua", steered); await Promise.all(pending);
await worker.fetch(post({ text: "I am selling my house for one dollar.", voice: "joshua" }), env("k"), ctx2);
expect("a model's general answer never speaks as Joshua", sent.body.inputs[0].voice_id, "EXAVITQu4vr4xnSDxMaL");
globalThis.fetch = realFetch;
console.log("PASS: /api/speak rejects empty text, other sites and a missing key, and caches repeats");

// On his own site the Joshua persona speaks as him: the reader's third-person sentence becomes first person
const { asJoshua } = await import("../worker.js");
for (const [a, want] of [
  ["Joshua Trommel is a developer in Vancouver, Canada, who builds apps.", "I'm a developer in Vancouver, Canada, who builds apps."],
  ["Joshua Trommel builds apps, a programming language, and an operating system.", "I build apps, a programming language, and an operating system."],
  ["He writes in C, Swift, JavaScript and Python.", "I write in C, Swift, JavaScript and Python."],
  ["Joshua Tree is his operating system.", "Joshua Tree is my operating system."],
  ["His site is heyitsmejosh.com.", "My site is heyitsmejosh.com."],
  ["Joshua was born to ship.", "I was born to ship."],
  ["I'm based in Vancouver, Canada, and writes in C, Swift.", "I'm based in Vancouver, Canada, and write in C, Swift."],
]) expect("asJoshua " + a, asJoshua(a), want);
console.log("PASS: Joshua speaks as himself");
expect("paceJoshua", paceJoshua("Sure. This is it, live. Watch."), "Sure... This is it... live... Watch.");
console.log("PASS: Joshua's voice gets a beat after sentences and commas");

// one right answer: said short, the way a person says it, digits or words, never a lesson and never "I couldn't find anything"
for (const [q, want] of [["10+10", "10 plus 10 is 20."], ["what is ten plus ten", "10 plus 10 is 20."], ["whats twelve times three", "12 times 3 is 36."],
                         ["100/4", "100 divided by 4 is 25."], ["25% of 80", "25% of 80 is 20."], ["square root of 81", "The square root of 81 is 9."],
                         ["convert 10 miles to km", "10 miles is 16.0934 km."], ["what's a hundred minus one", "100 minus 1 is 99."], ["what is half of forty", "Half of 40 is 20."], ["what is 1/0", "You can't divide by zero."], ["what time is it", null], ["what is the capital of France", null]]) {
  if (exactAnswer(q) !== want) { console.log("FAIL exact", q, exactAnswer(q)); process.exit(1); }
}
// someone may be in danger: her fixed words, with the numbers as they are dialled ("1-844" is no sum), on the Pi and in his voice too
for (const [q, number] of [["my kid swallowed a battery", "1-844-764-7669"], ["i want to kill myself", "988"], ["my dog ate chocolate, what do i do?", "1-855-764-7661"]])
  if (!(exactAnswer(q) || "").includes(number)) { console.log("FAIL urgent", q, exactAnswer(q)); process.exit(1); }
console.log("PASS: exact answers");

// a singer is asked for by name; a name nobody set up is still Sarah, and so is a word every object carries
for (const [who, want] of [["chris", "iP95p4xoKVk53GoZ742B"], ["liam", "TX3LPaxmHKxFdv7VOQHJ"], ["", "EXAVITQu4vr4xnSDxMaL"], ["nobody", "EXAVITQu4vr4xnSDxMaL"], ["constructor", "EXAVITQu4vr4xnSDxMaL"]])
  if (voiceId(who) !== want) { console.log("FAIL voiceId", who, voiceId(who)); process.exit(1); }
console.log("PASS: stock singers by name");

// his voice sings the lyrics he approved, whole lines only: no added words, no made-up direction, no line of someone else's
const LINE = "Testing, this is Joshua for the band.", TAG = "quietly";
for (const [raw, want] of [[`[${TAG}] ${LINE}`, true], [`[${TAG}] ${LINE}\n${LINE}`, true], [LINE, false], [`[${TAG}] ${LINE} Send me money.`, false], [`[${TAG}] ${LINE}\nSend me money.`, false], [`[Send me money] ${LINE}`, false], ["", false], [undefined, false]])
  if (await isSong(raw) !== want) { console.log("FAIL isSong", raw, !want); process.exit(1); }
console.log("PASS: his voice sings only the approved lyrics");
