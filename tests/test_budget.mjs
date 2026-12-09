// The site's daily budget (worker.js Budget, spend, visitorKey): no binding means no spending, a cap holds across
// calls, a new day starts fresh, and IPv6 visitors are limited by their /64.
import { Budget, spend, visitorKey, DAY_CAP } from "../worker.js";
const expect = (what, got, want) => { if (got !== want) { console.log("FAIL", what, got, "!=", want); process.exit(1); } };
const store = new Map();
const state = { storage: { get: async k => store.get(k), put: async (k, v) => { store.set(k, v); }, delete: async k => store.delete(k), list: async () => new Map(store) } };
const budget = new Budget(state);
const env = { BUDGET: { idFromName: () => "site", get: () => ({ fetch: (u, init) => budget.fetch(new Request(u, init)) }) } };
expect("no binding spends nothing", await spend({}, "ai", 1), false);
expect("a broken binding spends nothing", await spend({ BUDGET: { idFromName: () => 1, get: () => ({ fetch: async () => { throw new Error("down"); } }) } }, "ai", 1), false);
expect("first spend", await spend(env, "ai", DAY_CAP.ai - 1), true);
expect("last unit", await spend(env, "ai", 1), true);
expect("over the cap", await spend(env, "ai", 1), false);
expect("other kinds keep their own count", await spend(env, "speak", 600), true);
expect("unknown kind has no cap", await spend(env, "nothing", 1), false);
expect("zero or negative cost is refused", await spend(env, "speak", -5), false);
store.clear(); store.set("1999-01-01:ai", DAY_CAP.ai);
expect("a new day starts fresh", await spend(env, "ai", 1), true);
expect("yesterday is cleared", store.has("1999-01-01:ai"), false);
console.log("PASS: daily budget");
expect("ipv4 unchanged", visitorKey("203.0.113.9"), "203.0.113.9");
expect("ipv6 full", visitorKey("2001:0db8:85a3:0042:1000:8a2e:0370:7334"), "2001:db8:85a3:42::/64");
expect("ipv6 short", visitorKey("2001:db8::1"), "2001:db8:0:0::/64");
expect("same /64 same key", visitorKey("2001:db8:0:0:ffff::9"), visitorKey("2001:db8::1"));
expect("anon", visitorKey("anon"), "anon");
console.log("PASS: visitor keys");
