// cloud/worker.js, the hosted model behind `samantha code`: nobody gets in without the key, the day's money has a cap,
// and what a run cost is counted from what the model reports. A made-up model and a made-up counter: nothing is spent.
import assert from "node:assert";
import worker, { Spent } from "../cloud/worker.js";
import { Count, DAY_DOLLARS, MODELS, dollars, sameKey } from "../cloud/rules.js";

assert.ok(await sameKey("abc", "abc") && !(await sameKey("abd", "abc")) && !(await sameKey("", "")) && !(await sameKey("x", undefined)));
assert.strictEqual(dollars([1, 0.5, 4], { prompt_tokens: 1e6, completion_tokens: 1e6, prompt_tokens_details: { cached_tokens: 5e5 } }), 0.5 + 0.25 + 4);
assert.strictEqual(dollars([3, 1, 3], null, 3e6, 3e6), 6);   // no usage reported: a guess from the characters
const stream = 'data: {"choices":[],"usage":{"prompt_tokens":1}}\n\ndata: {"response":"","usage":{"prompt_tokens":900,"completion_tokens":100}}\n\ndata: [DONE]\n';
const counted = (pieces, finished) => { const c = new Count(); for (const p of pieces) c.add(p); return c.usage(finished); };
const piece = (i, o) => `data: {"choices":[{}],"usage":{"prompt_tokens":${i},"completion_tokens":${o},"total_tokens":${i + o}}}\n\n`;
assert.deepStrictEqual(counted([stream.slice(0, 70), stream.slice(70)], true), { prompt_tokens: 900, completion_tokens: 100 });   // cut mid-line
assert.deepStrictEqual(counted([piece(28, 0), piece(0, 3), piece(0, 4)], false), { prompt_tokens: 28, completion_tokens: 7 });       // stopped, each piece by itself
assert.strictEqual(counted([piece(28, 3), piece(28, 7)], false).completion_tokens, 7);                                              // stopped, counted from the start
assert.strictEqual(counted(["data: [DONE]\n"], true), undefined);

let used = 0, ran = [];
const store = new Map(), spent = new Spent({ storage: { get: async k => store.get(k), put: async (k, v) => store.set(k, v), list: async () => new Map(store), delete: async k => store.delete(k) } });
const env = {
  KEY: "right",
  SPENT: { idFromName: () => "day", get: () => ({ fetch: (url, init) => spent.fetch(new Request(url, init)) }) },
  AI: { run: async (id, ask) => { ran.push([id, ask]); return new Response(stream).body; } },
};
const waits = [], ctx = { waitUntil: p => waits.push(p) };
const post = (body, key = "right", path = "/v1/chat/completions") => worker.fetch(new Request("https://c.example" + path, { method: "POST", headers: { authorization: "Bearer " + key }, body: JSON.stringify(body) }), env, ctx);

assert.strictEqual((await post({ messages: [{ role: "user", content: "hi" }] }, "wrong")).status, 401);
assert.strictEqual((await worker.fetch(new Request("https://c.example/v1/models"), env, ctx)).status, 401);
assert.strictEqual((await post({ messages: [] })).status, 400);
assert.strictEqual((await post({}, "right", "/anything")).status, 404);
const ok = await post({ model: "quick", messages: [{ role: "user", content: "hi" }], tools: [{ type: "function" }], max_tokens: 9e9, secret: 1 });
assert.strictEqual(ok.status, 200);
assert.ok((await ok.text()).includes("[DONE]"));
await Promise.all(waits);
const [id, ask] = ran[0];
assert.strictEqual(id, MODELS.quick.id);
assert.ok(ask.stream && ask.tools.length === 1 && ask.max_tokens === 32000 && !("secret" in ask));
used = (await (await worker.fetch(new Request("https://c.example/v1/models", { headers: { authorization: "Bearer right" } }), env, ctx)).json()).used;
assert.ok(Math.abs(used - dollars(MODELS.quick.price, { prompt_tokens: 900, completion_tokens: 100 })) < 1e-12, String(used));
// an unknown model name is the big one, never a model of the caller's choosing
await post({ model: "@cf/anything/else", messages: [{ role: "user", content: "hi" }] });
assert.strictEqual(ran[1][0], MODELS.big.id);
// stopped part way: what came is still paid for
env.AI.run = async (id, ask) => { ran.push([id, ask]); return new ReadableStream({ start(c) { c.enqueue(new TextEncoder().encode(piece(1000, 0) + piece(0, 50))); } }); };
const sum = async () => (await (await spent.fetch(new Request("https://spent/", { method: "POST", body: "0" }))).json()).used, before = await sum();
const stop = (await post({ messages: [{ role: "user", content: "hi" }] })).body.getReader();
await stop.read(); await stop.cancel(); await Promise.all(waits);
assert.ok(Math.abs(await sum() - before - dollars(MODELS.big.price, { prompt_tokens: 1000, completion_tokens: 50 })) < 1e-12);
// the cap: once the day is spent, nothing runs
store.set(new Date().toISOString().slice(0, 10), DAY_DOLLARS);
const full = await post({ messages: [{ role: "user", content: "hi" }] });
assert.strictEqual(full.status, 429);
assert.ok((await full.json()).error.message.includes("spent") && ran.length === 3);
// the cap again, for requests sent at the same moment: the most each could cost is held before the model runs, so they
// cannot all get in on one look at the meter. Five are sent with room for two and a half: three run, two are told no.
const today = new Date().toISOString().slice(0, 10), held = dollars(MODELS.big.price, null, JSON.stringify({ messages: [{ role: "user", content: "hi" }] }).length, 32000 * 3);
store.set(today, DAY_DOLLARS - 2.5 * held);
const five = await Promise.all([1, 2, 3, 4, 5].map(() => post({ messages: [{ role: "user", content: "hi" }] })));
assert.deepStrictEqual(five.map(r => r.status).sort(), [200, 200, 200, 429, 429]);
assert.strictEqual(ran.length, 6);
assert.ok(await sum() <= DAY_DOLLARS + held && Math.abs(await sum() - DAY_DOLLARS - 0.5 * held) < 1e-12);   // held while they run
// when they end or are stopped, what was held becomes what was used, once each
const cost = dollars(MODELS.big.price, { prompt_tokens: 1000, completion_tokens: 50 });
for (const r of five.filter(r => r.status === 200)) { const s = r.body.getReader(); await s.read(); await s.cancel(); await s.cancel(); }
await Promise.all(waits);
assert.ok(Math.abs(await sum() - (DAY_DOLLARS - 2.5 * held) - 3 * cost) < 1e-12, String(await sum()));
// a model that fails to start gives back what was held, as a sentence, and the day never goes under zero
store.set(today, 1);
env.AI.run = async () => { throw new Error("model is down"); };
const down = await post({ messages: [{ role: "user", content: "hi" }] });
assert.ok(down.status === 502 && (await down.json()).error.message.includes("model is down") && Math.abs(await sum() - 1) < 1e-12);
assert.strictEqual((await (await spent.fetch(new Request("https://spent/", { method: "POST", body: "-5" }))).json()).used, 0);
console.log("code_cloud worker ok");
