// /api/chat: a greeting with small talk in it gets a friendly answer, not the "couldn't find anything" refusal,
// and a chat answer is kept for five minutes at most, never a day (it can be about right now).
import worker, { smallTalk } from "../worker.js";

const expect = (what, got, want) => { if (got !== want) { console.log("FAIL", what, JSON.stringify(got), "!=", JSON.stringify(want)); process.exit(1); } };

// greeting plus small talk, in any order, is small talk
for (const q of ["hi how are you", "sam hi", "hi sam, how are you?", "hello, how are you doing?"]) {
  if (!smallTalk(q)) { console.log("FAIL: small talk not recognised:", q); process.exit(1); }
}
expect("hi how are you", smallTalk("hi how are you"), "Running fine, and ready. What do you need?");
expect("sam hi", smallTalk("sam hi"), "Hi. Ask me anything about Joshua Tree, or anything else.");
// a real question with a greeting in front is still a question
if (smallTalk("hi, how tall is the Eiffel Tower")) { console.log("FAIL: a real question became small talk"); process.exit(1); }
for (const [q, want] of [["hi, I am Josh", "Josh"], ["hello I'm Josh", "Josh"], ["my name is josh", "Josh"], ["I'm Josh!", "Josh"], ["call me Sam", "Sam"]]) {
  expect("introduction " + q, smallTalk(q), `Nice to meet you, ${want}. Ask me anything about Joshua Tree, or anything else.`);
}
for (const q of ["i'm fine", "I'm Tired", "I am looking for a good book", "i'm josh", "I'm back."]) {
  if (smallTalk(q)?.startsWith("Nice to meet you")) { console.log("FAIL: not an introduction, but greeted by name:", q); process.exit(1); }
}
console.log("PASS: greetings with small talk get a friendly answer, an introduction gets hello by name");

// the chat route end to end: no network, no model, a fake cache
const store = new Map();
globalThis.caches = { default: { match: async k => store.get(k.url)?.clone(), put: async (k, r) => { store.set(k.url, r); } } };
globalThis.fetch = async () => new Response(JSON.stringify({ query: { search: [] } }), { headers: { "content-type": "application/json" } });
const env = { ASSETS: { fetch: () => new Response("asset") }, BUDGET: { idFromName: () => "site", get: () => ({ fetch: async () => Response.json({ ok: true }) }) }, AI: { run: async () => ({ response: "UNKNOWN" }) } };
const ctx = { waitUntil: () => {} };
const chat = q => worker.fetch(new Request("https://turing.jaybulb.com/api/chat", { method: "POST",
  headers: { "content-type": "application/json" }, body: JSON.stringify({ messages: [{ role: "user", content: q }] }) }), env, ctx);

const res = await chat("hi how are you");
expect("chat small talk", (await res.json()).message.content, "Running fine, and ready. What do you need?");
const maxAge = Number((res.headers.get("cache-control") || "").match(/max-age=(\d+)/)?.[1] ?? Infinity);
if (!(maxAge <= 300)) { console.log("FAIL: chat answer kept too long, max-age", maxAge); process.exit(1); }
console.log("PASS: chat answers are cached for five minutes at most");
