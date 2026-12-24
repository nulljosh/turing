// The big model behind `samantha code` on a computer too small for a local one. Off unless you turn it on (app/code_cloud.py):
// the request goes here only with the key, which is a Worker secret and a file on your own computer. The shape is OpenAI's chat
// completions, streamed. It is a Worker of its own, so nothing it spends comes out of the website's daily budget.
//   cd cloud && npx wrangler deploy && npx wrangler secret put KEY
import { Count, DAY_DOLLARS, dollars, MAX_BODY, MAX_OUT, MODELS, sameKey } from "./rules.js";

// The day's dollars, in one place for every location. With ?cap= the look and the adding are one step, so two requests at
// the same moment cannot both get in under the cap: a day already at or over it adds nothing and answers full.
export class Spent {
  constructor(state) { this.state = state; }
  async fetch(request) {
    const add = Number(await request.text()) || 0, day = new Date().toISOString().slice(0, 10);
    const cap = Number(new URL(request.url).searchParams.get("cap")) || Infinity, was = (await this.state.storage.get(day)) || 0;
    if (was >= cap) return Response.json({ used: was, full: true });
    const used = Math.max(0, was + add);   // never under zero: money held yesterday may be given back today
    if (add) {
      for (const old of (await this.state.storage.list()).keys()) if (old !== day) await this.state.storage.delete(old);
      await this.state.storage.put(day, used);
    }
    return Response.json({ used });
  }
}
const meter = async (env, add, cap) => (await env.SPENT.get(env.SPENT.idFromName("day")).fetch("https://spent/" + (cap ? "?cap=" + cap : ""), { method: "POST", body: String(add) })).json();
const no = (status, message) => Response.json({ error: { message } }, { status });

export default {
  async fetch(request, env, ctx) {
    const url = new URL(request.url);
    if (!(await sameKey((request.headers.get("authorization") || "").replace(/^Bearer /, ""), env.KEY))) return no(401, "That key is not right.");
    if (url.pathname === "/v1/models") return Response.json({ data: Object.keys(MODELS).map(id => ({ id })), used: (await meter(env, 0)).used, cap: DAY_DOLLARS });
    if (url.pathname !== "/v1/chat/completions" || request.method !== "POST") return no(404, "Nothing here.");
    const text = await request.text();
    if (text.length > MAX_BODY) return no(413, "That conversation is too long. /clear starts a new one.");
    let body;
    try { body = JSON.parse(text); } catch { return no(400, "That was not JSON."); }
    const model = MODELS[body.model] || MODELS.big;
    if (!Array.isArray(body.messages) || !body.messages.length) return no(400, "No messages.");
    const ask = { messages: body.messages, stream: true, stream_options: { include_usage: true }, temperature: body.temperature ?? 0.2, max_tokens: Math.min(Number(body.max_tokens) || MAX_OUT, MAX_OUT) };
    for (const k of ["tools", "tool_choice", "reasoning_effort"]) if (body[k]) ask[k] = body[k];
    // The most this run could cost is held before the model starts, in the same step as the look at the cap, and the
    // difference is settled at the end. Requests sent together can then pass the cap by one held amount at most.
    const held = dollars(model.price, null, text.length, ask.max_tokens * 3);
    if ((await meter(env, held, DAY_DOLLARS)).full) return no(429, `Today's $${DAY_DOLLARS} is spent. It starts again at midnight UTC.`);
    let stream, settled = false;
    try { stream = await env.AI.run(model.id, ask); } catch (e) { await meter(env, -held); return no(502, String(e?.message || e).slice(0, 300)); }
    // counted as it goes by, not in waitUntil: that is cut off 30 seconds in, and a long answer takes minutes
    const from = stream.getReader(), count = new Count(), letters = new TextDecoder();
    const settle = finished => settled || (settled = true, meter(env, dollars(model.price, count.usage(finished), text.length, count.chars) - held));
    const out = new ReadableStream({
      async pull(to) {
        let got;
        try { got = await from.read(); } catch (e) { await settle(false); return to.error(e); }
        if (got.done) { await settle(true); return to.close(); }
        count.add(letters.decode(got.value, { stream: true }));
        to.enqueue(got.value);
      },
      cancel(why) { ctx.waitUntil(Promise.all([settle(false), from.cancel(why)])); },
    });
    return new Response(out, { headers: { "content-type": "text/event-stream", "cache-control": "no-store" } });
  },
};
