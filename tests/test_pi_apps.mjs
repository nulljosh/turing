// web/plank_kit.js: what a model brings from other languages is undone, text is left alone, and a program gets the kit it uses.
import { appRules, EXAMPLES, KIT, kindOf, plain, withKit, withoutKit } from "../web/plank_kit.js";

const is = (got, want, why) => { if (got !== want) { console.log("FAIL", why, JSON.stringify(got), "wanted", JSON.stringify(want)); process.exit(1); } };
is(plain('let a = 5; // five\nlet u = "http://x; y" # site'), 'let a = 5\n\nlet u = "http://x; y"'.replace("5\n\n", "5\n"), "comments and semicolons go, text stays:");
is(plain("if !won && n != 0xFF || a {\n}\nelse {\n}"), "if not won and n != 255 or a {\n} else {\n}", "operators, hex, else:");
is(plain("text(1, 2, \"1\u201310 \u2192 go\", 3)"), "text(1, 2, \"1-10  go\", 3)", "ASCII only:");
const p = withKit("extern fn jtw_open() -> int\nfn main() {\n  button(1, 2, 90, \"Go\")\n}");
is(p.startsWith("fn main() {\n  button("), true, "the program comes first, so line numbers are its own:");
for (const f of ["fn button(", "fn card(", "fn disc(", "extern fn jtw_fill(", "extern fn jtw_text("]) is(p.split(f).length, 2, f + " once:");
for (const f of ["fn big(", "fn wait(", "jtw_open"]) is(p.includes(f), false, f + " is not used:");
is(withKit("fn disc(a: int) { }\nfn main() { disc(1) }").split("fn disc(").length, 2, "her own disc wins:");
is(withoutKit("Hi.\n```\n" + p + "```\n[[app go]]"), "Hi.\n```\nfn main() {\n  button(1, 2, 90, \"Go\")\n}\n```\n[[app go]]", "the kit comes off again:");
for (const [, f] of KIT.matchAll(/^fn (\w+)/gm)) is(appRules("").includes(f + "("), true, f + " is in the rules:");
for (const [q, k] of [["build an app called dice that rolls a die", "coin"], ["make a snake game app", "snake"], ["make a tic tac toe app", "board"], ["build a tip calculator app", "form"],
  ["make a stopwatch app called watch", "watch"], ["build an app called clock that flips a coin", "coin"]]) is(kindOf(q), k, q);
for (const [k, e] of Object.entries(EXAMPLES)) { is(withKit(e).length < 5000, true, k + " fits an answer:"); is(plain(e).trim(), e.trim(), k + " is already plain Plank:"); }
is(appRules("a tip calculator app").includes(EXAMPLES.form.trim()), true, "the nearest example goes with the rules:");
console.log("PASS: her Pi apps get their kit, and only Plank reaches the compiler");
