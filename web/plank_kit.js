// The apps Samantha builds on Joshua Tree's Pi (worker.js piApp). She writes in Plank, which no model has been trained on, and
// the Pi's own compiler (user/plankc in the joshuatree repo) builds it. The model gets the rules below and one whole program
// like the one asked for, and writes only its own functions: the kit under it does the window, round corners, large digits, buttons and the timer, so an
// app comes out centred and readable. withKit adds the kit functions a program uses after it, so the compiler's line numbers
// are still the model's own. plain undoes what it brings from other languages.
// tests/test_pi_apps.mjs; the kit and the examples were built with plankc and played on the Pi's desktop in QEMU.
export const KIT = String.raw`extern fn jtw_open() -> int
extern fn jtw_width() -> int
extern fn jtw_height() -> int
extern fn jtw_fill(x: int, y: int, w: int, h: int, rgb: int) -> int
extern fn jtw_text(x: int, y: int, s: str, rgb: int, bold: int) -> int
extern fn jtw_present() -> int
extern fn jtw_wait() -> int
extern fn jtw_key() -> int
extern fn jtw_x() -> int
extern fn jtw_y() -> int
fn rect(x: int, y: int, w: int, h: int, rgb: int) { jtw_fill(x, y, w, h, rgb) }
fn text(x: int, y: int, s: str, rgb: int) { jtw_text(x, y, s, rgb, 0) }
fn bold(x: int, y: int, s: str, rgb: int) { jtw_text(x, y, s, rgb, 1) }
fn middle(y: int, s: str, rgb: int) { jtw_text((jtw_width() - len(s) * 7) / 2, y, s, rgb, 0) }
fn clear(rgb: int) { jtw_fill(0, 0, jtw_width(), jtw_height(), rgb) }
fn title(s: str, rgb: int) { jtw_text((jtw_width() - len(s) * 9) / 2, 14, s, rgb, 1) }
fn hint(s: str) { jtw_text((jtw_width() - len(s) * 7) / 2, 298, s, 9342612, 0) }
fn letter(key: int) -> str {
  if key < 32 or key > 126 { return "" }
  let all = " !\"#$%&'()*+,-./0123456789:;<=>?@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]^_${'`'}abcdefghijklmnopqrstuvwxyz{|}~"
  return all[key - 32..key - 31]
}
fn number(s: str) -> int {
  var n = 0
  for c in s {
    let d = "0123456789".find(c) ?? -1
    if d >= 0 and n < 1000000000 { n = n * 10 + d }
  }
  return n
}
fn disc(cx: int, cy: int, r: int, rgb: int) {
  var w = 0
  for i in 0..r * 2 + 1 {
    let dy = i - r
    w = 0
    while (w + 1) * (w + 1) + dy * dy <= r * r { w += 1 }
    jtw_fill(cx - w, cy + dy, w * 2 + 1, 1, rgb)
  }
}
fn card(x: int, y: int, w: int, h: int, rgb: int) {
  jtw_fill(x + 8, y, w - 16, h, rgb)
  jtw_fill(x, y + 8, w, h - 16, rgb)
  disc(x + 8, y + 8, 8, rgb)
  disc(x + w - 9, y + 8, 8, rgb)
  disc(x + 8, y + h - 9, 8, rgb)
  disc(x + w - 9, y + h - 9, 8, rgb)
}
fn button(x: int, y: int, w: int, label: str) {
  card(x, y, w, 36, 25292)
  jtw_text(x + (w - len(label) * 8) / 2, y + 9, label, 16777215, 1)
}
fn hit(x: int, y: int, w: int, h: int) -> bool {
  return jtw_x() >= x and jtw_x() < x + w and jtw_y() >= y and jtw_y() < y + h
}
fn big(cx: int, y: int, n: int, tall: int, ink: int) {
  var size = tall
  var rgb = ink
  if tall > 300 {
    size = min(max(ink, 24), 120)
    rgb = tall
  }
  let s = "\(n)"
  let w = size * 3 / 5
  let t = max(size / 8, 2)
  var x = cx - (len(s) * (w + t * 2) - t * 2) / 2
  for c in s {
    let k = "0123456789-".find(c) ?? 0
    let on = [119, 36, 93, 109, 46, 107, 123, 37, 127, 111, 8][k]
    let h = size / 2
    if on % 2 == 1 { jtw_fill(x, y, w, t, rgb) }
    if on / 2 % 2 == 1 { jtw_fill(x, y, t, h, rgb) }
    if on / 4 % 2 == 1 { jtw_fill(x + w - t, y, t, h, rgb) }
    if on / 8 % 2 == 1 { jtw_fill(x, y + h - t / 2, w, t, rgb) }
    if on / 16 % 2 == 1 { jtw_fill(x, y + h, t, h, rgb) }
    if on / 32 % 2 == 1 { jtw_fill(x + w - t, y + h, t, h, rgb) }
    if on / 64 % 2 == 1 { jtw_fill(x, y + size - t, w, t, rgb) }
    x += w + t * 2
  }
}
fn wait(ms: int) -> int {
  let w = peek(global(30))
  let e = peek(global(31))
  if w == 0 or e == 0 { return -1 }
  let end = time() + float(ms) / 1000.0
  while true {
    let r = syscall(385, e, peek(w + 24), 0)
    poke(w + 24, 0)
    if r == 1 {
      let kind = peek(e) % 4294967296
      if kind == 4 {
        if syscall(384, w, 0, 0) == 0 { return 4 }
      } else if kind == 1 or kind == 2 { return kind }
    } else if r != -11 {
      return -1
    } else if time() >= end {
      return 0
    } else {
      syscall(158, 0, 0, 0)
    }
  }
  return -1
}
`;
// One whole app of each kind. The one nearest the request goes with the rules, so a game comes with a game and a form with a form.
export const EXAMPLES = {
  coin: String.raw`fn draw(heads: bool, flips: int) {
  clear(16119287)
  title("Coin", 1842206)
  disc(252, 130, 72, 14722304)
  disc(252, 130, 64, 16763904)
  if heads {
    disc(230, 112, 7, 1842206)
    disc(274, 112, 7, 1842206)
    card(222, 146, 60, 20, 1842206)
  } else {
    big(252, 100, 25, 60, 1842206)
  }
  middle(214, if heads { "Heads" } else { "Tails" }, 1842206)
  button(192, 244, 120, "Flip")
  hint("\(flips) flips. Space flips, Esc closes.")
  jtw_present()
}

fn main() {
  if jtw_open() != 0 { return }
  var heads = true
  var flips = 0
  while true {
    draw(heads, flips)
    let event = wait(1000)
    var flip = false
    if event == -1 { return }
    if event == 1 {
      let key = jtw_key()
      if key == 259 { return }
      if key == 32 or key == 258 { flip = true }
    }
    if event == 2 and hit(192, 244, 120, 36) { flip = true }
    if flip {
      heads = random(1, 2) == 1
      flips += 1
    }
  }
}
`,
  snake: String.raw`fn has(cells: [int], c: int) -> bool {
  for x in cells {
    if x == c { return true }
  }
  return false
}

fn place(body: [int]) -> int {
  var c = random(0, 275)
  while has(body, c) { c = random(0, 275) }
  return c
}

fn draw(body: [int], food: int, score: int, over: bool) {
  clear(660510)
  title("Snake", 16777215)
  rect(22, 44, 460, 240, 1713203)
  disc(32 + food % 23 * 20, 54 + food / 23 * 20, 8, 16726832)
  for i in 0..len(body) {
    card(23 + body[i] % 23 * 20, 45 + body[i] / 23 * 20, 18, 18, if i == 0 { 11069109 } else { 3458905 })
  }
  if over {
    card(152, 126, 200, 76, 16777215)
    middle(144, "Game over: \(score)", 1842206)
    middle(170, "Space plays again", 7237230)
  }
  hint("Score \(score). Arrows turn, Esc closes.")
  jtw_present()
}

fn main() {
  if jtw_open() != 0 { return }
  var body = [148, 147, 146]
  var food = place(body)
  var dx = 1
  var dy = 0
  var score = 0
  var over = false
  while true {
    draw(body, food, score, over)
    let event = wait(130)
    if event == -1 { return }
    if event == 1 {
      let key = jtw_key()
      if key == 259 { return }
      if key >= 256 and key <= 257 and dy == 0 {
        dx = 0
        dy = if key == 256 { -1 } else { 1 }
      } else if key >= 261 and key <= 262 and dx == 0 {
        dy = 0
        dx = if key == 261 { -1 } else { 1 }
      } else if key == 32 and over {
        body = [148, 147, 146]
        food = place(body)
        dx = 1
        dy = 0
        score = 0
        over = false
      }
    }
    if event == 0 and not over {
      let x = body[0] % 23 + dx
      let y = body[0] / 23 + dy
      let next = y * 23 + x
      if x < 0 or x > 22 or y < 0 or y > 11 or has(body, next) {
        over = true
      } else {
        body.insert(0, next)
        if next == food {
          score += 1
          food = place(body)
        } else {
          body.pop()
        }
      }
    }
  }
}
`,
  board: String.raw`fn winner(b: [int]) -> int {
  let lines = [[0, 1, 2], [3, 4, 5], [6, 7, 8], [0, 3, 6], [1, 4, 7], [2, 5, 8], [0, 4, 8], [2, 4, 6]]
  for l in lines {
    if b[l[0]] != 0 and b[l[0]] == b[l[1]] and b[l[1]] == b[l[2]] { return b[l[0]] }
  }
  for c in b {
    if c == 0 { return 0 }
  }
  return 3
}

fn reply(b: [int]) -> int {
  for who in [2, 1] {
    for i in 0..9 {
      if b[i] == 0 {
        b[i] = who
        let won = winner(b) == who
        b[i] = 0
        if won { return i }
      }
    }
  }
  if b[4] == 0 { return 4 }
  var i = random(0, 8)
  while b[i] != 0 { i = random(0, 8) }
  return i
}

fn draw(b: [int], at: int, won: int) {
  clear(16119287)
  title("Tic Tac Toe", 1842206)
  for i in 0..9 {
    let x = 156 + i % 3 * 65
    let y = 42 + i / 3 * 65
    card(x, y, 62, 62, if i == at and won == 0 { 13427199 } else { 16777215 })
    if b[i] == 1 {
      for k in 0..31 {
        rect(x + 14 + k, y + 15 + k, 5, 3, 25292)
        rect(x + 44 - k, y + 15 + k, 5, 3, 25292)
      }
    }
    if b[i] == 2 {
      disc(x + 31, y + 31, 19, 16726832)
      disc(x + 31, y + 31, 13, 16777215)
    }
  }
  let words = ["You are X. Your turn.", "You win!", "I win.", "A draw."]
  middle(242, words[won], 1842206)
  if won != 0 { button(192, 258, 120, "Again") }
  hint("Arrows and Space, or a click. Esc closes.")
  jtw_present()
}

fn main() {
  if jtw_open() != 0 { return }
  var b = [0, 0, 0, 0, 0, 0, 0, 0, 0]
  var at = 4
  while true {
    let won = winner(b)
    draw(b, at, won)
    let event = wait(1000)
    var go = false
    if event == -1 { return }
    if event == 1 {
      let key = jtw_key()
      if key == 259 { return }
      if key == 256 and at > 2 { at -= 3 }
      if key == 257 and at < 6 { at += 3 }
      if key == 261 and at % 3 > 0 { at -= 1 }
      if key == 262 and at % 3 < 2 { at += 1 }
      if key == 32 or key == 258 { go = true }
    }
    if event == 2 {
      for i in 0..9 {
        if won == 0 and hit(156 + i % 3 * 65, 42 + i / 3 * 65, 62, 62) {
          at = i
          go = true
        }
      }
      if won != 0 and hit(192, 258, 120, 36) { go = true }
    }
    if go and won != 0 {
      b = [0, 0, 0, 0, 0, 0, 0, 0, 0]
    } else if go and b[at] == 0 {
      b[at] = 1
      if winner(b) == 0 { b[reply(b)] = 2 }
    }
  }
}
`,
  form: String.raw`fn field(y: int, label: str, typed: str, on: bool) {
  text(112, y + 10, label, 7237230)
  card(212, y, 180, 36, if on { 25292 } else { 14803430 })
  card(214, y + 2, 176, 32, 16777215)
  bold(226, y + 10, typed + (if on { "_" } else { "" }), 1842206)
}

fn money(cents: int) -> str {
  let c = cents % 100
  return "$\(cents / 100)." + (if c < 10 { "0" } else { "" }) + str(c)
}

fn draw(bill: str, tip: str, at: int) {
  clear(16119287)
  title("Tip", 1842206)
  field(56, "Bill, dollars", bill, at == 0)
  field(102, "Tip, percent", tip, at == 1)
  let cents = number(bill) * 100
  let extra = cents * number(tip) / 100
  card(112, 158, 280, 74, 16777215)
  text(132, 172, "Tip", 7237230)
  bold(292, 172, money(extra), 1842206)
  text(132, 200, "Total", 7237230)
  bold(292, 200, money(cents + extra), 25292)
  button(192, 244, 120, "Clear")
  hint("Type a number. Enter moves on, Backspace deletes, Esc closes.")
  jtw_present()
}

fn main() {
  if jtw_open() != 0 { return }
  var bill = ""
  var tip = "15"
  var at = 0
  while true {
    draw(bill, tip, at)
    let event = wait(1000)
    if event == -1 { return }
    if event == 1 {
      let key = jtw_key()
      if key == 259 { return }
      if key == 258 or key == 256 or key == 257 { at = 1 - at }
      var s = if at == 0 { bill } else { tip }
      if key == 8 and len(s) > 0 { s = s[0..len(s) - 1] }
      if key >= 48 and key <= 57 and len(s) < 6 { s = s + letter(key) }
      if at == 0 { bill = s } else { tip = s }
    }
    if event == 2 {
      if hit(212, 56, 180, 36) { at = 0 }
      if hit(212, 102, 180, 36) { at = 1 }
      if hit(192, 244, 120, 36) {
        bill = ""
        at = 0
      }
    }
  }
}
`,
  watch: String.raw`fn two(n: int) -> str {
  return (if n < 10 { "0" } else { "" }) + str(n)
}

fn draw(tenths: int, running: bool, laps: [str]) {
  clear(660510)
  title("Stopwatch", 16777215)
  big(170, 62, tenths / 600, 80, 16777215)
  disc(222, 88, 5, 25292)
  disc(222, 116, 5, 25292)
  big(252, 62, tenths / 100 % 6, 80, 16777215)
  big(316, 62, tenths / 10 % 10, 80, 16777215)
  big(374, 102, tenths % 10, 40, 5023231)
  for i in 0..min(len(laps), 3) { middle(164 + i * 22, laps[len(laps) - 1 - i], 11579573) }
  button(102, 244, 92, if running { "Stop" } else { "Start" })
  button(206, 244, 92, "Lap")
  button(310, 244, 92, "Reset")
  hint("Space starts and stops, L laps, R resets, Esc closes.")
  jtw_present()
}

fn now() -> int { return int(time() * 10.0) }

fn main() {
  if jtw_open() != 0 { return }
  var kept = 0
  var began = 0
  var running = false
  var laps: [str] = []
  while true {
    let tenths = if running { kept + now() - began } else { kept }
    draw(tenths, running, laps)
    let event = wait(100)
    var key = 0
    if event == -1 { return }
    if event == 1 { key = jtw_key() }
    if event == 2 and hit(102, 244, 92, 36) { key = 32 }
    if event == 2 and hit(206, 244, 92, 36) { key = 108 }
    if event == 2 and hit(310, 244, 92, 36) { key = 114 }
    if key == 259 { return }
    if key == 32 {
      if running { kept = tenths } else { began = now() }
      running = not running
    }
    if key == 108 { laps.append("Lap \(len(laps) + 1): \(tenths / 600):" + two(tenths / 10 % 60) + ".\(tenths % 10)") }
    if key == 114 {
      kept = 0
      began = now()
      laps = []
    }
  }
}
`,
};
const KINDS = [["watch", /\b(?:stop ?watch|timer|clock|countdown|pomodoro|metronome|seconds)\b/i],
  ["board", /\b(?:tic|board|connect|memory|puzzle|checkers|match|cards?|mine(?:s|sweeper)?|sudoku|lights|piano|paint|draw with|pixels?)\b/i],
  ["snake", /\b(?:game|snake|pong|jump|fly|flappy|race|racing|catch|fall(?:ing)?|dodge|shoot|space|arcade|breakout|tetris|ball|bounc\w*|animat\w*|moving)\b/i],
  ["form", /\b(?:calculat\w*|convert\w*|type|typing|list|to-?do|tip|notes?|quiz|guess|words?|hangman|form|names?|enter|tracker|budget|log)\b/i]];
export const kindOf = asked => (KINDS.find(([, re]) => re.test(asked.replace(/\b(?:called|named)\s+\S+/i, ""))) || ["coin"])[0];
const RULES = String.raw`You are Samantha, the assistant inside Joshua Tree, a small computer. The person asked you to build an app. Answer with one short plain sentence about the app, then one @@@ block holding the whole program, then [[app NAME]] on its own line (NAME: the name they gave, or a short one you pick, 1 to 8 letters a-z). Nothing else.

The program is in Plank, a small language like Swift. Only what is listed here exists. This is a whole working app. Keep its shape and its care, and build the app they asked for:
@@@
@@EX@@
@@@
These are already there. Call them, never write them yourself and write no extern lines:
clear(rgb) fills the window. title(s, rgb) the app's name at the top, y 14 to 34. hint(s) one line naming the keys at the bottom, y 298 to 314, at most 60 letters. rect(x, y, w, h, rgb) a filled box. card(x, y, w, h, rgb) the same with round corners (w and h at least 18). disc(cx, cy, r, rgb) a filled circle. text(x, y, s, rgb) and bold(x, y, s, rgb) one line of small text, x and y its top left, a letter about 8 wide and 16 tall. middle(y, s, rgb) text centred in the window. big(cx, y, n, size, rgb) a whole number in large digits, y its top, size tall, centred on cx: for a score, a count, a time or a result. It takes all five, as in big(252, 100, score, 60, 1842206). button(x, y, w, label) a blue button 36 tall. hit(x, y, w, h) true when the last click was in that box. jtw_present() shows what was drawn. wait(ms) waits up to ms milliseconds and gives 0 when the time is up, 1 a key, 2 a click, 4 the window changed, -1 it was closed: for a game or a clock, call wait(120) and move things one step each time it gives 0. jtw_key() the key: letters, digits and Space by their ASCII number (a is 97, 0 is 48, + is 43, - is 45, Space 32, Backspace 8), Up 256, Down 257, Left 261, Right 262, Enter 258, Esc 259. letter(key) the text a key types, "" for a key that types none. jtw_x() and jtw_y() where the click was.
The language: whole numbers are int, / rounds down, % is the remainder. let never changes, var does. Every variable lives inside a function; hand it on as a parameter. A list is [1, 2, 3]: var a = [0, 0], a[0] = 5, a.append(3), a.pop(), a.remove_at(0), a.insert(0, 7), len(a), and no other methods (to look for a value, write a function like has); to empty it: while len(a) > 0 { a.pop() }. An empty list needs its type: let a: [int] = []. A function can change the items of a list it is given. A list of lists works. for i in 0..10 goes 0 to 9. for x in a. while, break, continue. if a { } else if b { } else { }, always with braces, and else on the same line as the }. let s = if a { "x" } else { "y" }. and, or, not. true, false. == != < > <= >=. += and -=. "text \(x)" puts x in text, a + b joins text, len(s) its length, s[0..3] a part of it, str(5). number(s) the whole number typed in s, 0 when there is none. random(1, 6) a whole number from 1 to 6, both included. min(a, b), max(a, b), abs(a). int(time()) whole seconds, int(time() * 10.0) tenths; never mix int and float in one sum. A function: fn name(a: int, b: str, c: [int], d: bool) -> int { return 5 }. No classes, no ?:, no ++, no semicolons, no hex numbers, no top-level variables, no comments.
Colours are one decimal number, 0xRRGGBB: white 16777215, black 1842206, grey 7237230, light grey 14803430, window 16119287, blue 25292, green 3458905, red 16726832, yellow 16763904, orange 16749824, purple 11489246, pink 16723797, brown 10649182, night 660510.
The window is always 504 wide and 328 tall, and it has four rows that never overlap: the title (y 14), the picture (y 44 to 232, centred on x 252), the buttons (y 244, all in one row, at least 12 apart), the hint (y 298). With no buttons the picture may reach y 286. Nothing is drawn over the buttons, the hint or other words, and words about what happened go at y 214. A grid fits: rows times the step is at most 188, so 3 rows step 62, 4 rows step 46. Work out where each thing starts and ends before you write it. On the light window text and digits are black; on a dark one they are white.
Draw pictures, not words: pips on a white die, a board with its pieces, a face with ears and eyes, built from discs, cards and rects. Chance comes from random, never from counting. What random picks is kept in a variable or a list made in main, not picked again in draw. A board game shows its lines, its pieces and whose turn it is. A puzzle or a game says when it is won or lost and how to go again. Everything works with keys, and with clicks where it makes sense. Use plain ASCII text. Short code, under 80 lines.`.replaceAll("@@@", "\u0060\u0060\u0060");
export const appRules = asked => RULES.replace("@@EX@@", () => EXAMPLES[kindOf(asked)].trim());

const KIT_MARK = "# kit";
const FNS = new Map(KIT.split(/^(?=(?:extern )?fn )/m).map(p => [p.match(/^(?:extern )?fn (\w+)/)?.[1], p.trimEnd() + "\n"]).filter(([n]) => n));
const SWAPS = [[/[\u2010-\u2015\u2212]/g, "-"], [/[\u2018\u2019\u201c\u201d]/g, "'"], [/\u00d7/g, "x"], [/\u2026/g, "..."], [/[\u00a0\u2009\u202f]/g, " "], [/[^\x00-\x7f]/g, ""]];

// ASCII only; no comments, semicolons, hex numbers, && || or !x; else on the line of its brace. Text in quotes is left alone.
export function plain(code) {
  for (const [a, b] of SWAPS) code = code.replace(a, b);
  const lines = code.replace(/\/\*[\s\S]*?\*\//g, "").split("\n").map(l => {
    let r = "";
    for (const [i, p] of l.split(/("(?:\\.|[^"\\])*")/).entries()) {
      if (i % 2) { r += p; continue; }
      const c = p.search(/\/\/|#/);
      r += (c < 0 ? p : p.slice(0, c)).replace(/\b0x([0-9a-f]+)\b/gi, (_, h) => String(parseInt(h, 16))).replace(/&&/g, "and").replace(/\|\|/g, "or").replace(/!(?=[\w(])/g, "not ").replace(/;[ \t]*/g, "\n");
      if (c >= 0) break;
    }
    return r.trimEnd();
  });
  return lines.join("\n").replace(/\}\s*\n\s*else\b/g, "} else");
}

export function withKit(program) {
  const code = plain(program).replace(/^extern fn .*\n?/gm, "").trim() + "\n";
  const own = new Set([...code.matchAll(/^fn (\w+)/gm)].map(m => m[1])), need = new Set(), look = [code];
  while (look.length) for (const [, n] of look.pop().matchAll(/\b(\w+)\(/g))
    if (FNS.has(n) && !own.has(n) && !need.has(n)) { need.add(n); if (!FNS.get(n).startsWith("extern")) look.push(FNS.get(n)); }
  return code + KIT_MARK + "\n" + [...FNS].filter(([n]) => need.has(n)).map(([, f]) => f).join("");
}
// An earlier answer as the model wrote it, for the turn that fixes it: the Pi sends back the whole program, kit and all.
export const withoutKit = t => { const at = t.indexOf("\n" + KIT_MARK + "\n"); return at < 0 ? t : t.slice(0, at) + "\n```" + (t.slice(at).split("\n```")[1] ?? ""); };
