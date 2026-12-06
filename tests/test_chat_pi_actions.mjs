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
for (const [q, want] of [["open notes", "[[open Notes]]"], ["open the files app", "[[open Files]]"], ["launch settings", "[[open Settings]]"],
  ["start terminal", "[[open Terminal]]"], ["open music", "[[open Music]]"], ["open the clock", "[[open Clock]]"], ["open reminders", "[[open Reminders]]"],
  ["what is 12 times 7", "[[calc 12*7]]"], ["calculate 3+4*2", "[[calc 3+4*2]]"], ["15% of 80", "[[calc 15/100*80]]"], ["what is 3 x 4", "[[calc 3*4]]"],
  ["12 divided by 4", "[[calc 12/4]]"], ["what is 10 minus 4", "[[calc 10-4]]"], ["what is (3+4)*2", "[[calc (3+4)*2]]"], ["7 plus 5", "[[calc 7+5]]"],
  ["go to example.com", "[[browse https://example.com]]"], ["open https://example.org/path", "[[browse https://example.org/path]]"],
  ["visit wikipedia.org", "[[browse https://wikipedia.org]]"]]) {
  const got = piAction(q);
  if (!got.endsWith("\n" + want) && got !== want) fail(q, JSON.stringify(got));
}
for (const q of ["what is a kernel", "why is the sky blue", "who are you", "notebook prices", "what is love",
  "open up to me", "go to bed", "open the door", "open notes.txt", "10/12/2026", "2026-12-06", "what is 2 things", "I have 3 times more", "go to sleep"]) {
  if (piAction(q)) fail("not an action:", q, JSON.stringify(piAction(q)));
}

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
