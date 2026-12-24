// What worker.js may run, what a run costs and who may ask. Apart from worker.js because a Worker's main file exports handlers only.
export const MODELS = {   // dollars per million tokens: in, cached in, out (Cloudflare's list, 2026-12-24)
  big: { id: "@cf/zai-org/glm-5.3", price: [1.4, 0.26, 4.4] },
  quick: { id: "@cf/deepseek-ai/deepseek-v4.1-flash-1017", price: [0.3, 0.006, 1.2] },
};
export const DAY_DOLLARS = 3, MAX_BODY = 4_000_000, MAX_OUT = 16000;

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

// the last usage in a streamed answer, and how many characters came
export function usageIn(text) {
  const found = text.split("\n").filter(l => l.startsWith("data: {")).map(l => { try { return JSON.parse(l.slice(6)).usage; } catch { return null; } }).filter(Boolean);
  return found.at(-1);
}
