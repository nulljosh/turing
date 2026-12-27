"""Training rows for her cryptography tutoring head (SKILL_HEADS["crypto"] in app/tools_learn.py): short lessons that climb from
Caesar ciphers to small discrete logarithms and the weak parameters that make them easy. Every number is worked out here in
code, never by a model, and every lesson is checked a second time (pow, the cipher itself) before its row is kept.

This is the attacker's side at toy size, which is how the real attacks on bad parameters are understood. The lessons say so:
a 2048-bit safe prime or a 256-bit curve has no known fast attack, and nothing here changes that.

    python3 training/crypto_rows.py    # writes data/crypto-head/train.jsonl and valid.jsonl, for training/kaggle_train.py
"""
import json
import math
import os
import random
import sys
from collections import Counter

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import tools_learn  # noqa: E402

OUT = os.path.join(REPO, "data", "crypto-head")
TRAIN_EACH, VALID_EACH = 80, 8  # rows per topic
ABC = "abcdefghijklmnopqrstuvwxyz"
PHRASES = ("meet me here at the green tree", "we leave the city before the evening", "the secret is kept in the seventh drawer",
           "send the letter when the weather is better", "keep the key where the others never look",
           "see me after the lesson and bring three pens", "the free bees need the green seed", "never trust the message he sent")


def is_prime(n):
    """Trial division: every prime in these lessons is small."""
    return n > 1 and all(n % d for d in range(2, math.isqrt(n) + 1))


def factor(n):
    """{prime: power}, by trial division."""
    out, d = {}, 2
    while d * d <= n:
        while n % d == 0:
            out[d] = out.get(d, 0) + 1
            n //= d
        d += 1
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


def show(n):
    """A factorisation written out: 2^4 × 3^2 × 7."""
    return " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(factor(n).items()))


def generator(p):
    """The smallest primitive root of a prime."""
    fs = factor(p - 1)
    return next(g for g in range(2, p) if all(pow(g, (p - 1) // q, p) != 1 for q in fs))


def shift(text, k):
    """A Caesar shift of lowercase text; spaces stay."""
    return "".join(ABC[(ABC.index(c) + k) % 26] if c in ABC else c for c in text)


def caesar(rng):
    """Encrypt with a shift, and show it letter by letter."""
    k, word = rng.randint(2, 12), rng.choice(("garden", "silver", "window", "castle", "market", "bridge", "orange", "planet"))
    out = shift(word, k)
    pairs = ", ".join(f"{c} to {shift(c, k)}" for c in word[:3])
    return (f"Encrypt {word} with a Caesar shift of {k}.",
            f"Move every letter {k} places along the alphabet. {pairs}, and so on. {word} becomes {out}. Check: shifting {out} back by {k} gives {shift(out, -k)}.")


def caesar_break(rng):
    """Break a Caesar message by assuming the commonest letter is e."""
    while True:
        plain, k = rng.choice(PHRASES), rng.randint(3, 22)
        top = Counter(c for c in plain if c in ABC).most_common(2)
        if top[0][0] == "e" and top[0][1] > top[1][1]:
            break
    cipher = shift(plain, k)
    seen = Counter(c for c in cipher if c in ABC).most_common(1)[0][0]
    found = (ABC.index(seen) - ABC.index("e")) % 26
    assert found == k and shift(cipher, -found) == plain
    return (f"This was shifted by a Caesar cipher: {cipher}. How do you break it?",
            f"Count the letters. {seen} is the commonest, and e is the commonest letter in English, so guess {seen} stands for e. "
            f"{seen} is letter {ABC.index(seen)} and e is letter 4, and {ABC.index(seen)} - 4 = {found}, so the shift is {found}. "
            f"Shift every letter back by {found}: {plain}. It reads as English, so the guess was right. "
            f"This works because a Caesar cipher has only 26 keys and leaves the letter pattern intact; no modern cipher has either, so this attack does not reach real encryption.")


def modpow(rng):
    """A small power mod a prime, built up one step at a time."""
    p = rng.choice([q for q in range(11, 60) if is_prime(q)])
    g, e = rng.randint(2, p - 2), rng.randint(4, 7)
    steps, cur = [], 1
    for i in range(1, e + 1):
        cur = cur * g % p
        steps.append(f"{g}^{i} = {cur}")
    assert cur == pow(g, e, p)
    return (f"What is {g}^{e} mod {p}?",
            f"Multiply by {g} each time and keep only the remainder after dividing by {p}. " + ", ".join(steps) + f". So {g}^{e} mod {p} = {cur}.")


def dlog_brute(rng):
    """Find x in g^x = h mod p by listing powers."""
    p = rng.choice([q for q in range(11, 60) if is_prime(q)])
    g, x = generator(p), rng.randint(3, p - 2)
    h = pow(g, x, p)
    first = [pow(g, i, p) for i in range(1, x + 1)]
    assert first[-1] == h and h not in first[:-1]
    return (f"Find x where {g}^x = {h} mod {p}.",
            f"Try the powers of {g} in order: " + ", ".join(f"{g}^{i} = {v}" for i, v in enumerate(first, 1)) +
            f". The power {g}^{x} is the first to give {h}, so x = {x}. Check: pow({g}, {x}, {p}) = {pow(g, x, p)}.")


def dlog_bsgs(rng):
    """Baby-step giant-step on a prime of a few hundred."""
    p = rng.choice([q for q in range(101, 400) if is_prime(q)])
    g, x = generator(p), rng.randint(p // 3, p - 2)
    h = pow(g, x, p)
    m = math.isqrt(p - 2) + 1
    baby = {pow(g, j, p): j for j in range(m)}
    step = pow(g, -m, p)
    for i in range(m):
        cur = h * pow(step, i, p) % p
        if cur in baby:
            break
    j = baby[cur]
    ans = i * m + j
    assert pow(g, ans, p) == h
    table = ", ".join(f"{g}^{k} = {pow(g, k, p)}" for k in range(min(m, 4))) + (", and so on" if m > 4 else "")
    return (f"Find x where {g}^x = {h} mod {p}, faster than listing every power.",
            f"Split the search with m = {m}, just over the square root of {p - 1}. Baby steps: store {g}^j for j = 0 to {m - 1} ({table}). "
            f"Giant steps: multiply {h} by {g}^-{m} = {step} again and again until the result is in the table. After {i} giant steps it is {cur}, "
            f"which is {g}^{j}. So x = {i} × {m} + {j} = {ans}. Check: pow({g}, {ans}, {p}) = {pow(g, ans, p)}. "
            f"That is about {2 * m} steps instead of {p - 1}. The saving is only a square root, so on a real 2048-bit prime it is still far "
            f"beyond any computer: this is a toy-sized win.")


def pohlig(rng):
    """Pohlig-Hellman with two coprime small factors."""
    while True:
        p = rng.choice([q for q in range(30, 400) if is_prime(q)])
        n = p - 1
        fs = list(factor(n).items())
        if len(fs) >= 2 and all(e == 1 for _, e in fs) and len(fs) == 2:
            break
    (q1, _), (q2, _) = fs
    g, x = generator(p), rng.randint(2, p - 2)
    h = pow(g, x, p)
    parts = []
    for q in (q1, q2):
        gq, hq = pow(g, n // q, p), pow(h, n // q, p)
        xq = next(i for i in range(q) if pow(gq, i, p) == hq)
        assert xq == x % q
        parts.append((q, gq, hq, xq))
    ans = next(i for i in range(n) if i % q1 == parts[0][3] and i % q2 == parts[1][3])
    assert pow(g, ans, p) == h
    lines = " ".join(f"Mod {q}: raise both sides to the power {n // q}, so {gq}^x = {hq}; trying {q} powers gives x = {xq}." for q, gq, hq, xq in parts)
    return (f"Solve {g}^x = {h} mod {p}, where {p} - 1 = {n} = {show(n)}.",
            f"The group has {n} elements and {n} = {q1} × {q2}, so split the problem. {lines} "
            f"So x = {parts[0][3]} mod {q1} and x = {parts[1][3]} mod {q2}. The one number below {n} that fits both is {ans}. "
            f"Check: pow({g}, {ans}, {p}) = {pow(g, ans, p)}. Two small searches replaced one of size {n}. This only works because p - 1 "
            f"broke into small factors: a real safe prime is chosen so it cannot, and then no known fast attack applies.")


def audit(rng):
    """Is a prime a weak or a sound choice for discrete logs?"""
    while True:
        p = rng.choice(range(500, 6000))
        if not is_prime(p):
            continue
        fs = factor(p - 1)
        safe = is_prime((p - 1) // 2)
        smooth = max(fs) <= 13
        if safe or smooth:
            break
    if safe:
        why = (f"{p} - 1 = {show(p - 1)}, and {(p - 1) // 2} is prime, so {p} is a safe prime. The group has no small pieces for Pohlig-Hellman to split "
               f"off, apart from the factor 2.")
        verdict = "Sound in shape, but far too small to use: a laptop lists all of it in a blink."
    else:
        big = max(fs)
        why = (f"{p} - 1 = {show(p - 1)}. The biggest prime factor is only {big}, so Pohlig-Hellman breaks the problem into searches of at most {big} steps each.")
        verdict = "Weak: do not use it."
    return (f"Is p = {p} a good prime for Diffie-Hellman?",
            f"Check two things. First, the size of p: {p} is about {p.bit_length()} bits, and real use needs 2048 bits or more. "
            f"Second, the shape of p - 1. {why} {verdict} "
            f"Real standards use big safe primes, and no known fast attack works on those. These tricks only work on small or badly chosen ones.")


# (problem maker, the steps, topics trained on, a topic kept for valid), easiest first.
LESSONS = (
    (caesar, ("Pick a number, the shift.", "Move every letter that many places along the alphabet.", "To undo it, shift back by the same amount."),
     ("the Caesar cipher", "about the Caesar cipher", "how a Caesar cipher works", "the oldest cipher"), "a cipher that shifts every letter"),
    (caesar_break, ("Count how often each letter appears.", "Guess the commonest one is e.", "Work out the shift and undo it, then see if it reads as English."),
     ("breaking the Caesar cipher", "frequency analysis", "about frequency analysis", "how to crack a Caesar cipher"), "breaking a shift cipher with letter counts"),
    (modpow, ("Modular arithmetic keeps only the remainder.", "Multiply by the base one step at a time.", "After each step, divide by the prime and keep the remainder."),
     ("modular arithmetic", "about modular arithmetic", "powers mod a prime", "how clock arithmetic works"), "powers in modular arithmetic"),
    (dlog_brute, ("The discrete logarithm asks: which power of g gives h?", "Going forward is easy: pick x and work out g^x mod p.",
                  "Going back, with a small prime, you list the powers until h shows up."),
     ("the discrete logarithm", "about the discrete logarithm", "discrete logs", "how discrete logarithms work"), "the discrete log problem"),
    (dlog_bsgs, ("Listing every power takes about p steps.", "Store about the square root of p powers of g, the baby steps.", "Then take giant steps from h until you land on one."),
     ("baby-step giant-step", "about baby-step giant-step", "a faster discrete log", "meeting in the middle for discrete logs"), "the baby step giant step search"),
    (pohlig, ("Factor p - 1, the size of the group.", "Solve the problem separately modulo each small factor.", "Join the answers with the Chinese remainder theorem."),
     ("Pohlig-Hellman", "about Pohlig-Hellman", "how Pohlig-Hellman works", "splitting a discrete log"), "the Pohlig Hellman attack"),
    (audit, ("Check the size of p.", "Factor p - 1 and look at its biggest prime factor.", "A small biggest factor means Pohlig-Hellman wins, so only safe or well chosen primes are fine."),
     ("weak discrete log parameters", "about weak parameters", "choosing safe primes", "why Diffie-Hellman parameters matter"), "spotting weak Diffie-Hellman parameters"),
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
    """(train, valid) rows, the same for the same seed."""
    rng, train, valid = random.Random(seed), [], []
    for problem, steps, topics, held in LESSONS:
        for i in range(TRAIN_EACH + VALID_EACH):
            text = lesson(problem, steps, rng)
            rows, topic = (train, topics[i % len(topics)]) if i < TRAIN_EACH else (valid, held)
            rows.append({"messages": tools_learn.skill_messages("crypto", topic) + [{"role": "assistant", "content": text}]})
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
