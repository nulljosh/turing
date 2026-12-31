// Animations written by her own coder: Nanbeige4.3-3B with the adapter we trained on 2026-12-30, every line of web/hers as she
// left it. She was given the scene in words and a player that said what was wrong (branch impress, impress.py). web/live/run.js
// runs them (sea and city came after practice on scenes like these, seed 231; tree after seed 221; the others after seed 220), hero.js plays them at the top, demo.js runs one when asked.
window.HERS = [
  { name: "tree", title: "A tree at night", say: "a tree growing at night", ask: /\btree (grow|at night)/i, line: "I wrote this after more practice. It grows branch by branch." },
  { name: "city", title: "A city at night", say: "a city with its lights on", ask: /city (with (its )?lights|at night)/i, line: "My code too. Skyscrapers, with light running down the windows." },
  { name: "snow", title: "Snow at night", say: "snow on a dark hill at night", ask: /\bsnow (on|over|at)\b|snowy night/i, line: "My own code. A house on a hill, with one window lit." },
  { name: "sea", title: "Sunset at sea", say: "a sunset over the sea", ask: /sunset (over|at) (the )?sea/i, line: "I wrote this one too. The sky goes from purple to orange." },
  { name: "stars", title: "A burst of stars", say: "stars rushing outwards", ask: /stars (rush|flying|burst)|burst of stars/i, line: "Mine. They start small in the middle and grow as they fly." },
  { name: "planet", title: "A spinning planet", say: "a planet with a small moon", ask: /planet with a (small )?moon|spinning planet/i, line: "Mine as well. It looks a bit like a beach ball." }
];
