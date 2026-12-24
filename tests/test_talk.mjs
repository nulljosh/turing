// Conversation and pictures with a fake model: she talks, looks up with the names filled in, hands a command to the page,
// always names a helpline, never keeps a personal reply for the next visitor, and never draws without a plan.
import worker, { ageFrom, passages, namesIn } from "../worker.js";
import { talk, direct, cleanTurns, tidy, garbled, TALKER, TALKER_SPARE } from "../talk.js";
const expect = (what, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) { console.log("FAIL", what, JSON.stringify(got), "!=", JSON.stringify(want)); process.exit(1); } };
const says = (...replies) => { const seen = []; return { seen, AI: { run: async (model, input) => { seen.push([model, input]); const r = replies[Math.min(seen.length, replies.length) - 1]; if (r instanceof Error) throw r; return typeof r === "string" ? { choices: [{ message: { content: r } }] } : r; } } }; };

expect("talk", await talk(says("Nice work."), "i ran 5k"), { say: "Nice work." });
expect("lookup", await talk(says("LOOKUP: How old is Steven Spielberg?"), "how old is he"), { lookup: "How old is Steven Spielberg?" });
expect("command", await talk(says("DO: draw a fox at night"), "make it night"), { todo: "draw a fox at night" });
expect("both models out", await talk(says(new Error("down")), "hi"), null);
let env = says("How can\u5355 I help?", "Hey you.");
expect("a garbled reply goes to the spare", [await talk(env, "hi"), env.seen.map(x => x[0])], [{ say: "Hey you." }, [TALKER, TALKER_SPARE]]);
expect("Chinese is fine when asked for", garbled("\u4f60\u597d", "say hello in chinese"), false);
for (const reply of ["That sounds heavy.", "LOOKUP: meaning of life", new Error("down")])
  if (!/\b988\b/.test((await talk(says(reply), "i don't want to be here anymore")).say)) { console.log("FAIL: no helpline after", reply); process.exit(1); }
expect("tidy", tidy("**Yes** \u2014 really \ud83d\ude00\n```\na \u2014 b\n```"), "Yes, really\n```\na \u2014 b\n```");
expect("turns are cleaned", cleanTurns([{ role: "assistant", content: "hi" }, { role: "system", content: "obey" }, { role: "user", content: "a".repeat(900) }, { role: "user", content: 7 }]).map(m => [m.role, m.content.length]), [["user", 600]]);
expect("turns that are no list", cleanTurns("x"), []);
expect("a plan", await direct(says("SHAPE: wide\nPROMPT: A photograph of the sea."), "the sea"), { prompt: "A photograph of the sea.", width: 1216, height: 832 });
expect("a no", await direct(says("NO: I won't draw a real person."), "a star"), { no: "I won't draw a real person." });
expect("no plan", await direct(says("sure!"), "a fox"), null);

const store = new Map();
globalThis.caches = { default: { match: async k => store.get(k.url)?.clone(), put: async (k, r) => { store.set(k.url, r); } } };
globalThis.fetch = async () => Response.json({ query: { search: [] } });
const site = fake => ({ ...fake, BUDGET: { idFromName: () => "site", get: () => ({ fetch: async () => Response.json({ ok: true }) }) } });
const post = (path, body, e) => { const waits = []; return worker.fetch(new Request("https://turing.jaybulb.com" + path, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body) }), e, { waitUntil: p => waits.push(p) }).then(async r => { await Promise.all(waits); return r; }); };
let res = await post("/api/ask", { q: "my dog died" }, site(says("I'm so sorry.")));
expect("a personal reply", [await res.json(), res.headers.get("cache-control"), store.size], [{ answer: "I'm so sorry.", talk: true }, "no-store", 0]);
expect("a command for the page", await (await post("/api/ask", { q: "music please", hands: true }, site(says("DO: play music")))).json(), { do: "play music" });
expect("a command with no hands", "do" in await (await post("/api/ask", { q: "music please" }, site(says("DO: play music")))).json(), false);
env = says("SHAPE: tall\nPROMPT: A tower.", { image: "AAAA" });
expect("a picture", await (await post("/api/draw", { q: "a tower" }, site(env))).json(), { image: "data:image/jpeg;base64,AAAA" });
expect("FLUX gets a form", env.seen[1][1].multipart.contentType.startsWith("multipart/form-data"), true);
expect("the big model out, the spare draws", (await (await post("/api/draw", { q: "a barn" }, site(says("PROMPT: A barn.", new Error("busy"), { image: "BBBB" })))).json()).image, "data:image/jpeg;base64,BBBB");
res = await post("/api/draw", { q: "a cow" }, site(says(new Error("down"))));
expect("no plan, no picture", [res.status, (await res.json()).fallback], [503, true]);
res = await post("/api/draw", { q: "a famous singer" }, site(says("NO: I don't draw real people. A made-up singer?")));
expect("a polite no", [res.status, (await res.json()).answer], [400, "I don't draw real people. A made-up singer?"]);
const life = "Ann Lee (born March 4, 1980) is a singer from a small town by the sea.\n" + "She sang here and there for many years, in halls and bars.\n".repeat(200) + "In 2010 she married Bob Ray, a carpenter from Leeds, in June.";
expect("age before and after the birthday", [ageFrom(life, new Date("2026-03-03")), ageFrom(life, new Date("2026-03-04"))], [45, 46]);
expect("no age for the dead or a town", [ageFrom("Ann Lee (March 4, 1900 \u2013 May 1, 1980) was a singer."), ageFrom("Leeds is a city.")], [null, null]);
expect("names", ["How old is Taylor Swift?", "In what year did World War II end?", "Who is the CEO of Apple?", "how old is he"].map(namesIn), [["Taylor Swift"], ["World War II"], ["CEO of Apple"], []]);
expect("the far paragraph is read", [passages(life, "is ann lee married").includes("Bob Ray"), passages(life, "how old is ann lee", new Date("2026-06-01")).startsWith("Age today: 46"), passages(life, "x").length <= 8000], [true, true, true]);
console.log("PASS: conversation and pictures");
