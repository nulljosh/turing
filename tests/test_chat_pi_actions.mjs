// Joshua Tree's Pi asks /api/chat with a system text naming [[led blink]]: a plain request gets the Pi's action line,
// the action-results turn after it gets a plain "Done." (no actions, so the Pi's loop ends), and a browser chat never sees them.
import worker, { piAction } from "../worker.js";

const fail = (...a) => { console.log("FAIL", ...a); process.exit(1); };
for (const [q, want] of [["blink the light", "[[led blink]]"], ["sam blink the light", "[[led blink]]"], ["flash the LED", "[[led blink]]"],
  ["note buy milk", "[[note buy milk]]"], ["take a note: call mom", "[[note call mom]]"], ["open the calculator", "[[open Calculator]]"],
  ["say hello there", "[[say hello there]]"], ["status", "[[status]]"], ["list files", "[[list]]"]]) {
  const got = piAction(q);
  if (!got.endsWith("\n" + want) && got !== want) fail(q, JSON.stringify(got));
}
for (const q of ["what is a kernel", "why is the sky blue", "who are you", "notebook prices"]) if (piAction(q)) fail("not an action:", q);

const store = new Map();
globalThis.caches = { default: { match: async k => store.get(k.url)?.clone(), put: async (k, r) => { store.set(k.url, r); } } };
globalThis.fetch = async () => new Response(JSON.stringify({ query: { search: [] } }), { headers: { "content-type": "application/json" } });
const env = { ASSETS: { fetch: () => new Response("asset") }, AI: { run: async () => ({ response: "UNKNOWN" }) } };
const ctx = { waitUntil: () => {} };
const SYS = { role: "system", content: "You are Samantha... [[led blink]] blinks the Pi's green light once." };
const chat = async messages => (await (await worker.fetch(new Request("https://turing.jaybulb.com/api/chat", { method: "POST",
  headers: { "content-type": "application/json" }, body: JSON.stringify({ model: "samantha", stream: false, messages }) }), env, ctx)).json()).message.content;

let a = await chat([SYS, { role: "user", content: "blink the light" }]);
if (!a.includes("\n[[led blink]]")) fail("Pi chat got no action:", JSON.stringify(a));
a = await chat([SYS, { role: "user", content: "blink the light" }, { role: "assistant", content: "Blinking the light.\n[[led blink]]" }, { role: "user", content: "led: blinked" }]);
if (a !== "Done.") fail("results turn:", JSON.stringify(a));
a = await chat([{ role: "user", content: "blink the light" }]);
if (a.includes("[[")) fail("a browser chat got a Pi action:", JSON.stringify(a));
console.log("PASS: the Pi's Samantha gets its actions from Turing, the results turn ends the loop, browsers never see them");
