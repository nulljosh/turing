// What worker.js may run, what a run costs and who may ask. Apart from worker.js because a Worker's main file exports handlers only.
export const MODELS = {   // dollars per million tokens: in, cached in, out (Cloudflare's list, 2026-12-24)
  big: { id: "@cf/zai-org/glm-5.3", price: [1.4, 0.26, 4.4] },
  quick: { id: "@cf/deepseek-ai/deepseek-v4.1-flash-1017", price: [0.3, 0.006, 1.2] },
};
export const DAY_DOLLARS = 10, MAX_BODY = 4_000_000, MAX_OUT = 32000;

// what a run cost, from the usage the model reports; without one, a guess from the characters that is never too low
export function dollars(price, usage, sent, got) {
  const all = usage?.prompt_tokens ?? sent / 3, out = usage?.completion_tokens ?? got / 3;
  const cached = Math.min(all, usage?.prompt_tokens_details?.cached_tokens || 0);
  return ((all - cached) * price[0] + cached * price[1] + out * price[2]) / 1e6;
}

// equal without telling how much of a wrong key was right
export async function sameKey(given, key) {
  if (!key) return false;
  const [a, b] = await Promise.all([given, key].map(async k => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(k)))));
  return a.reduce((d, x, i) => d | (x ^ b[i]), 0) === 0;
}

// What a streamed answer used, added up as it goes by. A finished stream ends with the whole count. One that was stopped has
// only the pieces: some models count each piece by itself (added up), others count from the start each time (the last one).
export class Count {
  constructor() { this.tail = ""; this.sum = { prompt_tokens: 0, completion_tokens: 0 }; this.last = null; this.seen = 0; this.falls = false; this.chars = 0; }
  add(text) {
    const lines = (this.tail + text).split("\n");
    this.chars += text.length;
    this.tail = lines.pop();
    for (const l of lines) {
      if (!l.startsWith("data: {")) continue;
      let u;
      try { u = JSON.parse(l.slice(6)).usage; } catch { continue; }
      const total = u?.total_tokens ?? (u?.prompt_tokens || 0) + (u?.completion_tokens || 0);
      if (!u || !total) continue;
      if (total < this.seen) this.falls = true;
      this.seen = total;
      if (!this.last || total >= this.last.total) this.last = { total, usage: u };
      for (const k in this.sum) this.sum[k] += u[k] || 0;
    }
  }
  usage(finished) { return !this.last ? undefined : finished || !this.falls ? this.last.usage : this.sum; }
}
