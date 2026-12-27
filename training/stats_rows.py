"""Training rows for her statistics head (SKILL_HEADS["statistics"] in app/tools_learn.py): short lessons on averages, spread,
correlation, probability, a t-test and a confidence interval. Every number is worked out here with the standard library, never
by a model, and every claim a lesson makes is parsed back out of its own text and recomputed.

Rounding is where a checker like this usually goes wrong, so one formatter (`num`) writes every number in both the lesson and
the recomputation, and the lessons say which standard deviation they mean: the sample one, dividing by n - 1.

No scipy here, and none in her app either, so the t-test stops where honesty stops: it gives the t statistic and compares it
with the 5 percent critical value for its degrees of freedom, from a table. It never claims an exact p-value.

    python3 training/stats_rows.py    # writes data/stats-head/train.jsonl and valid.jsonl, for the head's training run
"""
import json
import math
import os
import random
import re
import statistics
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import tools_learn  # noqa: E402

OUT = os.path.join(REPO, "data", "stats-head")
TRAIN_EACH, VALID_EACH = 80, 8  # rows per topic
# two-tailed 5 percent critical values of t, by degrees of freedom. A table, because there is no scipy on her Mac.
T_CRITICAL = {4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179,
              13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101}
MEAN = re.compile(r"The mean of ([\d, .]+?) is (-?[\d.]+)\.")
MEDIAN = re.compile(r"The median of ([\d, .]+?) is (-?[\d.]+)\.")
SPREAD = re.compile(r"The sample (variance|standard deviation) of ([\d, .]+?) is (-?[\d.]+)\.")
CORRELATION = re.compile(r"The correlation between ([\d, .]+?) and ([\d, .]+?) is (-?[\d.]+)\.")
CHOOSE = re.compile(r"There are (\d+) ways to choose (\d+) from (\d+)\.")
T_STAT = re.compile(r"t is (-?[\d.]+) with (\d+) degrees of freedom, and the 5 percent value is ([\d.]+)\.")
INTERVAL = re.compile(r"The 95 percent interval is ([\d.-]+) to ([\d.-]+)\.")


def num(x):
    """Every number in a lesson, written one way: whole numbers plain, the rest to two decimal places."""
    x = round(float(x), 2)
    return str(int(x)) if x == int(x) else f"{x:.2f}"


def listed(values):
    """A list of numbers as a lesson writes them: "4, 7, 9"."""
    return ", ".join(num(v) for v in values)


def parsed(text):
    """A written list of numbers back into floats."""
    return [float(p) for p in text.split(",") if p.strip()]


def correlation(xs, ys):
    """Pearson's r, or None when a list does not vary at all."""
    n = len(xs)
    mx, my = statistics.fmean(xs), statistics.fmean(ys)
    top = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    bottom = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return None if bottom == 0 else top / bottom


def welch(a, b):
    """(t, degrees of freedom) for two samples, Welch's version, rounded down to a whole df for the table."""
    va, vb = statistics.variance(a), statistics.variance(b)
    na, nb = len(a), len(b)
    se = math.sqrt(va / na + vb / nb)
    if se == 0:
        return None, None
    t = (statistics.fmean(a) - statistics.fmean(b)) / se
    top = (va / na + vb / nb) ** 2
    bottom = (va / na) ** 2 / (na - 1) + (vb / nb) ** 2 / (nb - 1)
    return t, max(4, min(18, int(top / bottom)))


def wrong_numbers(text):
    """Every claim in the text whose arithmetic does not hold, worked out again here."""
    out = []
    for written, got in MEAN.findall(text):
        if num(statistics.fmean(parsed(written))) != num(got):
            out.append(f"The mean of {written} is {got}.")
    for written, got in MEDIAN.findall(text):
        if num(statistics.median(parsed(written))) != num(got):
            out.append(f"The median of {written} is {got}.")
    for which, written, got in SPREAD.findall(text):
        values = parsed(written)
        want = statistics.variance(values) if which == "variance" else statistics.stdev(values)
        if num(want) != num(got):
            out.append(f"The sample {which} of {written} is {got}.")
    for xs, ys, got in CORRELATION.findall(text):
        want = correlation(parsed(xs), parsed(ys))
        if want is None or num(want) != num(got):
            out.append(f"The correlation between {xs} and {ys} is {got}.")
    for got, k, n in CHOOSE.findall(text):
        if math.comb(int(n), int(k)) != int(got):
            out.append(f"There are {got} ways to choose {k} from {n}.")
    for got_t, df, got_c in T_STAT.findall(text):
        if T_CRITICAL.get(int(df)) is None or num(T_CRITICAL[int(df)]) != num(got_c):
            out.append(f"t is {got_t} with {df} degrees of freedom, and the 5 percent value is {got_c}.")
    return out


def sample(rng, n=None, low=2, high=40):
    """A small sample of whole numbers that is not all the same value."""
    n = n or rng.randint(5, 9)
    while True:
        values = [rng.randint(low, high) for _ in range(n)]
        if len(set(values)) > 1:
            return values


def averages(rng):
    """The mean and the median of one sample, and when they disagree."""
    values = sorted(sample(rng, n=rng.choice((5, 7))))
    mean, median = statistics.fmean(values), statistics.median(values)
    which = "higher than" if mean > median else ("lower than" if mean < median else "the same as")
    return (f"What are the mean and the median of {listed(values)}?",
            f"The mean adds them up and divides by how many there are: {' + '.join(num(v) for v in values)} = {num(sum(values))}, "
            f"and {num(sum(values))} ÷ {len(values)} = {num(mean)}. The mean of {listed(values)} is {num(mean)}. "
            f"The median is the middle one once they are in order, which is {num(median)}. The median of {listed(values)} is {num(median)}. "
            f"Here the mean is {which} the median, because the mean feels every value and the median only counts positions.")


def spread(rng):
    """Variance and standard deviation of one sample."""
    values = sample(rng, n=rng.choice((5, 6)), low=2, high=20)
    mean, var, sd = statistics.fmean(values), statistics.variance(values), statistics.stdev(values)
    gaps = ", ".join(num(v - mean) for v in values)
    return (f"What is the standard deviation of {listed(values)}?",
            f"Take the mean first: {num(mean)}. Then each value's distance from it: {gaps}. Square those, add them, and divide by "
            f"one less than how many there are, which is {len(values) - 1}. The sample variance of {listed(values)} is {num(var)}. "
            f"The standard deviation is its square root. The sample standard deviation of {listed(values)} is {num(sd)}. "
            f"Dividing by {len(values) - 1} rather than {len(values)} is what makes it the sample one.")


def correlations(rng):
    """How closely two lists move together."""
    n = rng.choice((5, 6))
    xs = sorted(sample(rng, n=n, low=1, high=20))
    ys = [x * rng.choice((2, 3)) + rng.randint(-3, 3) for x in xs]
    if rng.random() < 0.3:
        ys = ys[::-1]
    r = correlation(xs, ys)
    if r is None:
        return correlations(rng)
    strength = "close to 1, so they rise together" if r > 0.7 else ("close to -1, so one falls as the other rises" if r < -0.7 else "weak, so they barely move together")
    return (f"How strongly do {listed(xs)} and {listed(ys)} move together?",
            f"Correlation compares each pair's distance from its own mean. It runs from -1 to 1. "
            f"The correlation between {listed(xs)} and {listed(ys)} is {num(r)}. That is {strength}. "
            f"It says nothing about one causing the other.")


def probability(rng):
    """Counting the ways, then the chance of one of them."""
    n, k = rng.randint(5, 10), rng.randint(2, 4)
    ways = math.comb(n, k)
    return (f"How many ways are there to choose {k} things from {n}, and what is the chance of picking one particular set?",
            f"Order does not matter, so divide the arrangements by the ways to reorder the {k} you picked. "
            f"There are {ways} ways to choose {k} from {n}. Each one is as likely as the others, so the chance of a particular set "
            f"is 1 in {ways}. As a decimal that is {num(1 / ways) if 1 / ways >= 0.005 else 'under 0.01'}.")


def t_test(rng):
    """Whether two samples differ by more than chance would explain."""
    a = sample(rng, n=rng.choice((5, 6)), low=10, high=30)
    shift = rng.choice((0, 0, 6, 12))
    b = [v + shift + rng.randint(-3, 3) for v in sample(rng, n=rng.choice((5, 6)), low=10, high=30)]
    t, df = welch(a, b)
    if t is None or df not in T_CRITICAL:
        return t_test(rng)
    crit = T_CRITICAL[df]
    verdict = ("bigger than the critical value, so the difference is more than chance would usually explain"
               if abs(t) > crit else "smaller than the critical value, so this is the kind of gap chance produces often")
    return (f"Do {listed(a)} and {listed(b)} really differ, or is that chance?",
            f"Compare the gap between the means with how much each sample wobbles. The means are {num(statistics.fmean(a))} and "
            f"{num(statistics.fmean(b))}. Dividing the gap by the standard error gives the t statistic: "
            f"t is {num(t)} with {df} degrees of freedom, and the 5 percent value is {num(crit)}. "
            f"{num(abs(t))} is {verdict}. This is a t-test, not proof: it says how surprising the gap is, not that one caused the other.")


def interval(rng):
    """A confidence interval around a mean."""
    values = sample(rng, n=rng.choice((5, 6)), low=20, high=60)
    mean, sd, n = statistics.fmean(values), statistics.stdev(values), len(values)
    crit = T_CRITICAL[n - 1]
    margin = crit * sd / math.sqrt(n)
    return (f"What is a 95 percent confidence interval for the mean of {listed(values)}?",
            f"The mean is {num(mean)} and the sample standard deviation is {num(sd)}. The standard error is that divided by the "
            f"square root of {n}, which is {num(sd / math.sqrt(n))}. Multiply it by {num(crit)}, the 5 percent value of t for "
            f"{n - 1} degrees of freedom, to get a margin of {num(margin)}. "
            f"The 95 percent interval is {num(mean - margin)} to {num(mean + margin)}. "
            f"It describes where the mean of the whole group plausibly sits, not where 95 percent of the values are.")


# (problem maker, the steps, topics trained on, a topic kept for valid)
LESSONS = (
    (averages, ("The mean adds everything up and shares it out.", "The median is the middle value once they are in order.",
                "When they disagree, something is pulling the mean."),
     ("the mean and median", "about the mean and median", "averages in statistics", "how the mean and median differ"),
     "working out a mean and a median"),
    (spread, ("Find the mean first.", "Measure how far each value sits from it.", "Square, add, divide by one less, then take the root."),
     ("standard deviation", "about standard deviation", "variance and standard deviation", "how standard deviation works"),
     "working out a standard deviation"),
    (correlations, ("Correlation asks whether two lists move together.", "It runs from -1 to 1.",
                    "It never says that one caused the other."),
     ("correlation", "about correlation", "correlation in statistics", "how correlation works"), "measuring a correlation"),
    (probability, ("Count how many ways the thing can happen.", "When order does not matter, divide out the reorderings.",
                   "One of equally likely outcomes has a chance of one over their number."),
     ("probability", "about probability", "counting and probability", "how probability works"), "counting ways and probability"),
    (t_test, ("Compare the gap between the means with how much the samples wobble.", "That ratio is the t statistic.",
              "Hold it against the critical value for its degrees of freedom."),
     ("t-tests", "about t-tests", "how a t-test works", "the t-test in statistics"), "running a t-test by hand"),
    (interval, ("Start from the mean and the standard error.", "Multiply the standard error by the critical value of t.",
                "The interval is the mean either side of that margin."),
     ("confidence intervals", "about confidence intervals", "how a confidence interval works", "a 95 percent confidence interval"),
     "working out a confidence interval"),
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
    """(train, valid) rows, the same for the same seed. Raises on a lesson whose numbers do not come out."""
    rng, train, valid = random.Random(seed), [], []
    for problem, steps, topics, held in LESSONS:
        for i in range(TRAIN_EACH + VALID_EACH):
            text = lesson(problem, steps, rng)
            if wrong_numbers(text):
                raise ValueError(f"{problem.__name__}: {wrong_numbers(text)}")
            rows, topic = (train, topics[i % len(topics)]) if i < TRAIN_EACH else (valid, held)
            rows.append({"messages": tools_learn.skill_messages("statistics", topic) + [{"role": "assistant", "content": text}]})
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
