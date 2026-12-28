"""Answers computed on this machine with no network: arithmetic, the clock, unit conversion, and small talk.
Split out of ask.py, which re-exports every name here."""
import difflib, hashlib, html, json, math, os, re, subprocess, sys, time, urllib.parse, urllib.request

_QUESTION_PREFIX = re.compile(
    r"^(what'?s?|who'?s?|when'?s?|where'?s?|why|how)\s+(is|are|was|were|does|do|did)\s+(the\s+)?",
    re.I,
)


_ARITH_WORDS = (
    (r"\b(?:times|multiplied by)\b", "*"),
    (r"\bplus\b", "+"),
    (r"\bminus\b", "-"),
    (r"\b(?:divided by|over)\b", "/"),
    (r"\bx\b", "*"),
)
_ARITH_OK = re.compile(r"^[\d\s+\-*/().]+$")
_NUM = r"-?\d+(?:\.\d+)?"
# Unambiguous math idioms, unlike "times"/"plus": nobody says "square root of 81" to mean anything else, so widening
# _ARITH_OK for exactly these does not reopen the newspaper-hijack risk the narrow regex above exists to prevent.
_ARITH_PHRASES = (
    (rf"square root of ({_NUM})", r"sqrt(\1)"),
    (rf"cube root of ({_NUM})", r"(\1)**(1/3)"),
    (rf"({_NUM}) squared", r"(\1)**2"),
    (rf"({_NUM}) cubed", r"(\1)**3"),
    (rf"({_NUM}) to the power of ({_NUM})", r"(\1)**(\2)"),
    (rf"({_NUM})\s*%\s*of\s*({_NUM})", r"((\1)/100)*(\2)"),
)
_ARITH_SAFE_CALL = re.compile(r"^[\d\s+\-*/().]*$")  # what is left once sqrt(...) itself is stripped out below


_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
_NUMWORD = "|".join(sorted(_ONES + _TENS[2:] + ["hundred", "thousand", "million"], key=len, reverse=True))
_NUMRUN = re.compile(rf"\b(?:{_NUMWORD})(?:[\s-]+(?:and\s+)?(?:{_NUMWORD}))*\b", re.I)


def words_to_digits(text):
    """"ten plus twenty-five" -> "10 plus 25". Only runs of number words change; everything else is left alone, so the
    arithmetic() whitelist below still rejects any sentence that is not purely numbers and operators."""
    def run(m):
        """One run of number words, read left to right like a person says them."""
        total = cur = 0
        for w in re.split(r"[\s-]+", m.group(0).lower()):
            if w == "and": continue
            if w in _ONES: cur += _ONES.index(w)
            elif w in _TENS: cur += _TENS.index(w) * 10
            elif w == "hundred": cur = max(cur, 1) * 100
            else: total += max(cur, 1) * (1000 if w == "thousand" else 1000000); cur = 0
        return str(total + cur)
    text = re.sub(r"\ba (hundred|thousand|million)\b", r"one \1", text, flags=re.I)  # "a hundred" is one hundred
    return _NUMRUN.sub(run, text)


_N = r"(-?\d+(?:\.\d+)?)"


def _idiom(expr):
    """The idioms with one right answer, said back the way web/samantha.js exact() says them, or None."""
    if (m := re.fullmatch(rf"(?:the )?square root of {_N}", expr)) and float(m[1]) >= 0:
        return f"The square root of {m[1]} is {_tidy(math.sqrt(float(m[1])))}."
    if m := re.fullmatch(rf"{_N} (squared|cubed)", expr):
        return f"{m[1]} {m[2]} is {_tidy(float(m[1]) ** (2 if m[2] == 'squared' else 3))}."
    if m := re.fullmatch(rf"{_N} to the power of {_N}", expr):
        try:
            value = float(m[1]) ** float(m[2])
        except (OverflowError, ZeroDivisionError):
            value = None
        if isinstance(value, float) and math.isfinite(value):  # a negative base to a fraction is complex here, NaN there
            return f"{m[1]} to the power of {m[2]} is {_tidy(value)}."
    if m := re.fullmatch(rf"(half|a third|a quarter) of {_N}", expr):
        return f"{m[1][0].upper() + m[1][1:]} of {m[2]} is {_tidy(float(m[2]) / {'half': 2, 'a third': 3, 'a quarter': 4}[m[1]])}."
    if m := re.fullmatch(rf"{_N}\s*(?:%|percent) of {_N}", expr):
        return f"{m[1]}% of {m[2]} is {_tidy(float(m[1]) / 100 * float(m[2]))}."
    return None


def arithmetic(query):
    """Answer plain arithmetic locally and exactly.

    "what is 2+2" used to be sent to the web like any other question, and
    came back as a Danganronpa game; "what is 10 times 7" came back as The
    New York Times (the word "times" matched a newspaper). Both are
    confident wrong answers to questions with one exact answer, which no
    search engine should ever have been asked in the first place.

    Evaluated by the calculator's own walk (util_math._eval), not eval(), so
    a crafted "question" can't execute anything or run for ever. Anything that
    isn't purely numbers and operators returns None and falls through.
    """
    import ast
    import util_math

    expr = _QUESTION_PREFIX.sub("", query.strip().rstrip("?")).strip()
    expr = re.sub(r"^(?:what(?:'s|s|\s+is|\s+are)|how much is|calculate|compute)\s+", "", expr, flags=re.I).strip()  # "what's 17*23" fell through (dogfood, 5.10.2)
    expr = words_to_digits(expr)  # "ten plus ten" reads like "10 plus 10"
    said = _idiom(expr.lower())  # "15% of 240" answers in a sentence, the site's exact() word for word
    if said:
        return said
    for pattern, symbol in _ARITH_WORDS:
        expr = re.sub(pattern, symbol, expr, flags=re.I)
    for pattern, replacement in _ARITH_PHRASES:  # square root of, X squared, X% of Y: unambiguous, safe to widen for
        expr = re.sub(pattern, replacement, expr, flags=re.I)
    expr = expr.strip()
    check = re.sub(r"\bsqrt\(", "(", expr)  # the one function name these phrases can produce; strip it to validate the rest
    if not expr or not _ARITH_SAFE_CALL.match(check) or not any(c.isdigit() for c in check):
        return None
    if not any(op in expr for op in "+-*/") and "sqrt(" not in expr:
        return None  # a bare number isn't a question

    try:
        value = util_math._eval(ast.parse(expr, mode="eval").body)
    except ZeroDivisionError:
        return f"{expr} has no answer: you can't divide by zero."
    except Exception as e:
        return "That number is too big for me to work out." if "too big" in str(e) or isinstance(e, OverflowError) else None
    if isinstance(value, complex):
        return None  # "-8 to the power of 0.5" has no real answer: never print a complex number
    return f"{expr} = {util_math._num(value)}"  # 0.1+0.2 is 0.3


_CLOCK_PATTERNS = (
    (re.compile(r"\bwhat(?:'s| is)?\s+(?:the\s+)?time\b", re.I), "%-I:%M %p"),
    # These must be present-tense only. The first version matched a bare
    # "what year", so "what year did world war 2 end" confidently answered
    # **2026**, the current year, to a historical question. Require an
    # explicit "is it"/"is this"/"are we in" so a question about some other
    # year falls through to a real lookup.
    (re.compile(r"\bwhat(?:'s| is)?\s+(?:the\s+)?year\s+(?:is\s+it|is\s+this|are\s+we\s+in)\b|\bwhat\s+year\s+is\s+it\b", re.I), "%Y"),
    (re.compile(r"\bwhat\s+month\s+is\s+it\b", re.I), "%B %Y"),
    (re.compile(r"\bwhat\s+day(?:\s+of\s+the\s+week)?\s+is\s+it\b", re.I), "%A"),
    (re.compile(r"\bwhat(?:'s| is)?\s+(?:today'?s?\s+)?(?:the\s+)?date\b", re.I), "%A, %B %-d, %Y"),
    (re.compile(r"\bwhat\s+is\s+today\b", re.I), "%A, %B %-d, %Y"),
)


# alias -> (dimension, factor to the dimension's base unit, display name)
_UNITS = {}
for _names, _dim, _factor, _label in [
    (("mm", "millimeter", "millimeters", "millimetre", "millimetres"), "length", 0.001, "mm"),
    (("cm", "centimeter", "centimeters", "centimetre", "centimetres"), "length", 0.01, "cm"),
    (("m", "meter", "meters", "metre", "metres"), "length", 1.0, "m"),
    (("km", "kilometer", "kilometers", "kilometre", "kilometres"), "length", 1000.0, "km"),
    (("in", "inch", "inches"), "length", 0.0254, "in"),
    (("ft", "foot", "feet"), "length", 0.3048, "ft"),
    (("yd", "yard", "yards"), "length", 0.9144, "yd"),
    (("mi", "mile", "miles"), "length", 1609.344, "mi"),
    (("mg", "milligram", "milligrams"), "mass", 0.001, "mg"),
    (("g", "gram", "grams"), "mass", 1.0, "g"),
    (("kg", "kilogram", "kilograms"), "mass", 1000.0, "kg"),
    (("oz", "ounce", "ounces"), "mass", 28.349523125, "oz"),
    (("lb", "lbs", "pound", "pounds"), "mass", 453.59237, "lb"),
    (("ml", "milliliter", "milliliters", "millilitre", "millilitres"), "volume", 0.001, "ml"),
    (("l", "liter", "liters", "litre", "litres"), "volume", 1.0, "L"),
    (("cup", "cups"), "volume", 0.2365882365, "cups"),
    (("pint", "pints"), "volume", 0.473176473, "pints"),
    (("gal", "gallon", "gallons"), "volume", 3.785411784, "gal"),
]:
    for _n in _names:
        _UNITS[_n] = (_dim, _factor, _label)

_TEMPS = {
    "c": "c", "celsius": "c", "centigrade": "c",
    "f": "f", "fahrenheit": "f",
    "k": "k", "kelvin": "k",
}

_CONVERT_PATTERNS = (
    # "convert 100 fahrenheit to celsius", "100 f in c", "what is 5 miles in km"
    re.compile(r"(-?\d+(?:\.\d+)?)\s*([a-z°]+)\s*(?:to|in|into|as)\s+([a-z°]+)", re.I),
    # "how many kilometers is 5 miles", "how many km in 5 miles"
    re.compile(r"how\s+many\s+([a-z°]+)\s+(?:is|are|in)\s+(-?\d+(?:\.\d+)?)\s*([a-z°]+)", re.I),
)


def _to_celsius(value, unit):
    """Any of celsius, fahrenheit or kelvin to celsius."""
    return {"c": value, "f": (value - 32) * 5 / 9, "k": value - 273.15}[unit]


def _from_celsius(value, unit):
    """Celsius to celsius, fahrenheit or kelvin."""
    return {"c": value, "f": value * 9 / 5 + 32, "k": value + 273.15}[unit]


def _tidy(value):
    """Round to four places and drop a trailing .0."""
    rounded = round(value, 4)
    return int(rounded) if rounded == int(rounded) else rounded


def convert(query):
    """Unit conversions, answered locally and exactly.

    Same category as arithmetic and clock: one correct answer that a search
    engine can only get wrong. Confirmed live, "how many kilometers is 5
    miles" returned an article about **available seat miles**, an airline
    capacity metric, and "convert 100 fahrenheit to celsius" was declined
    outright. Deliberately a small table of units people actually ask
    about rather than a units library, and it returns None on anything it
    doesn't recognise so the normal lookup path still runs.
    """
    text = query.strip().rstrip("?").replace("°", " ")
    for index, pattern in enumerate(_CONVERT_PATTERNS):
        match = pattern.search(text)
        if not match:
            continue
        if index == 0:
            amount, src, dst = match.group(1), match.group(2), match.group(3)
        else:
            amount, src, dst = match.group(2), match.group(3), match.group(1)
        amount = float(amount)
        src, dst = src.lower(), dst.lower()

        if src in _TEMPS and dst in _TEMPS:
            result = _from_celsius(_to_celsius(amount, _TEMPS[src]), _TEMPS[dst])
            return f"{_tidy(amount)} {src} = {_tidy(result)} {dst}"

        if src in _UNITS and dst in _UNITS:
            src_dim, src_factor, src_label = _UNITS[src]
            dst_dim, dst_factor, dst_label = _UNITS[dst]
            # refuse to convert across dimensions rather than printing a
            # confident nonsense number for "how many kg is 5 miles"
            if src_dim != dst_dim:
                return None
            return f"{_tidy(amount)} {src_label} = {_tidy(amount * src_factor / dst_factor)} {dst_label}"
    return None


def clock(query):
    """Answer date and time questions from the system clock.

    The machine knows what day it is; no search engine should be asked.
    Confirmed live: "what year is it" returned Wikipedia's **Flat Earth**
    article, because a question about the year has no searchable subject and
    the fulltext match landed on "Earth". Same category as arithmetic, one
    exact answer available locally, so it never reaches the network.
    """
    import datetime

    for pattern, fmt in _CLOCK_PATTERNS:
        if pattern.search(query):
            return datetime.datetime.now().strftime(fmt)
    return None


# her name as an address, at the start ("hey samantha, ...", "samantha, ...") or after a comma at the end ("..., samantha")
_VOCATIVE = re.compile(r"^(?:(?:hey|hi|hello|ok|okay|yo)[, ]+)?samantha[,!]+\s*|,\s*samantha[.!?]*$", re.I)


def strip_vocative(text):
    """The same words without her name as an address, so a greeting or a question to her is read for itself."""
    return _VOCATIVE.sub("", text).strip()


_SMALLTALK = (
    (re.compile(r"^(?:hi|hello|hey|yo|hiya|good (?:morning|evening|afternoon))(?: there| samantha)?[!.?]*$", re.I),
     lambda: "Hi. Ask me something, or tell me to do something on this computer."),
    (re.compile(r"^(?:how are you|how's it going|how are things)(?: doing| today)?[!.?]*$", re.I),
     lambda: "Running fine, and ready. What do you need?"),
    (re.compile(r"^(?:thanks|thank you|thx|cheers|ty)(?: so much| samantha)?[!.?]*$", re.I), lambda: "Any time."),
    (re.compile(r"^(?:what can you do|what do you do|help|what are your (?:abilities|skills)|what can i ask you)[!.?]*$", re.I),
     lambda: abilities()),
    (re.compile(r"^(?:what(?:'s|’s| is) your name|are you claude)[!.?]*$", re.I), lambda: "I'm Samantha, from the Turing project. I'm not Claude."),
    (re.compile(r"^(?:(?:so )?(?:who|what) are you|tell me about yourself|introduce yourself|describe yourself)(?: and what (?:can you do|do you do))?[!.?]*$", re.I),
     lambda: "I'm Samantha, the assistant in the Turing project. A small model that runs on your own computer, answers from the project's own docs and says so when it does not know. " + abilities()),
    (re.compile(r"^(?:(?:please )?(?:write|give me|make) (?:me )?(?:a |an )?(?:short |quick )?(?:pitch|ad|sales pitch)(?: (?:for|selling|to sell) (?:yourself|you|samantha))?(?: to (?:a )?(?:stranger|customer|buyer))?"
                r"|(?:sell|pitch) yourself(?: to me)?|why should i (?:use|get|choose) you)[!.?]*$", re.I), lambda: pitch()),
    (re.compile(r"^(?:who (?:made|built|created|wrote|trained|owns) you|are you (?:made|built) by \w+|did \w+ make you)[!.?]*$", re.I),
     lambda: "Joshua Trommel made me. I'm Samantha, from the Turing project. When Apple's model or another one on this Mac writes an answer for me, I say so under it."),
    (re.compile(r"^(?:are you|is samantha) (?:better|smarter|stronger|worse) than (?:claude(?: code)?|chat ?gpt|gpt|gemini|siri|grok|copilot)[!.?]*$", re.I),
     lambda: "At hard questions and long coding jobs, the big cloud models are much stronger than me. I'm free, I live on this Mac, and I can work its apps and files."),
    (re.compile(r"^(?:list|show me|what are|tell me about|which are) (?:all )?(?:of )?your tools[!.?]*$|^tools[!.?]*$", re.I), lambda: tool_list()),
)


def abilities():
    """What she can do, in one paragraph, counted from the live tool table so it never drifts."""
    import tools
    return (f"I answer questions: this project from its own docs, the rest from Wikipedia and the web, and I say so "
            f"instead of guessing. I also do things on this Mac with {len(tools.TOOLS)} tools: open apps and sites, search the web, "
            "Chrome tabs, notes, reminders, timers, music and volume, edit and paint pictures in Pixelmator, logos, math, time, "
            "dice, text, your documents and your screen, and for a hard question you can ask another LLM on this Mac by name (ask qwen, ask llama, or ask claude for the biggest). Anything that writes or sends asks you first. "
            'Try "google best pizza near me", "open pixelmator" or "make this photo black and white". Say "list your tools" for all of them.')


def pitch():
    """Her own pitch, built from the live tool count and facts she can back up, never from a claim she cannot."""
    import tools
    return (f"I'm Samantha, an assistant that lives on your computer (Mac, Windows or Linux) and gets things done. {len(tools.TOOLS)} tools: open apps, "
            "move and zip files, read your documents, set reminders, translate, edit pictures. My brain is a small 1.5B model "
            "that runs on your machine, so picking what to do never leaves it. I ask before I write or send anything, "
            "and when I do not know, I say so instead of making it up. Free, and open on Hugging Face.")


def tool_list():
    """Every tool she has, by name, straight from the tool table."""
    import tools
    return f"{len(tools.TOOLS)} tools: " + ", ".join(n.replace("_", " ") for n in sorted(tools.TOOLS)) + "."


def small_talk(query):
    """A greeting, a thanks, or "what can you do": a fixed, honest reply, no model and no lookup.
    Anchored to the whole message, so "hey calculate 8 + 8" and "help me find a file" still reach the tools."""
    q = strip_vocative(query.strip())
    return next((reply() for pattern, reply in _SMALLTALK if pattern.match(q)), None)
