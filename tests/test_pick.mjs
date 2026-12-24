// The site's picker reads the model's answer however Workers AI hands it over: as text, as the object it already
// parsed (since 2026-12 for any reply that is JSON), or only in choices. And it still refuses what was not typed.
import { pick, reply } from "../worker.js";

const same = (what, got, want) => { if (JSON.stringify(got) !== JSON.stringify(want)) { console.log("FAIL", what, JSON.stringify(got), "!=", JSON.stringify(want)); process.exit(1); } };
const call = { tool: "set_heading", arg: "Samantha rocks" }, text = JSON.stringify(call), q = "i want the big headline to say Samantha rocks";
const says = out => ({ AI: { run: async () => out } });
for (const [how, out] of [["text", { response: text }], ["an object", { response: call }], ["choices", { choices: [{ message: { content: text } }] }],
  ["both", { response: call, choices: [{ message: { content: text } }] }]]) same("picks from " + how, await pick(says(out), q, []), call);
same("an invented argument", await pick(says({ response: { tool: "set_heading", arg: "evil.example" } }), q, []), { tool: null, arg: "" });
same("an unknown tool", await pick(says({ response: { tool: "eval", arg: "" } }), q, []), { tool: null, arg: "" });
same("no answer", [reply({}), reply(null), reply({ response: "" })], ["", "", ""]);
console.log("PASS: the picker reads text, an object or choices, and refuses the rest");
