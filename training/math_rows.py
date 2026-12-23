"""Training rows for her math tutoring head (SKILL_HEADS["math"] in app/tools_learn.py): short lessons whose numbers are
worked out here in code, never by a model.

Each row is asked in the words the head hears in chat, and answered the way its system prompt asks: a few short steps,
one worked example, one practice question. Every sum written in a lesson is worked out a second time before the row is
kept. The valid rows ask in phrasings that are never trained on.

    python3 training/math_rows.py    # writes data/math-head/train.jsonl and valid.jsonl, for training/kaggle_train.py
"""
import json
import math
import os
import random
import re
import sys
from fractions import Fraction

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import tools_learn  # noqa: E402

OUT = os.path.join(REPO, "data", "math-head")
TRAIN_EACH, VALID_EACH = 80, 8  # rows per topic
NUM = r"[0-9]+(?:\.[0-9]+)?"
SIDE = rf"{NUM}(?: ?[-+×÷/] ?{NUM})*"
SUM = re.compile(rf"(?<![\w./])(?<![-+×÷/] ){SIDE}(?: = {SIDE})+(?!\w)")  # numbers only: "3x + 4 = 19" is not a sum to check
POWERS = {2: "²", 3: "³", 4: "⁴", 5: "⁵", 6: "⁶"}


def wrong_sums(text):
    """Every sum in the text whose sides are not equal, worked out exactly."""
    def value(side):
        """One side of a sum as an exact fraction."""
        return eval(re.sub(NUM, lambda m: f"F('{m[0]}')", side).replace("×", "*").replace("÷", "/"), {"F": Fraction})
    return [m[0] for m in SUM.finditer(text) if len({value(side) for side in m[0].split(" = ")}) > 1]


def fractions(rng):
    """Two fractions with different bottoms, added."""
    b, d = rng.choice(((2, 3), (2, 5), (3, 4), (3, 5), (4, 5), (4, 6), (5, 6), (6, 8), (4, 10), (6, 10)))
    a, c = (rng.choice([n for n in range(1, k) if math.gcd(n, k) == 1]) for k in (b, d))
    low = math.lcm(b, d)
    x, y = a * low // b, c * low // d
    total = Fraction(x + y, low)
    simpler = f" In its simplest form, {x + y}/{low} = {total}." if total.denominator != low else ""
    return (f"What is {a}/{b} + {c}/{d}?",
            f"Both {b} and {d} go into {low}. {a}/{b} = {x}/{low} and {c}/{d} = {y}/{low}. {x}/{low} + {y}/{low} = {x + y}/{low}.{simpler}")


def percentages(rng):
    """A percentage of a whole number."""
    p, whole = rng.choice((5, 10, 15, 20, 25, 30, 40, 60, 75)), 20 * rng.randint(2, 15)
    part = p * whole // 100
    return (f"What is {p}% of {whole}?",
            f"{p} ÷ 100 = {p / 100:g}. {p / 100:g} × {whole} = {part}. So {p}% of {whole} is {part}. Check: {part} ÷ {whole} = {p / 100:g}.")


def long_division(rng):
    """A number divided by one digit, tens first, with what is left over."""
    d, tens, ones = rng.randint(3, 9), 10 * rng.randint(1, 9), rng.randint(1, 9)
    r = rng.randrange(d)
    q, n = tens + ones, d * (tens + ones) + r
    left = n - d * tens
    return (f"What is {n} ÷ {d}?",
            f"Tens first: {d} × {tens} = {d * tens}, and {n} - {d * tens} = {left}. Then ones: {d} × {ones} = {d * ones}, and {left} - {d * ones} = {r}. "
            f"So the answer is {q}{f' remainder {r}' if r else ' exactly'}. Check: {d} × {q} + {r} = {n}.")


def multiplication(rng):
    """Two digits times one digit, by splitting tens and ones."""
    tens, ones, b = 10 * rng.randint(1, 9), rng.randint(1, 9), rng.randint(3, 9)
    a = tens + ones
    return (f"What is {a} × {b}?",
            f"{a} = {tens} + {ones}. {tens} × {b} = {tens * b} and {ones} × {b} = {ones * b}. {tens * b} + {ones * b} = {a * b}. "
            f"Check: {a * b} ÷ {b} = {a}.")


def decimals(rng):
    """One decimal place plus two."""
    a, b = 10 * rng.randint(1, 9) + rng.randint(1, 9), 10 * rng.randint(10, 99) + rng.randint(1, 9)
    first, long, second, total = f"{a / 10:.1f}", f"{a / 10:.2f}", f"{b / 100:.2f}", f"{(10 * a + b) / 100:.2f}"
    return (f"What is {first} + {second}?",
            f"Write {first} as {long}, so both have two decimal places. {long} + {second} = {total}. Check: {total} - {second} = {long}.")


def linear(rng):
    """ax + b = c."""
    x, a, b = rng.randint(2, 12), rng.randint(2, 9), rng.randint(1, 20)
    c = a * x + b
    return (f"Solve {a}x + {b} = {c}.",
            f"{c} - {b} = {a * x}, so {a}x = {a * x}. {a * x} ÷ {a} = {x}, so x = {x}. Check: {a} × {x} + {b} = {c}.")


def quadratic(rng):
    """A quadratic with two whole answers, by factoring."""
    p, q = sorted(rng.sample(range(2, 10), 2))
    s, m = p + q, p * q
    return (f"Solve x² - {s}x + {m} = 0.",
            f"{p} × {q} = {m} and {p} + {q} = {s}, so it factors as (x - {p})(x - {q}) = 0. That gives x = {p} or x = {q}. "
            f"Check x = {p}: {p} × {p} - {s} × {p} + {m} = 0.")


def systems(rng):
    """Two equations, solved by adding them."""
    y, d = rng.randint(1, 10), rng.randint(1, 9)
    x = y + d
    s = x + y
    return (f"Solve x + y = {s} and x - y = {d}.",
            f"Adding the two makes y cancel. {s} + {d} = {2 * x}, so 2x = {2 * x}. {2 * x} ÷ 2 = {x}, so x = {x}. {s} - {x} = {y}, so y = {y}. "
            f"Check: {x} - {y} = {d}.")


def geometry(rng):
    """The area of a triangle."""
    b, h = rng.randint(3, 15), 2 * rng.randint(2, 8)
    return (f"What is the area of a triangle with base {b} cm and height {h} cm?",
            f"{b} × {h} = {b * h}. {b * h} ÷ 2 = {b * h // 2}. The area is {b * h // 2} square cm.")


def calculus(rng):
    """The power rule on one term."""
    a, n = rng.randint(2, 9), rng.randint(3, 6)
    return (f"What is the derivative of {a}x{POWERS[n]}?",
            f"The power is {n}, and {a} × {n} = {a * n}. One less than the power: {n} - 1 = {n - 1}. So the derivative is {a * n}x{POWERS[n - 1]}.")


def trigonometry(rng):
    """The sine of an angle in a right triangle."""
    k = rng.randint(1, 6)
    o, a, h = (k * side for side in rng.choice(((3, 4, 5), (4, 3, 5), (7, 24, 25), (24, 7, 25))))
    return (f"A right triangle has sides {o}, {a} and {h}. What is the sine of the angle opposite the side of {o}?",
            f"The longest side is {h}. {o} ÷ {h} = {o / h:g}, so the sine is {o / h:g}. "
            f"Check that it is a right triangle: {o} × {o} + {a} × {a} = {h} × {h}.")


# (problem maker, the steps, topics trained on, a topic kept for valid). Every topic has to reach the head: tests/test_hands_data.py.
LESSONS = (
    (fractions, ("Find a number both bottoms go into.", "Rewrite each fraction with that bottom.", "Add the tops and keep the bottom."),
     ("fractions", "about fractions", "adding fractions", "how to add fractions"), "how to add two fractions"),
    (percentages, ("Percent means out of 100, so divide the percentage by 100.", "Multiply by the whole amount."),
     ("percentages", "about percentages", "how percentages work", "working out percentages"), "how to work out percentages"),
    (long_division, ("Start with the biggest place and see how many times the divisor fits.", "Multiply and take that away.", "Do the same with what is left."),
     ("long division", "about long division", "how to do long division", "how long division works"), "long division by hand"),
    (multiplication, ("Split the bigger number into tens and ones.", "Multiply each part.", "Add the two results."),
     ("multiplication", "about multiplication", "how multiplication works", "long multiplication"), "two digit multiplication"),
    (decimals, ("Give both numbers the same count of decimal places.", "Line up the decimal points.", "Add as usual and keep the point in line."),
     ("decimals", "about decimals", "adding decimals", "how to add decimals"), "how decimals add up"),
    (linear, ("Get the x term alone by undoing the addition.", "Divide both sides by the number in front of x.", "Put your answer back in to check."),
     ("algebra", "linear equations", "about linear equations", "how to solve linear equations"), "solving a linear equation"),
    (quadratic, ("Find two numbers that multiply to the last number and add to the middle one.", "Write the equation as two brackets.",
                 "Each bracket gives one answer."),
     ("quadratic equations", "about quadratic equations", "how to solve quadratic equations", "solving a quadratic equation"), "quadratic equations by factoring"),
    (systems, ("Add the equations so one letter cancels.", "Solve for the letter that is left.", "Use it to find the other one."),
     ("simultaneous equations", "about simultaneous equations", "systems of equations", "how to solve simultaneous equations"), "solving a system of equations"),
    (geometry, ("A triangle is half of a rectangle with the same base and height.", "Multiply base by height.", "Divide by 2."),
     ("geometry", "about geometry", "basic geometry", "the geometry of triangles"), "triangle geometry"),
    (calculus, ("A derivative tells you how fast something changes.", "For a power of x, multiply by the power.", "Then make the power one smaller."),
     ("calculus", "about calculus", "basic calculus", "how calculus works"), "the start of calculus"),
    (trigonometry, ("Pick the angle and find the side opposite it.", "Find the longest side, the hypotenuse.", "Sine is opposite divided by hypotenuse."),
     ("trigonometry", "about trigonometry", "basic trigonometry", "how trigonometry works"), "right angle trigonometry"),
)


def lesson(problem, steps, rng):
    """One lesson: the steps, a worked example, and a different problem of the same kind to try."""
    question, worked = problem(rng)
    turn = question
    while turn == question:
        turn = problem(rng)[0]
    numbered = "\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1))
    return f"{numbered}\n\nExample: {question} {worked}\n\nYour turn: {turn}"


def build(seed=7):
    """(train, valid) rows, the same for the same seed. Raises on a lesson with a wrong sum in it."""
    rng, train, valid = random.Random(seed), [], []
    for problem, steps, topics, held in LESSONS:
        for i in range(TRAIN_EACH + VALID_EACH):
            text = lesson(problem, steps, rng)
            if wrong_sums(text):
                raise ValueError(f"{problem.__name__}: {wrong_sums(text)}")
            rows, topic = (train, topics[i % len(topics)]) if i < TRAIN_EACH else (valid, held)
            rows.append({"messages": tools_learn.skill_messages("math", topic) + [{"role": "assistant", "content": text}]})
    rng.shuffle(train)
    return train, valid


def main():
    """Write both files."""
    os.makedirs(OUT, exist_ok=True)
    for name, rows in zip(("train", "valid"), build()):
        with open(os.path.join(OUT, f"{name}.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        print(f"{len(rows)} {name} rows in {OUT}")


if __name__ == "__main__":
    main()
