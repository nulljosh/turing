"""Open-ended work for her own model, in the real `samantha code` engine, on a throwaway GitHub runner only.

    python3 impress.py NAME OUT    # server on 127.0.0.1:8000

Each job is a request and then up to TURNS more of the same person saying what is still wrong, worked out from what the
program really does and never from reading her code. The transcript and the finished folder are kept."""
import json
import os
import subprocess
import sys
import time

if not os.environ.get("CI"):
    sys.exit("only on a throwaway runner: this runs code a model wrote")
sys.path.insert(0, os.path.join(os.environ["GITHUB_WORKSPACE"], "app"))
import code_cli  # noqa: E402

TURNS = 5
# name: (request, the command that must work, what its output or file must show)
JOBS = {
    "language": ("Impress me. Invent your own tiny programming language: variables, arithmetic, if, while, functions and print. Write its interpreter in "
                 "Python in lang.py, run as `python3 lang.py FILE`. Then write a program in your language, demo.my, that prints the first 15 Fibonacci numbers. Run it.",
                 ["python3", "lang.py", "demo.my"], lambda out, d: all(str(n) in out.split() for n in (13, 21, 34, 55, 89, 144, 233, 377))),
    "shader": ("Write shader.py: a small software shader. A function shade(x, y) returns a colour for each pixel of a 160 by 100 picture, with a lit sphere on "
               "a checkered floor, and the program writes out.ppm (P3 or P6). Standard library only. Run it.",
               ["python3", "shader.py"], lambda out, d: picture(os.path.join(d, "out.ppm"))),
    "c": ("Write life.c, Conway's Game of Life on a wrapping 20 by 10 board that starts with one glider at the top left, and prints the board after 40 "
          "generations with # for alive and . for dead. Compile it with `gcc -O2 -o life life.c` and run it.",
          ["sh", "-c", "gcc -O2 -o life life.c && ./life"], lambda out, d: out.count("#") == 5),
    "go": ("Write main.go: a worker pool with 8 goroutines that counts the primes below 200000 in chunks, adds the counts up safely, and prints only the total. "
           "Run it with `go run main.go`.", ["go", "run", "main.go"], lambda out, d: out.split() == ["17984"]),
    "rust": ("Write main.rs: a calculator with its own tokenizer and recursive descent parser, for + - * / ( ) and unary minus on floating point numbers. "
             "It evaluates its first command line argument and prints the number. No crates. Compile with `rustc main.rs` and run `./main '2*(3+4)-10/4'`.",
             ["sh", "-c", "rustc main.rs && ./main '2*(3+4)-10/4' && ./main '-(1-3)*2.5'"], lambda out, d: nums(out)[-2:] == [11.5, 5.0]),
    "js": ("Write json.mjs, exporting parse(text): a JSON parser written from scratch, without JSON.parse or eval, that throws on bad input. Handle escapes "
           "such as \\n and \\u00e9, nesting, and numbers with exponents. Write test.mjs that checks it, and run `node test.mjs`.",
           ["node", "--input-type=module", "-e", "import {parse} from './json.mjs'; const t='{\"a\":[1,-2.5e3,true,null,{\"b\":\"x\\\\n\\\\u00e9\"}]}'; "
            "let bad=0; for (const b of ['[1,]','{a:1}','','[1] 2']) { try { parse(b) } catch { bad++ } } "
            "console.log(JSON.stringify(parse(t))===JSON.stringify(JSON.parse(t)) ? 'same' : 'different', bad)"], lambda out, d: out.split() == ["same", "4"]),
    "database": ("Write db.py: a key-value store on disk that survives a crash. `python3 db.py set K V`, `get K`, `del K`, `list`. Append every change to a log "
                 "file with a checksum, rebuild from it at the start, and ignore a torn last line. Write test_db.py with unittest and run the tests.",
                 ["sh", "-c", "python3 db.py set a 1 && python3 db.py set b 2 && python3 db.py set a 3 && python3 db.py del b && python3 db.py get a && python3 -m unittest 2>&1 | tail -1"],
                 lambda out, d: "3" in out and out.strip().endswith("OK")),
    "agent": ("This shop app has bugs. Find out what is wrong by running the tests, fix every bug without changing the tests, then write NOTES.md that says in "
              "one line each what you fixed.", ["python3", "-m", "unittest"], lambda out, d: os.path.exists(os.path.join(d, "NOTES.md"))),
}
SHOP = {
    "cart.py": "from money import total\n\n\nclass Cart:\n    def __init__(self, items=[]):\n        self.items = items\n\n    def add(self, name, price, count=1):\n        self.items.append((name, price, count))\n\n    def price(self, code=None):\n        return total(self.items, code)\n",
    "money.py": "CODES = {'TEN': 10, 'HALF': 50}\n\n\ndef total(items, code=None):\n    cents = sum(price for _, price, count in items)\n    if code in CODES:\n        cents = cents - cents * CODES[code] / 10\n    return round(cents)\n\n\ndef show(cents):\n    return f'${cents // 100}.{cents % 100}'\n",
    "test_shop.py": "import unittest\nfrom cart import Cart\nfrom money import show\n\n\nclass Shop(unittest.TestCase):\n    def test_counts(self):\n        c = Cart()\n        c.add('pen', 150, 3)\n        self.assertEqual(c.price(), 450)\n\n    def test_new_cart_is_empty(self):\n        self.assertEqual(Cart().price(), 0)\n\n    def test_codes(self):\n        c = Cart()\n        c.add('book', 1000)\n        self.assertEqual(c.price('TEN'), 900)\n        self.assertEqual(c.price('HALF'), 500)\n        self.assertEqual(c.price('NOPE'), 1000)\n\n    def test_show(self):\n        self.assertEqual(show(1205), '$12.05')\n        self.assertEqual(show(99), '$0.99')\n",
}


def nums(out):
    """Every number in a text."""
    found = []
    for word in out.split():
        try:
            found.append(float(word))
        except ValueError:
            pass
    return found


def picture(path):
    """Whether a PPM is a real picture: the right size, with many colours."""
    try:
        data = open(path, "rb").read()
    except OSError:
        return False
    head = data[:60].split()
    if head[:3] not in ([b"P3", b"160", b"100"], [b"P6", b"160", b"100"]):
        return False
    pixels = data.split()[4:] if head[0] == b"P3" else data[-48000:]
    return len(pixels) == 48000 and len({tuple(pixels[i:i + 3]) for i in range(0, 48000, 3)}) > 30


def main(name, out):
    """One job, start to finish."""
    ask, command, good = JOBS[name]
    root = os.path.join(os.path.expanduser("~"), "job-" + name)
    os.makedirs(root)
    os.makedirs(out, exist_ok=True)
    for path, text in (SHOP if name == "agent" else {}).items():
        with open(os.path.join(root, path), "w") as f:
            f.write(text)
    log = open(os.path.join(out, name + ".log"), "w")

    def say(text):
        """Kept, and shown in the job's log."""
        print(text, file=log, flush=True)
        print(text, flush=True)
    session = code_cli.Session(root, confirm=lambda q: say("YES TO: " + q) or True, say=say)
    began, passed, turn = time.time(), False, 0
    for turn in range(1, TURNS + 1):
        say(f"\n===== turn {turn}, {time.time() - began:.0f}s\n> {ask}\n")
        try:
            say("\nSHE SAYS: " + str(session.ask(ask)))
        except Exception as e:  # what is being looked for
            say(f"SHE CRASHED: {type(e).__name__}: {e}")
        try:
            p = subprocess.run(command, cwd=root, capture_output=True, text=True, errors="replace", timeout=120)
            shown, code = (p.stdout + p.stderr)[-1500:], p.returncode
        except (OSError, subprocess.TimeoutExpired) as e:
            shown, code = str(e)[:300], 1
        passed = code == 0 and good(shown, root)
        say(f"\nCHECK {'passed' if passed else 'failed'} (exit {code}):\n{shown}")
        if passed:
            break
        ask = f"I ran it (`{' '.join(command)[:200]}`) and got exit {code}:\n{shown[-700:]}\nThat is not right yet. Fix it, and run it again." if shown.strip() else \
              "I ran it and it printed nothing useful. Fix it, and run it again."
    say(f"\nIMPRESS {name} {'pass' if passed else 'fail'} turns={turn} minutes={(time.time() - began) / 60:.1f}")
    with open(os.path.join(out, name + ".json"), "w") as f:
        json.dump({"name": name, "pass": passed, "turns": turn, "minutes": round((time.time() - began) / 60, 1)}, f)
    subprocess.run(["cp", "-r", root, os.path.join(out, "files-" + name)])


if __name__ == "__main__":
    main(*sys.argv[1:3])
