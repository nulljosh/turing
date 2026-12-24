"""What a model has to know to write Plank, Joshua's own language (github.com/nulljosh/plank), which no base model has seen.

The words are the compiler's own, from `plank write` (compiler/write.pk) at 70.0.0, without the raw memory, network and
shell functions. `about(text)` says whether a request is about Plank, so the card is only read when it is needed.

    python3 app/plank_card.py    # self-check
"""
import re

CARD = r"""Plank is a small compiled language with static types that reads like Swift. Its files end in .pk; `plank run a.pk` runs one.

What Plank looks like:
```
fn busiest(words: [str], least: int) -> [(str, int)] {
  let counts: [str: int] = [:]          # let: the name stays, but a list or dict can still change inside
  var longest = 0                       # var: the name can be given a new value
  for w in words {
    if w == "" or w in ["a", "the"] {  # and, or, not, in
      continue
    }
    counts[w] = counts.get(w, 0) + 1
    longest = max(longest, len(w))
  }
  for i in 0..len(words) { }            # 0..n stops before n; for i, w in words gives both
  let first = words.first() ?? "none"   # str? may be nil; ?? gives a default, ! insists
  if let at = first.find("x") {
    print("x at \(at) in \(first[..at])")  # \( ) puts a value in a string; s[a..b], s[-1]
  }
  let pairs = counts.items().filter(fn(p) => p.1 >= least)
  return pairs.sorted(by: fn(a, b) => a.1 > b.1)
}
```

Rules that catch people out:
- Braces always, even for one line. No semicolons, no ternary: let x = if a { 1 } else { 2 }
- int / int drops the remainder. int and float do not mix: float(n) * 1.5, and int(x) drops the fraction. str(x) makes text.
- xs + ys makes a new list of both; append adds to one. No list comprehensions: use map and filter. An empty list needs its type: let xs: [int] = []
- Strings use double quotes only, with \n, \t, \" and \\ as escapes. A one-letter string is a character.
- throw "why" stops with an error, and try { } catch err { } handles one. match x { 1 { } else { } } needs an else unless x is an enum.
- There are no methods except the ones listed here. Comments start with #. A program starts at fn main() { }.
- A whole program that reads its input: input() is the next line, read_stdin() is all of it.
```
fn main() {
  let n = int(input())
  let xs = input().split().map(fn(w) => int(w))
  var total = 0
  for i in 0..n {
    total += xs[i]
  }
  print(total)
}
```

Built in:
  Channel<T>(room = no limit)  Carries values between tasks: send(x), receive() or for x in channel, and close().
  abs(x)  The size of an int or float.
  append_file(path, text) -> bool  Adds to the end of a file, creating it if needed.
  args() -> [str]  The command-line arguments after the program.
  assert(cond, message = "")  Stops the program, or lands in the nearest catch, when cond is false.
  bit_and(a, b)  The bits that are 1 in both. Both ints have the same type.
  bit_not(a)  Every bit the other way.
  bit_or(a, b)  The bits that are 1 in either.
  bit_xor(a, b)  The bits that are 1 in only one of the two.
  ceil(x: float) -> float  Rounds up.
  char(n: int) -> str  A character by its Unicode number: char(0x2014) is a long dash.
  code(s: str) -> int  The Unicode number of the first character, 0 for an empty string.
  fixed(x: float, digits: int) -> str  A float as text with that many digits after the point.
  float(x) -> float  An int as a float, or text like "2.5" read as a number.
  floor(x: float) -> float  Rounds down.
  input(prompt = "") -> str  Prints the prompt, reads one line, drops the newline. Empty at end of input.
  int(x) -> int  A float truncated, a bool as 0 or 1, or text like "42" read as a number; bad text stops the program.
  json_parse(text) -> Json  Text to a Json value, or a throw naming what was wrong.
  len(x) -> int  Items in a list, dict or set, or characters in a string.
  max(a, b)  The larger of two ints or two floats.
  min(a, b)  The smaller of two ints or two floats.
  pow(x: float, y: float) -> float  x to the power y.
  print(a, b, ...)  Prints its arguments separated by spaces, then a newline. print() is a blank line.
  random(lo, hi) -> int, random() -> float  An int from lo to hi inclusive, or a float from 0 up to 1.
  read_file(path) -> str?  The whole file, or nil if it cannot be read.
  read_stdin() -> str  Everything on standard input.
  round(x: float) -> float  Rounds to the nearest whole number.
  sqrt(x: float) -> float  Square root.
  str(x) -> str  Any value as text, the way print shows it.
  time() -> float  Seconds since 1970, with fractions.
  write_file(path, text) -> bool  Writes the file; true when it worked.
  zip(xs, ys) -> [(X, Y)]  Pairs two lists as far as the shorter one goes.
On a string:
  .split(by = whitespace) -> [str]  The pieces between each `by`, or between runs of whitespace.
  .trim() -> str  Without the whitespace at both ends.
  .upper() -> str  ASCII letters in capitals.
  .lower() -> str  ASCII letters in lower case.
  .replace(old, new) -> str  Every `old` as `new`.
  .find(text) -> int?  Where it first is, or nil.
  .starts_with(text) -> bool  Whether it begins with that.
  .ends_with(text) -> bool  Whether it ends with that.
  .chars() -> [str]  One string for each character.
  .matches(pattern) -> bool  Whether a regular expression is found in it.
  .find_all(pattern) -> [str]  Everything a regular expression finds.
  .captures(pattern) -> [str]?  The first match, then each ( ) in it, or nil.
  .replace_all(pattern, with) -> str  Everything a regular expression finds, replaced.
On a list:
  .append(x)  Adds x at the end.
  .pop() -> T  Takes the last item off and returns it.
  .map(fn(x) => ...) -> [U]  A new list with each item changed.
  .filter(fn(x) => ...) -> [T]  A new list of the items that pass.
  .reduce(start, fn(sum, x) => ...)  One value made from all of them.
  .sort(by: fn(a, b) => ...)  Sorts this list.
  .sorted(by: fn(a, b) => ...) -> [T]  A sorted copy.
  .first() -> T?  The first item, or nil.
  .last() -> T?  The last item, or nil.
  .index_of(x) -> int?  Where x first is, or nil.
  .insert(i, x)  Puts x before item i.
  .remove_at(i) -> T  Takes item i out and returns it.
  .reverse()  Turns this list around.
  .reversed() -> [T]  A copy, back to front.
  .min() -> T?  The smallest, or nil when empty.
  .max() -> T?  The largest, or nil when empty.
  .join(between) -> str  A list of strings as one.
  .enumerate() -> [(int, T)]  Each item with its number.
On a dict:
  .keys() -> [K]  The keys, in the order they went in.
  .values() -> [V]  The values, in the same order.
  .get(key, default) -> V  The value, or the default when the key is missing. Without a default, a V?.
  .items() -> [(K, V)]  Each key with its value.
  .remove(key)  Takes the key out.
Set<T>, from Set<T>() or set_of(list), has add, remove, has, size, items, union, intersect and minus."""


def about(text):
    """Whether a request or a file list is about Plank: the word next to code, or a .pk file. A wooden plank is not."""
    return bool(re.search(r"\.pk\b|\b(?:in|using|use|with|write|run|some|a) plank\b(?! of)|\bplank (?:code|program|function|script|app|file|language|test)s?\b", text, re.I))


if __name__ == "__main__":
    for yes in ("write fizzbuzz in Plank", "fix main.pk", "a plank program that sorts", "write a Plank function"):
        assert about(yes), yes
    for no in ("how long should I hold a pose", "a plank of wood", "write it in python", "planks are heavy"):
        assert not about(no), no
    assert "fn main" in CARD and len(CARD) < 9000, len(CARD)
    print("plank_card ok")
