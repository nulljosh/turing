"""Practice with languages nobody has seen: each task makes up a small one, and she writes its interpreter or a program in it.

Contest problems run out and may have been seen by the base; these are made here from a seed, never twice the same, and get
harder by level: 1 sums and printing, 2 loops and choices, 3 functions, 4 lists, 5 longer programs with every odd rule on.
tongue_run is the judge: it runs a program in any of these languages itself, so no code of hers runs to grade one of hers
written in it (her interpreters are Python and run like any contest answer, in practice.py). No model wrote the answers.

    python3 training/tongue_rows.py --check
    python3 training/tongue_rows.py --show SEED LEVEL
"""
import random
import sys

TONGUE_TOP, TONGUE_STEPS, TONGUE_BIG = 5, 100_000, 10 ** 40
TONGUE_WORDS = {  # what each statement may be called; half the languages use invented words instead
    "set": ("let", "put", "keep"), "out": ("show", "say", "tell"), "read": ("ask", "take", "hear"), "loop": ("while", "during", "as"),
    "when": ("if", "when", "should"), "other": ("else", "otherwise", "instead"), "end": ("end", "done", "stop"),
    "func": ("to", "define", "task"), "give": ("give", "return", "answer"), "call": ("call", "do", "use"), "push": ("add", "append", "join")}
TONGUE_OPS = {"add": ("+", "plus", "&"), "sub": ("-", "minus", "~"), "mul": ("*", "times", "by"), "div": ("/", "over", "|"),
              "mod": ("%", "left", "^"), "less": ("<", "under", "?"), "same": ("=", "is", "==")}
TONGUE_FROM = {"loop": 2, "when": 2, "other": 2, "end": 2, "func": 3, "give": 3, "call": 3, "push": 4}  # the level a statement comes in at


class TongueStop(Exception):
    """A program that ends early by the language's own rule, or that is no program at all."""


def tongue_make(rng, level):
    """A new language as a plain dict: its words, signs, the order of a sum, and its odd rules."""
    used, words = set(), {}
    invented = rng.random() < 0.5
    for part in list(TONGUE_WORDS) + list(TONGUE_OPS):
        while True:
            if part in TONGUE_WORDS and invented:
                word = "".join(rng.choice("bdfgklmnprstvz") + rng.choice("aeiou") for _ in range(2)) + rng.choice(("", "k", "n", "sh"))
            else:
                word = rng.choice(TONGUE_WORDS.get(part) or TONGUE_OPS[part])
            if word not in used:
                break
        used.add(word)
        words[part] = word
    odd = level > 1
    return {"level": level, "words": words, "order": rng.choice(("prefix", "postfix", "left")), "note": rng.choice(("#", "//", ";")),
            "strict": odd and rng.random() < 0.5, "first": rng.choice((0, 1)), "wrap": rng.choice((None, 97, 256, 1000)) if level > 2 else None}


def tongue_blocks(tongue, text):
    """The program as nested statements (kind, line number, words, body, other body). TongueStop when a block is left open."""
    kinds = {w: k for k, w in tongue["words"].items() if k in TONGUE_WORDS and TONGUE_FROM.get(k, 1) <= tongue["level"]}
    root = []
    stack = [("top", root)]
    for number, line in enumerate(text.split("\n"), 1):
        words = line.split(tongue["note"])[0].split() if tongue["note"] in line else line.split()
        if not words:
            continue
        kind = kinds.get(words[0])
        if kind is None:
            raise TongueStop("no such statement")
        if kind == "end":
            if len(stack) < 2:
                raise TongueStop("nothing to end")
            stack.pop()
        elif kind == "other":
            if stack[-1][0] != "when":
                raise TongueStop("nothing to turn from")
            branch = stack.pop()[2]
            stack.append(("other", branch[4]))
        else:
            made = (kind, number, words[1:], [], [])
            stack[-1][1].append(made)
            if kind in ("loop", "when", "func"):
                stack.append((kind, made[3], made))
    if len(stack) > 1:
        raise TongueStop("a block is left open")
    return root


def tongue_run(tongue, text, given=()):
    """What a program prints, a list of lines, or None when it is not a program in this language or never ends."""
    ops = {tongue["words"][k]: k for k in TONGUE_OPS}
    wrap, given, printed, funcs, left = tongue["wrap"], list(given), [], {}, [TONGUE_STEPS]

    def halt(number):
        """The strict languages' one way to fail: say where, and end."""
        printed.append(f"stopped at line {number}")
        raise StopIteration

    def atom(word, here, number):
        """A number, a name, or a place in a list."""
        if word.lstrip("-").isdigit() and word.count("-") <= 1:
            return int(word)
        name, dot, at = word.partition(".")
        if dot and tongue["level"] >= 4:
            items = here.get(name, [])
            if not isinstance(items, list):
                raise TongueStop("not a list")
            if at == "size":
                return len(items)
            at = atom(at, here, number) - tongue["first"]
            if 0 <= at < len(items):
                return items[at]
            return halt(number) if tongue["strict"] else 0
        if not word.isidentifier() or isinstance(here.get(word), list):
            raise TongueStop("not a value")
        if word not in here and tongue["strict"]:
            halt(number)
        return here.get(word, 0)

    def work(op, a, b, number):
        """One sum."""
        if op in ("div", "mod") and b == 0:
            return halt(number) if tongue["strict"] else 0
        got = {"add": lambda: a + b, "sub": lambda: a - b, "mul": lambda: a * b, "div": lambda: a // b, "mod": lambda: a % b,
               "less": lambda: int(a < b), "same": lambda: int(a == b)}[op]()
        if abs(got) > TONGUE_BIG:
            raise TongueStop("too big")
        return got % wrap if wrap else got

    def value(words, here, number):
        """A whole sum, in this language's order."""
        try:
            if tongue["order"] == "left":
                got = atom(words[0], here, number)
                if len(words) % 2 == 0:
                    raise TongueStop("half a sum")
                for at in range(1, len(words), 2):
                    got = work(ops[words[at]], got, atom(words[at + 1], here, number), number)
                return got
            stack = []
            back = tongue["order"] == "prefix"  # a prefix sum is a postfix one read from its end
            for word in reversed(words) if back else words:
                if word in ops:
                    a, b = stack.pop(), stack.pop()
                    stack.append(work(ops[word], *((a, b) if back else (b, a)), number))
                else:
                    stack.append(atom(word, here, number))
            if len(stack) != 1:
                raise TongueStop("not one sum")
            return stack[0]
        except (KeyError, IndexError):
            raise TongueStop("not a sum") from None

    def do(body, here, depth):
        """Run statements; what a `give` gave, or None."""
        for kind, number, words, inner, other in body:
            left[0] -= 1
            if left[0] < 0 or depth > 60:
                raise TongueStop("never ends")
            if kind in ("set", "read", "call", "push") and not (words and words[0].isidentifier()):
                raise TongueStop("no name")
            if kind == "set":
                here[words[0]] = value(words[1:], here, number)
            elif kind == "out":
                printed.append(str(value(words, here, number)))
            elif kind == "read":
                here[words[0]] = given.pop(0) if given else 0
            elif kind == "push":
                got = value(words[1:], here, number)
                if not isinstance(here.setdefault(words[0], []), list):
                    raise TongueStop("not a list")
                here[words[0]].append(got)
            elif kind == "func":
                if not words or depth:
                    raise TongueStop("a function inside another")
                funcs[words[0]] = (words[1:], inner)
            elif kind == "call":
                if len(words) < 2 or words[1] not in funcs or len(words) - 2 != len(funcs[words[1]][0]):
                    raise TongueStop("no such function")
                names, steps = funcs[words[1]]
                got = do(steps, dict(zip(names, [atom(w, here, number) for w in words[2:]])), depth + 1)
                here[words[0]] = got or 0
            elif kind == "give":
                if not depth:
                    raise TongueStop("nothing to give to")
                return value(words, here, number)
            elif kind == "when":
                got = do(inner if value(words, here, number) else other, here, depth)
                if got is not None:
                    return got
            elif kind == "loop":
                while value(words, here, number):
                    left[0] -= 1
                    if left[0] < 0:
                        raise TongueStop("never ends")
                    got = do(inner, here, depth)
                    if got is not None:
                        return got
        return None

    try:
        do(tongue_blocks(tongue, text), {}, 0)
    except StopIteration:
        pass
    except (TongueStop, RecursionError):
        return None
    return printed


def tongue_sum(tongue, chain):
    """[a, "add", b, "mul", c], meaning (a + b) * c, written in this language's order."""
    signs = tongue["words"]
    out = [str(chain[0])]
    for at in range(1, len(chain), 2):
        op, b = signs[chain[at]], str(chain[at + 1])
        out = {"left": out + [op, b], "prefix": [op] + out + [b], "postfix": out + [b, op]}[tongue["order"]]
    return " ".join(out)


def tongue_program(tongue, rng):
    """A random program in it that ends: sums, then loops, choices, functions and lists as the level allows."""
    w, level, lines, names = tongue["words"], tongue["level"], [], ["a"]

    def chain(pool, n=None):
        """A random sum over these names."""
        out = [rng.choice(pool)]
        for _ in range(rng.randint(1, 2 + level // 3) if n is None else n):
            out += [rng.choice(("add", "add", "sub", "mul", "div", "mod", "less", "same")), rng.choice(pool + [rng.randint(0, 12)])]
        return tongue_sum(tongue, out)

    def line(depth, kind, rest=""):
        """One statement."""
        lines.append("  " * depth + f"{w[kind]} {rest}".rstrip())

    def some(depth, n):
        """n random statements."""
        for _ in range(n):
            pick = rng.random()
            if level > 1 and depth < 2 and pick < 0.25:
                line(depth, "when", chain(names, 1))
                some(depth + 1, rng.randint(1, 2))
                if rng.random() < 0.6:
                    line(depth, "other")
                    some(depth + 1, 1)
                line(depth, "end")
            elif level > 1 and depth < 2 and pick < 0.45:
                count = f"i{depth}"
                line(depth, "set", f"{count} {rng.randint(2, 5)}")
                line(depth, "loop", tongue_sum(tongue, [0, "less", count]))
                names.append(count)
                some(depth + 1, rng.randint(1, 2))
                names.remove(count)
                line(depth + 1, "set", f"{count} " + tongue_sum(tongue, [count, "sub", 1]))
                line(depth, "end")
            elif level > 2 and pick < 0.6:
                name = rng.choice("abcde")
                line(depth, "call", f"{name} {rng.choice(('f', 'g'))} {rng.choice(names)}")
                names.append(name)
            elif level > 3 and pick < 0.72:
                line(depth, "push", f"list {chain(names, 1)}")
                line(depth, "out", rng.choice(("list.size", f"list.{rng.randint(0, 3)}")))
            elif pick < 0.8:
                name = rng.choice("abcde")
                line(depth, "set", f"{name} {chain(names)}")
                names.append(name)
            else:
                line(depth, "out", chain(names))

    if level > 2:
        line(0, "func", "f n")
        line(1, "give", tongue_sum(tongue, ["n", rng.choice(("mul", "add")), rng.randint(2, 9), "sub", rng.randint(0, 5)]))
        line(0, "end")
        line(0, "func", "g n")  # calls itself: the sum of n, n-1 and so on
        line(1, "when", tongue_sum(tongue, ["n", "less", 1]))
        line(2, "give", str(rng.randint(0, 3)))
        line(1, "end")
        line(1, "set", "m " + tongue_sum(tongue, ["n", "sub", 1]))
        line(1, "call", "m g m")
        line(1, "give", tongue_sum(tongue, ["n", "add", "m"]))
        line(0, "end")
    line(0, "read", "a")
    some(0, 3 + level)
    if tongue["strict"] and rng.random() < 0.4:
        line(0, "out", rng.choice(("zz", tongue_sum(tongue, ["a", "div", 0]))))
    line(0, "out", chain(names))
    return "\n".join(lines)


def tongue_card(tongue):
    """The language explained, a rule a line."""
    w, level = tongue["words"], tongue["level"]
    order = {"left": f"A sum is read from left to right and no sign goes first: `2 {w['add']} 3 {w['mul']} 4` is 20. There are no brackets.",
             "prefix": f"In a sum the sign comes before its two values: `{w['mul']} {w['add']} 2 3 4` is (2 plus 3) times 4, so 20.",
             "postfix": f"In a sum the sign comes after its two values: `2 3 {w['add']} 4 {w['mul']}` is (2 plus 3) times 4, so 20."}[tongue["order"]]
    rules = [f"One statement a line, words apart by spaces. Leading spaces mean nothing. Everything from `{tongue['note']}` to the end of a line is a note.",
             "Every value is a whole number. Names are letters and digits and start with a letter.",
             f"Signs: `{w['add']}` adds, `{w['sub']}` takes away, `{w['mul']}` multiplies, `{w['div']}` divides and rounds down, `{w['mod']}` is what is left after that division "
             f"(as Python's // and %), `{w['less']}` gives 1 when the first is smaller and 0 otherwise, `{w['same']}` gives 1 when both are equal and 0 otherwise.",
             order, f"`{w['set']} NAME SUM` works out the sum and keeps it under the name.", f"`{w['out']} SUM` prints the sum on a line of its own.",
             f"`{w['read']} NAME` keeps the next number of the input, or 0 when there is none left."]
    if level > 1:
        rules += [f"`{w['loop']} SUM` runs the lines down to its `{w['end']}` again and again while the sum is not 0, working it out before each round.",
                  f"`{w['when']} SUM` runs the lines below it when the sum is not 0. It ends at its `{w['end']}`, and may have one `{w['other']}` line before that: the lines after it run when the sum is 0."]
    if level > 2:
        rules += [f"`{w['func']} NAME A B` starts a function with any number of names for what it is handed, down to its `{w['end']}`. It sees only its own names, and may call itself. Functions are never inside another.",
                  f"`{w['give']} SUM` leaves the function with that value. One that ends without it gives 0.",
                  f"`{w['call']} NAME FUNCTION V W` calls the function with values (numbers or names, never sums) and keeps what it gives under the name."]
    if level > 3:
        rules += [f"`{w['push']} LIST SUM` puts a value at the end of a list, which starts empty. In a sum, `LIST.size` is how many it holds and `LIST.AT` is the one at that place, "
                  f"where AT is a number or a name and the first place is {tongue['first']}."]
    if tongue["wrap"]:
        rules += [f"The result of every sign is brought into 0 to {tongue['wrap'] - 1} by taking what is left after dividing by {tongue['wrap']}. Numbers as written or read are left alone."]
    bad = "a name that was never set, dividing by 0" + (", a place outside a list" if level > 3 else "")
    rules += [f"These end the program at once, printing `stopped at line N` with the line's number counted from 1: {bad}." if tongue["strict"]
              else f"These all give 0: {bad}."]
    return "\n".join("- " + r for r in rules)


TONGUE_GOALS = (  # (level it needs, what is asked, the answer for its input, a maker of inputs)
    (1, "Read two numbers, then print their sum, and on the next line twice the first minus the second.", lambda g: [g[0] + g[1], 2 * g[0] - g[1]], lambda r: [r.randint(0, 99), r.randint(0, 99)]),
    (1, "Read three numbers and print the first times the second, plus the third.", lambda g: [g[0] * g[1] + g[2]], lambda r: [r.randint(0, 30) for _ in range(3)]),
    (2, "Read n and print the sum of every whole number from 1 to n.", lambda g: [g[0] * (g[0] + 1) // 2], lambda r: [r.randint(0, 60)]),
    (2, "Read two numbers above 0 and print the largest number that divides both.", lambda g: [__import__("math").gcd(*g)], lambda r: [r.randint(1, 90), r.randint(1, 90)]),
    (2, "Read a number n above 0. While it is not 1, print it and then halve it if it is even, or triple it and add 1 if it is odd. Print the 1 at the end too.",
     lambda g: tongue_hail(g[0]), lambda r: [r.randint(1, 30)]),
    (2, "Read n and print every prime number from 2 to n, one a line, or 0 if there is none.",
     lambda g: [p for p in range(2, g[0] + 1) if all(p % d for d in range(2, p))] or [0], lambda r: [r.randint(0, 40)]),
    (3, "Read n and print the Fibonacci number at place n, where place 0 is 0 and place 1 is 1. Use a function.", lambda g: [tongue_fib(g[0])], lambda r: [r.randint(0, 11)]),
    (3, "Read a base and a power of at least 0, and print the base raised to the power. Use a function.", lambda g: [g[0] ** g[1]], lambda r: [r.randint(0, 9), r.randint(0, 9)]),
    (4, "Read n, then n numbers, and print those numbers from the last to the first, one a line.", lambda g: g[:0:-1], lambda r: (lambda n: [n] + [r.randint(0, 99) for _ in range(n)])(r.randint(1, 7))),
    (4, "Read n, then n numbers, and print them from the smallest to the largest, one a line.", lambda g: sorted(g[1:]), lambda r: (lambda n: [n] + [r.randint(0, 99) for _ in range(n)])(r.randint(1, 7))),
)


def tongue_fib(n):
    """The number at place n."""
    a, b = 0, 1
    for _ in range(n):
        a, b = b, a + b
    return a


def tongue_hail(n):
    """n, then half of it or three times and one, down to 1."""
    out = [n]
    while n != 1:
        n = n // 2 if n % 2 == 0 else 3 * n + 1
        out.append(n)
    return out


def tongue_cases(tongue, rng, n):
    """n programs with an input and what they print, all of it worked out here. Different outputs, so a constant never passes."""
    cases, tried = [], 0
    while len(cases) < n:
        tried += 1
        text, given = tongue_program(tongue, rng), [rng.randint(0, 20)]
        out = tongue_run(tongue, text, given)
        if out and len(out) <= 60 and all(len(x) < 40 for x in out) and "\n".join(out) not in {c[1] for c in cases}:
            cases.append([text + "\n---\n" + "\n".join(map(str, given)) + "\n", "\n".join(out)])
        elif tried > 400:
            raise ValueError("this language makes no programs that end")
    return cases


def tongue_task(seed, level):
    """One made-up language and one job in it: two in three write its interpreter in Python, the rest a program."""
    rng = random.Random(f"tongue {seed} {level}")
    level = max(1, min(TONGUE_TOP, level))
    tongue = tongue_make(rng, level)
    if rng.random() < 1 / 3:
        need, goal, answer, inputs = rng.choice([g for g in TONGUE_GOALS if max(1, min(level, 4) - 1) <= g[0] <= level])
        tongue["wrap"] = None  # the goals are plain arithmetic
        cases = []
        for _ in range(8):
            given = inputs(rng)
            cases.append([given, "\n".join(map(str, answer(given)))])
        text = (f"Here is a small programming language.\n\n{tongue_card(tongue)}\n\nWrite a program in it: {goal[0].lower() + goal[1:]}\n\n"
                "Answer with the whole program in one code block.")
        return {"id": f"tongue/{seed}/{level}", "kind": "tongue", "task": text, "tongue": tongue, "cases": cases}
    cases = tongue_cases(tongue, rng, 9)
    shown, wanted = min(cases, key=lambda c: len(c[0]))
    cases.remove([shown, wanted])
    text = (f"Here is a small programming language.\n\n{tongue_card(tongue)}\n\nWrite its interpreter as a Python program. It reads from standard input: the program, a line that is only `---`, "
            f"then the input numbers, one a line. It prints what the program prints.\n\nThis input:\n\n```\n{shown.rstrip()}\n```\n\nprints:\n\n```\n{wanted}\n```\n\n"
            "Answer with the whole Python program in one code block.")
    return {"id": f"tongue/{seed}/{level}", "kind": "tongue", "task": text, "cases": cases}


def tongue_right(task, code):
    """Whether a program she wrote in a made-up language prints what it should. Nothing of hers is executed: tongue_run reads it."""
    return all((lambda out: out is not None and "\n".join(out) == wanted)(tongue_run(task["tongue"], code, given)) for given, wanted in task["cases"])


def tongue_check():
    """No model, no network: every rule by hand, then a few hundred languages that must all make tasks."""
    words = {k: v[0] for k, v in {**TONGUE_WORDS, **TONGUE_OPS}.items()}
    plain = {"level": 4, "words": words, "order": "left", "note": "#", "strict": False, "first": 1, "wrap": None}
    assert tongue_run(plain, "show 2 + 3 * 4") == ["20"] and tongue_run(plain, "show x / 0  # nothing") == ["0"]
    assert tongue_run(dict(plain, order="prefix"), "show - * 7 2 3") == ["11"] and tongue_run(dict(plain, order="postfix"), "show 7 2 - 3 *") == ["15"]
    assert tongue_run(dict(plain, strict=True), "let a 1\nshow a\nshow b\nshow a") == ["1", "stopped at line 3"]
    assert tongue_run(dict(plain, wrap=97), "show 0 - 1\nshow 300") == ["96", "300"]
    assert tongue_run(plain, "ask n\nwhile 0 < n\n  if n % 2\n    show n\n  else\n    show 0\n  end\n  let n n - 1\nend", [3]) == ["3", "0", "1"]
    assert tongue_run(plain, "to f n\n  if n < 2\n    give n\n  end\n  let a n - 1\n  let b n - 2\n  call a f a\n  call b f b\n  give a + b\nend\ncall x f 10\nshow x") == ["55"]
    assert tongue_run(plain, "add l 5\nadd l 7\nlet k 2\nshow l.k + l.size\nshow l.0") == ["9", "0"]
    for bad in ("shout 1", "show", "show 1 +", "while 1\nend", "if 1", "end", "give 1", "let 5 5", "call x f 1", "to f\ncall x f\nend\ncall x f"):
        assert tongue_run(plain, bad) is None, bad
    assert tongue_run(dict(plain, level=1), "while 0\nend") is None, "a word of a higher level is no statement"
    kinds, seen = {True: 0, False: 0}, set()
    for seed in range(300):
        task = tongue_task(seed, 1 + seed % TONGUE_TOP)
        assert task == tongue_task(seed, 1 + seed % TONGUE_TOP) and len(task["task"]) < 5000 and len({c[1] for c in task["cases"]}) > 1, task["id"]
        kinds["tongue" in task] += 1
        seen.add(task["task"])
    assert min(kinds.values()) > 60 and len(seen) == 300, kinds
    hail = {"tongue": plain, "cases": [[[6], "\n".join(map(str, tongue_hail(6)))]]}
    good = "ask n\nwhile 1 < n\n  show n\n  let m n % 2\n  if m\n    let n n * 3 + 1\n  else\n    let n n / 2\n  end\nend\nshow 1"
    assert tongue_right(hail, good) and not tongue_right(hail, good + "\nshow 1") and not tongue_right(hail, "import os")
    print("tongue rows ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        tongue_check()
    elif "--show" in sys.argv:
        shown = tongue_task(int(sys.argv[-2]), int(sys.argv[-1]))
        print(shown["task"] + "\n\n=== a test ===\n" + "\n=> ".join(map(str, shown["cases"][0])))
    else:
        sys.exit(__doc__)
