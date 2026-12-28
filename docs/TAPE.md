# Tape

Turing's own small language. Its compiler is written in Tape, and the only part that is not is the machine it runs on: a
stack machine with one long tape of numbers for memory, 34 instructions and a picture 64 cells square.

No page loads it and Samantha has no tool for it yet.

## A program

```
# the sum of the first ten numbers
var total = 0

fn add(n) {
  total = total + n
}

fn main() {
  var i = 1
  while i <= 10 {
    add(i)
    i = i + 1
  }
  putn(total)
  puts("\n")
}
```

A file holds global variables and functions, and runs `main`, which takes nothing.

- **Numbers** are whole, 32 bits, and wrap around. A number written out goes up to 999,999,999. `'a'` is the number of a
  letter, and `"text"` is the cell where the text starts on the tape, ended by a 0.
- **Variables:** `var x` or `var x = value`. One made inside braces is gone when they close. A global starts as a plain
  number.
- **Cells:** `a[i]` is the cell `i` places along from `a`. `alloc(n)` gives `n` fresh cells.
- **Statements:** assignment, `if` / `else if` / `else`, `while`, `break`, `continue`, `return`, a call.
- **Operators,** tightest first: `-x`, then `* / %`, then `+ -`, then one comparison (`== != < <= > >=`, which do not
  chain), then `not`, `and`, `or`. `and` and `or` stop as soon as the answer is known and give 0 or 1.
- **Lines:** no semicolons. The `(` of a call and the `[` of a cell sit on the same line as their name, and so does the
  value after `return`. `#` starts a comment.

## Built in

| Call | What it does |
|---|---|
| `getc()` | the next byte of what the program was given, or -1 at the end |
| `putc(c)` | writes one byte |
| `putn(n)` | writes a number |
| `puts(s)` | writes the text starting at cell `s` |
| `plot(x, y, colour)` | colours one cell of the picture; outside it, nothing happens |
| `alloc(n)` | `n` fresh cells |
| `exit(n)` | stops; the number is dropped |

A program cannot touch a file or the network, and cannot run forever: 20 million steps, 20,000 calls deep, 1 MiB of
output and a tape of 1,048,576 cells.

## The files

| File | What it is |
|---|---|
| `app/tape_vm.py` | the machine |
| `web/tape_vm.js` | the same machine in JavaScript |
| `web/tape/compiler.tape` | the compiler, written in Tape |
| `web/tape/compiler.bin` | that compiler, compiled |
| `scripts/tape_boot.py` | the same compiler in Python, used once to get the Tape one going |
| `web/tape/*.tape` | examples: a cellular automaton, the Mandelbrot set, a prime sieve |

## The proof

`python3 scripts/tape_boot.py` compiles the compiler with Python, then with the result, then with that result. The last two
must be the same bytes: fed its own source, it writes itself. `--check` also fails if `compiler.bin` is not what the source
builds. `tests/test_tape_vm.py` puts the same programs and mistakes to both compilers, and `tests/test_tape.mjs` runs both
machines on the same programs and compares what they write, paint, say and count.
