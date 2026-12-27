"""Samantha's cryptography tools: shift a message, break a shifted one, find a discrete logarithm and
judge a prime's Diffie-Hellman parameters. Factoring on its own is already `is_prime` in util_math.py. Pure arithmetic, no side effects and no network. Split out of tools_util.py,
which re-exports every name here, so callers and the ROUTES table are unchanged.

These compute exactly instead of leaving the arithmetic to a model. They reach the ciphers and the parameters that are
actually breakable: a 26 key shift, a number small enough to trial-divide, a prime small enough to walk. Every one says
so in its answer, because a reply that stops at "broken" reads as though real encryption fell over.
"""
import math
import re

ABC = "abcdefghijklmnopqrstuvwxyz"
# Letters per 100 in English, for scoring a guess at a shift.
FREQ = {"a": 8.2, "b": 1.5, "c": 2.8, "d": 4.3, "e": 12.7, "f": 2.2, "g": 2.0, "h": 6.1, "i": 7.0, "j": 0.15, "k": 0.77,
        "l": 4.0, "m": 2.4, "n": 6.7, "o": 7.5, "p": 1.9, "q": 0.095, "r": 6.0, "s": 6.3, "t": 9.1, "u": 2.8, "v": 0.98,
        "w": 2.4, "x": 0.15, "y": 2.0, "z": 0.074}
COMMON = (" the ", " and ", " to ", " of ", " in ", " is ", " it ", " that ", " was ", " for ", " on ", " are ", " as ",
          " with ", " at ", " be ", " me ", " we ", " you ", " not ", " this ", " but ", " all ", " he ", " she ")
FACTOR_CAP = 10 ** 12  # trial division stays quick below this
WALK_CAP = 10 ** 10  # the biggest modulus baby-step giant-step will take here


def _shift(text, k):
    """Text with every letter moved k places along the alphabet; case and punctuation stay."""
    out = []
    for c in text:
        if c.islower() and c in ABC:
            out.append(ABC[(ABC.index(c) + k) % 26])
        elif c.isupper() and c.lower() in ABC:
            out.append(ABC[(ABC.index(c.lower()) + k) % 26].upper())
        else:
            out.append(c)
    return "".join(out)


def _english(text):
    """How English some text looks: its letter frequencies, plus a bonus for each common word in it."""
    low = text.lower()
    letters = sum(math.log(FREQ.get(c, 0.01)) for c in low if c.isalpha())
    return letters + 25 * sum(f" {low} ".count(word) for word in COMMON)


def _factor(n):
    """{prime: power} for n, by trial division."""
    out, d = {}, 2
    while d * d <= n:
        while n % d == 0:
            out[d] = out.get(d, 0) + 1
            n //= d
        d += 1 if d == 2 else 2
    if n > 1:
        out[n] = out.get(n, 0) + 1
    return out


def _written(f):
    """A factorisation written out: 2^4 × 3 × 7."""
    return " × ".join(f"{p}^{e}" if e > 1 else str(p) for p, e in sorted(f.items()))


def _numbers(text):
    """Every whole number in some text, commas ignored."""
    return [int(x) for x in re.findall(r"\d+", text.replace(",", ""))]


def caesar_cipher(text):
    """Move a message's letters along the alphabet, the Caesar cipher. "hello by 3" shifts it, "back khoor by 3" undoes it."""
    t = text.strip()
    back = bool(re.match(r"(?:back|undo|decode|decrypt|unshift)\b", t, re.I))
    t = re.sub(r"^(?:back|undo|decode|decrypt|unshift)\b[: ]*", "", t, flags=re.I).strip()
    m = re.search(r"(?:\bby\s*)?(-?\d+)\s*$", t)
    if not m:
        return 'Tell me the shift as well, like "hello by 3".'
    k = int(m.group(1))
    body = re.sub(r"(?:,|\bby)\s*$", "", t[:m.start()].strip()).strip().strip('"')
    if not body:
        return 'Nothing to shift. Try "hello by 3".'
    return _shift(body, -k if back else k)


def break_cipher(text):
    """Read a shifted message without its key, by trying all 26 shifts and keeping the one that looks most like English."""
    body = text.strip().strip('"')
    if sum(c.isalpha() for c in body) < 8:
        return "Give me a longer message: finding a shift means counting letters, and that needs a sentence or so."
    tried = sorted(((_english(_shift(body, -k)), k) for k in range(26)), reverse=True)
    (_, best), (_, second) = tried[0], tried[1]
    seen = max((c for c in body.lower() if c in ABC), key=lambda c: body.lower().count(c))
    return (f"Shift {best}: {_shift(body, -best)}\n"
            f"I tried all 26 shifts and scored each on how English it reads. Shift {best} won and {second} came next. "
            f"The commonest letter in the message is {seen}, and shifting it back by {best} makes it "
            f"{_shift(seen, -best)}. This works because a shift cipher has only 26 keys and leaves the letter pattern "
            f"intact. No modern cipher does either, so nothing here carries over to real encryption.")


def discrete_log(text):
    """Find the power x where g^x = h mod p, by baby-step giant-step. "3^x = 13 mod 17"."""
    nums = _numbers(text)
    if len(nums) < 3:
        return 'Give me three numbers, like "3^x = 13 mod 17": the base, what it has to equal, and the prime.'
    g, h, p = nums[0], nums[1], nums[2]
    if p < 2:
        return "The modulus has to be 2 or more."
    if p > WALK_CAP:
        return (f"A modulus of {p} is past what this tool walks. Baby-step giant-step needs about the square root of it "
                f"in memory, and that is the point: on a real 2048-bit prime the square root is still far beyond any computer.")
    g, h = g % p, h % p
    m = math.isqrt(p) + 1
    baby, cur = {}, 1
    for j in range(m):
        baby.setdefault(cur, j)
        cur = cur * g % p
    try:
        step = pow(g, -m, p)
    except ValueError:
        return f"{g} shares a factor with {p}, so its powers never cover everything mod {p} and there may be no answer."
    cur = h
    for i in range(m + 1):
        if cur in baby:
            x = i * m + baby[cur]
            if pow(g, x, p) == h:
                return (f"x = {x}, because {g}^{x} mod {p} = {h}. Found with baby-step giant-step in about {2 * m} steps "
                        f"instead of {p - 1}. That saving is only a square root, so it does not scale to real parameters.")
        cur = cur * step % p
    return f"No power of {g} gives {h} mod {p}: {h} is not in what {g} generates there."


def check_dh_prime(text):
    """Judge a prime as a Diffie-Hellman parameter: its size, the shape of p - 1, and whether it is safe to use."""
    nums = _numbers(text)
    if not nums:
        return "Give me the prime to check."
    p = nums[0]
    if p < 5:
        return f"{p} is too small to be a parameter at all."
    if p > FACTOR_CAP:
        return (f"{p} has {p.bit_length()} bits. Factoring p - 1 to judge its shape is past this tool, which trial-divides. "
                f"On size alone: {'at or over 2048 bits, which is the floor real use asks for' if p.bit_length() >= 2048 else 'under 2048 bits, so it is too small for real use whatever its shape'}.")
    if _factor(p) != {p: 1}:
        return f"{p} is not prime: {p} = {_written(_factor(p))}. A Diffie-Hellman modulus has to be prime."
    f = _factor(p - 1)
    biggest, bits = max(f), p.bit_length()
    safe = (p - 1) // 2 > 1 and _factor((p - 1) // 2) == {(p - 1) // 2: 1}
    if safe:
        shape = (f"{p} - 1 = {_written(f)}, and {(p - 1) // 2} is prime, so {p} is a safe prime: there are no small "
                 f"pieces for Pohlig-Hellman to split off apart from the factor 2.")
    else:
        shape = (f"{p} - 1 = {_written(f)}, whose biggest prime factor is {biggest}. Pohlig-Hellman splits the problem "
                 f"into searches of at most {biggest} steps, so the work collapses.")
    size = (f"{p} has {bits} bits, and real use starts at 2048" if bits < 2048 else f"{p} has {bits} bits, which clears the 2048 floor")
    verdict = ("Sound in shape, but far too small to use." if safe and bits < 2048 else
               "Safe on both counts." if safe else "Weak: do not use it.")
    return f"{size}. {shape} {verdict}"


TOOLS = (caesar_cipher, break_cipher, discrete_log, check_dh_prime)


def _selftest():
    """Every tool here, checked against arithmetic worked out a second way."""
    assert _shift("meet me", 3) == "phhw ph" and _shift(_shift("Secret!", 11), -11) == "Secret!"
    assert caesar_cipher("hello by 3") == "khoor" and caesar_cipher("back khoor by 3") == "hello"
    assert caesar_cipher("hello") == 'Tell me the shift as well, like "hello by 3".'
    assert caesar_cipher("Attack at dawn by 5") == "Fyyfhp fy ifbs"
    broke = break_cipher(_shift("meet me at the green tree before the evening", 7))
    assert broke.startswith("Shift 7: meet me at the green tree"), broke
    assert "real encryption" in broke and "26 keys" in broke
    assert "longer message" in break_cipher("abc")
    assert discrete_log("3^x = 13 mod 17").startswith("x = 4,"), discrete_log("3^x = 13 mod 17")
    assert pow(3, 4, 17) == 13
    assert "No power of 4" in discrete_log("4^x = 3 mod 7")
    assert "three numbers" in discrete_log("3^x")
    assert "safe prime" in check_dh_prime("4547") and "far too small" in check_dh_prime("4547")
    assert "Weak" in check_dh_prime("4861") and "2^2 × 3^5 × 5" in check_dh_prime("4861")
    assert "not prime" in check_dh_prime("4859")
    for p, g in ((23, 5), (101, 2), (3121, 7)):
        x = 9
        got = discrete_log(f"{g}^x = {pow(g, x, p)} mod {p}")
        assert got.startswith(f"x = {x},") or pow(g, int(re.search(r"x = (\d+)", got).group(1)), p) == pow(g, x, p), got
    return "util_crypto ok"


if __name__ == "__main__":
    print(_selftest())
