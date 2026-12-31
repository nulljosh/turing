"""Her coder's practice: whole programs, whole classes, functions and JavaScript, answered by her and kept only when right.

Round 6 was the first to beat the untrained coder, on 84 of her own answers that cost 70 GPU minutes. This makes many
more, of the kind she is worst at. Untrained she passes 46 of 149 whole programs and classes (eval/program_bench.py),
and most contest misses never finish: she works the problem out in code comments until her tokens are gone. So part of
the tasks are asked with one more sentence (PLAN: a short plan first, then the whole program), and a kept answer is
learned without that sentence, so planning first and finishing become her own habit.

Every row is in her own words. Round 6 still had 2,000 fix rows of the dataset's terse code, and her JavaScript answers
lost a quarter of their length and a third of their comments, with the planning those comments held. So the fix rows
are made here too (fix_rows_of: one token broken in a right answer of hers), and of her right answers one with comments
is kept when there is one.

Tasks, all with tests, none from a benchmark or a dev set:
- contest: deepmind/code_contests, train split only (CC BY 4.0), rated up to 1400. The valid and test splits are
  eval/program_bench.py's dev set; their names are dropped here too.
- class and python: nvidia/OpenCodeInstruct (CC BY 4.0), rows whose ten tests all passed. Its answers are never learned.
  A class that shares its name or ten words in a row with ClassEval (the same dev set) is dropped.
- lang: easier contest problems (up to LANG_RATING) in 24 other languages and Plank (training/lang_rows.py).
- tongue: a language made up for the task; she writes its interpreter or a program in it (training/tongue_rows.py).
A round on the Mac Mini carries a level (LEVEL, next_level): what she passes gets harder the round after.
- js: the python kind's tasks, asked for in JavaScript, their asserts turned into node ones (training/js_rows.py). Round 6
  had none and lost 18 of the 409 eval/js_bench.py problems the untrained coder passes, so a quarter of the tasks are these.

training/kaggle/practice/kernel.py answers them on two T4s and writes practice-rows.jsonl; the coder kernel reads it
(practice_chats) and drops what overlaps HumanEval+ or MBPP+. Tests run her code, so only on Kaggle or in CI. Standard
library only at import, because training/kaggle/track.py puts this file above both kernels.

    python3 training/practice.py --check
    python3 training/practice.py --live 25    # CI only (.github/workflows/fixrows.yml): real tasks, the datasets' own answers
"""
import ast
import glob
import json
import os
import random
import re
import subprocess
import sys
import tempfile
import time
import urllib.request

if "as_chat" not in globals():  # run or imported on its own, not bundled above a kernel
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from fix_rows import fix_row, may_run
    from js_rows import js_assert, js_passes, js_task
    from lang_rows import LANG_WEIGHTS, SUM, lang_deal, lang_dress, lang_run, lang_task
    from self_rows import as_chat
    from tongue_rows import tongue_right, tongue_task

THINK = int(os.environ.get("THINK", "0"))  # reasoning tokens before an answer, for a base that reasons first (Qwen3-4B-Thinking-2507); 0 is a base that answers at once
SHARES = {"contest": 0.23, "class": 0.17, "python": 0.13, "js": 0.17, "lang": 0.18, "tongue": 0.12} if THINK else \
    {"contest": 0.09, "class": 0.09, "python": 0.13, "js": 0.09, "lang": 0.55, "tongue": 0.05}  # of the tasks asked: reasoning costs ten times the tokens, so it goes where it helps
if os.environ.get("WEAK"):  # {kind: share} for a round on what she gets wrong (training/modal_round.py), nothing of the rest
    SHARES = {**dict.fromkeys(SHARES, 0), **json.loads(os.environ["WEAK"])}
KEEP = dict.fromkeys(("contest", "class", "python", "js", "lang", "tongue", "shell"), 600) if THINK else \
    {"contest": 250, "class": 250, "python": 300, "js": 250, "lang": 2000, "tongue": 250, "shell": 450}               # at most this many rows of a kind
FIXES, FIXES_A_TASK = 1500, 4                                          # fix rows made from her right python answers
MAX_RATING, MAX_CASES, MAX_ASK, MAX_REPLY = 1400, 12, 2400, 3800       # a longer row would not fit the trainer's window
LANG_RATING, LANGS_A_PROBLEM = 1200, 4                                  # she is learning the language, not the puzzle
RUN_SECONDS = 10
LEVEL = {"contest": MAX_RATING, "lang": LANG_RATING, "tongue": 2, "langs": {}}  # how hard a round is; next_level makes the one after it
STEPS = {"contest": (100, 800, 2600, 20), "lang": (100, 800, 2000, 20), "tongue": (1, 1, 5, 8)}  # kind: one step, lowest, highest, tasks it takes to judge
SPREAD = 600                                                            # nothing further than this below the round's hardest contest
THEIR_LANGS = {"cpp": 2, "java": 4}  # code_contests' numbers for the languages its own answers are in, for --live
PRO = "You are a careful programmer. Answer with the complete program in one fenced code block."
PLAN = ("\n\nFirst write a short plan, at most six lines of plain words. Then write the whole thing in one code block, "
        "with short comments, and finish it.")
CONTEST_ASKS = ("{}\n\nWrite a whole Python program for this: it reads standard input and prints the answer.",
                "Solve this in Python. Read from standard input, print to standard output.\n\n{}")
CONTESTS, INSTRUCT = "datasets/deepmind/code_contests/data/", "datasets/nvidia/OpenCodeInstruct/data/"
ANY_ANSWER = re.compile(r"\bany (of them|one of them|valid|correct|suitable|possible|such)\b|(multiple|several|many) (possible |valid |correct )?(answers|solutions|ways)", re.I)
CLASSEVAL = "https://datasets-server.huggingface.co/rows?dataset=FudanSELab%2FClassEval&config=default&split=test&offset={}&length=50"


def block(reply):
    """The longest closed code block of a reply, or None: an answer cut off mid-block never counts."""
    blocks = re.findall(r"```[^\n`]*\n(.*?)\n```", reply or "", re.S)
    return max(blocks, key=len) if blocks else None


def said(reply):
    """What she answered, without the reasoning before it; nothing when the reasoning never ended."""
    return reply.partition("</think>")[2].strip() if THINK else reply


def shingles(text, n=10):
    """Every run of n words in a text, to spot a task that copies a dev set's."""
    words = re.findall(r"[a-z0-9_]+", text.lower())
    return {tuple(words[i:i + n]) for i in range(len(words) - n + 1)}


def contest_task(row, dev=(), most=MAX_RATING):
    """One contest problem as a task, or None: too hard, unrated, a picture in the text, more than one right
    output, too long, few tests, a dev name."""
    text = (row["description"] or "").strip()
    if not max(1, most - SPREAD) <= row["cf_rating"] <= most or "<image>" in text or ANY_ANSWER.search(text) or not 100 <= len(text) <= MAX_ASK or row["name"] in dev:
        return None
    cases = [[a, b] for part in ("public_tests", "private_tests", "generated_tests")
             for a, b in zip(row[part]["input"], row[part]["output"]) if len(a) + len(b) <= 4000][:MAX_CASES]
    if len(cases) < 4:
        return None
    return {"id": "contest/" + row["name"], "kind": "contest", "task": text, "cases": cases}


def instruct_task(row, kind, dev=(), grams=frozenset()):
    """One OpenCodeInstruct row as a class, python or js task, or None when it is another kind or its tests are unusable."""
    text, answer = (row["input"] or "").strip(), row["output"] or ""
    if str(row["average_test_score"]) not in ("1", "1.0") or not 60 <= len(text) <= MAX_ASK:
        return None
    try:
        tests = [t.strip() for t in ast.literal_eval(row["unit_tests"])]
    except (ValueError, SyntaxError, AttributeError, TypeError):
        return None
    classes = re.findall(r"^class (\w+)", answer, re.M)
    if len({t.rsplit("==", 1)[-1].strip() for t in tests}) < 2:  # one expected value for everything tests nothing
        return None
    if len(tests) < 5 or (kind == "class") != bool(classes):
        return None
    if kind == "class":
        name = next((c for c in classes if re.search(rf"\b{c}\b", text)), None)
        if not name or len(re.findall(r"^    def ", answer, re.M)) < 3 or name.lower() in dev or not grams.isdisjoint(shingles(text)):
            return None
        return {"id": f"class/{name}", "kind": kind, "task": text, "entry": name, "tests": tests}
    called = re.match(r"assert (\w+)\(", tests[0])
    entry = called and called.group(1)
    if not entry or not re.search(rf"\b{entry}\b", text) or not all(t.startswith("assert ") and entry + "(" in t for t in tests):
        return None
    if kind == "python":
        return {"id": f"python/{entry}", "kind": kind, "task": text, "entry": entry, "tests": tests}
    made = js_task(text, entry, [t for t in tests if js_assert(t, entry)])
    if not made or made[1].count("deepStrictEqual") < 4:
        return None
    return {"id": f"js/{entry}", "kind": kind, "task": made[0], "entry": entry, "tests": made[1]}


def dress(task, i):
    """Task i with the chat she is asked (ask, sometimes ending in PLAN) and the chat she learns from (learn, without it)."""
    if task["kind"] == "lang":
        return lang_dress(task, i, globals().get("PLANK_CARD", ""))  # track.py puts the card above the kernel
    text = random.Random(i).choice(CONTEST_ASKS).format(task["task"]) if task["kind"] == "contest" else task["task"]
    if task["kind"] in ("python", "js"):
        text += f"\n\nName the function {task['entry']}."
    plan = not THINK and (i % 4 != 0 if task["kind"] == "contest" else task["kind"] == "class" and i % 2 == 1)
    system = [{"role": "system", "content": PRO}] if i % 3 == 0 and task["kind"] != "python" else []
    learn = system + [{"role": "user", "content": text}]
    return dict(task, plan=plan, learn=learn, ask=system + [{"role": "user", "content": text + (PLAN if plan else "")}])


def limits():
    """In the child that runs an answer: one GB of memory and RUN_SECONDS of processor time."""
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (RUN_SECONDS, RUN_SECONDS))
    if sys.platform == "linux":  # macOS refuses a memory cap
        resource.setrlimit(resource.RLIMIT_AS, (1 << 30, 1 << 30))


def run(code, stdin=""):
    """What a Python program prints in a scratch folder, or None when it fails or runs out of time."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "answer.py")
        with open(path, "w") as f:
            f.write(code)
        try:
            p = subprocess.run([sys.executable, path], cwd=d, capture_output=True, text=True, input=stdin, errors="replace",
                               timeout=RUN_SECONDS + 2, env={"PATH": os.environ.get("PATH", ""), "HOME": d}, preexec_fn=limits)
        except (subprocess.TimeoutExpired, OSError, ValueError):
            return None
        return p.stdout if p.returncode == 0 else None


def right(task, code):
    """Whether code passes every test of its task."""
    if not code:
        return False
    if task["kind"] == "js":
        return js_passes(code, task["tests"])
    if task["kind"] == "lang":
        return lang_run(task["lang"], code, task["cases"]) == ""
    if "tongue" in task:  # a program in a made-up language: our own interpreter reads it
        return tongue_right(task, code)
    if task["kind"] in ("contest", "tongue"):
        for given, wanted in task["cases"]:
            out = run(code, given)
            if out is None or out.split() != wanted.split():
                return False
        return True
    out = run(code + "\n\n" + "\n".join(task["tests"]) + "\nprint('every test passed')\n")  # an early exit is no pass
    return out is not None and out.rstrip().endswith("every test passed")


def choose_rows(tried, rng):
    """Rows from [(task, [(reply, finished, passed), ...])]. A task she gets right only sometimes teaches most, so those
    come first, then at most as many she always gets right. Of a task's right answers the middle one by length is kept,
    among those with comments when there are any. With reasoning it is the shortest, of every task she solved: what she has
    to learn is to be done inside THINK, and a task she always gets right teaches that as well as any."""
    rows = []
    for kind, most in KEEP.items():
        some, always = [], []
        for task, answers in tried:
            good = sorted((r.strip() for r, _, ok in answers if ok and len(said(r)) <= MAX_REPLY), key=len)[:1 if THINK else None]
            if task["kind"] == kind and good:
                good = [r for r in good if re.search(r"^\s*(#|//)|\S\s+(#|//) ", block(r) or "", re.M)] or good
                (always if all(ok for _, _, ok in answers) else some).append((task, good[len(good) // 2]))
        rng.shuffle(some)
        rng.shuffle(always)
        some = some[:most]
        rows += some + always[:most - len(some) if THINK else min(len(some), most - len(some))]
    return rows


def chat_for(system, task, reply, i, allow=False):
    """One kept answer as a training chat: every second python one in her `samantha code` form, the rest as asked. One with
    reasoning stays as she wrote it: the chat template puts what comes before </think> where the base expects it."""
    if task["kind"] == "python" and not THINK:
        pick = ((task["learn"][-1]["content"], task["task"], task["entry"], tuple(task["tests"])), reply)
        return as_chat(system, pick, i % 2, random.Random(i), allow)
    return task["learn"] + [{"role": "assistant", "content": reply}]


def fix_rows_of(system, tried, seed, pool=None, allow=False):
    """Fix-a-bug rows in her `samantha code` form whose whole code is hers: one token of a right python answer broken so
    the tests catch it, and the reply that names the line and writes the file back. Up to FIXES_A_TASK a task."""
    jobs = []
    for task, answers in tried:
        if task["kind"] == "python":
            good = sorted({block(r) for r, _, ok in answers if ok} - {None}, key=len, reverse=True)
            jobs += [(good[k % len(good)], task["entry"], tuple(task["tests"]), seed * 1_000_003 + len(jobs) + k) for k in range(FIXES_A_TASK if good else 0)]
    random.Random(seed).shuffle(jobs)

    def one(job):
        """One row, or None when no broken token is caught."""
        try:
            return job[1], fix_row(system, job[0], job[1], job[2], random.Random(job[3]), allow)
        except Exception:  # one odd answer never sinks the round
            return job[1], None
    seen, out = set(), []
    for entry, chat in (pool.map if pool else map)(one, jobs[:FIXES * 2]):
        if chat and chat[0]["content"] not in seen:  # the same bug in the same answer once
            seen.add(chat[0]["content"])
            out.append((entry, chat))
    return out[:FIXES]


def next_level(level, tried):
    """The next round's level from this one's answers: a kind she solves six in ten of gets harder, under three in ten easier,
    and a language she fails is dealt more often. Counts of old rounds fade by half, so what she learned shows."""
    new = {**LEVEL, **level, "langs": {}}
    for kind, (step, low, high, enough) in STEPS.items():
        solved = [any(ok for _, _, ok in answers) for task, answers in tried if task["kind"] == kind]
        if len(solved) >= enough:
            share = sum(solved) / len(solved)
            new[kind] = min(high, new[kind] + step) if share >= 0.6 else max(low, new[kind] - step) if share < 0.3 else new[kind]
    for code in LANG_WEIGHTS:
        good, all_ = (n / 2 for n in level.get("langs", {}).get(code, (0, 0)))
        mine = [any(ok for _, _, ok in answers) for task, answers in tried if task.get("lang") == code]
        if all_ or mine:
            new["langs"][code] = [good + sum(mine), all_ + len(mine)]
    return new


def level_weights(level):
    """How often each language is dealt at this level: up to four times its share when she fails it, once it was tried enough."""
    seen = {c: (good, n) for c, (good, n) in level["langs"].items() if n >= 3}
    return {c: w * (1 + 3 * (1 - seen[c][0] / seen[c][1]) if c in seen else 1) for c, w in LANG_WEIGHTS.items()}


def report(tried, rows):
    """Lines for the round's log: each kind's tasks, answers, how many finished and passed, with and without PLAN."""
    out = []
    for kind in KEEP:
        for plan in (False, True):
            mine = [answers for task, answers in tried if task["kind"] == kind and task.get("plan", False) == plan]
            if mine:
                all_ = [a for answers in mine for a in answers]
                out.append(f"PRACTICE self {kind}{' plan' if plan else ''} tasks {len(mine)} answers {len(all_)} finished "
                           f"{sum(f for _, f, _ in all_)} passed {sum(ok for _, _, ok in all_)} solved {sum(any(ok for _, _, ok in a) for a in mine)}")
    for code in sorted({t["lang"] for t, _ in tried if t["kind"] == "lang"}):
        mine = [[ok for _, _, ok in answers] for t, answers in tried if t.get("lang") == code]
        out.append(f"PRACTICE self lang {code} tasks {len(mine)} passed {sum(map(sum, mine))} of {sum(map(len, mine))} solved {sum(map(any, mine))} kept {sum(t.get('lang') == code for t, _ in rows)}")
    kinds = " ".join(f"{k} {sum(t['kind'] == k for t, _ in rows)}" for k in KEEP)
    return out + [f"PRACTICE rows={len(rows)} {kinds}"]


def practice_chats(dirty, taken=(), root="/kaggle/input"):
    """(chats, how many are fix rows, a report line) from every practice round Kaggle mounted (two can run at once, one a GPU
    session each), minus rows that overlap a benchmark prompt (dirty) or share a benchmark function's name (taken, lower case
    without underscores). A question answered in two rounds keeps its shorter answer. A row may say how many times it counts
    (times): there are few demos beside 1,400 puzzles."""
    found = sorted(glob.glob(os.path.join(root, "**", "practice-rows.jsonl"), recursive=True))
    if not found:
        return [], 0, "no practice rows"
    rows = [r for path in found for r in map(json.loads, filter(str.strip, open(path))) if ("</think>" in r["messages"][-1]["content"]) == bool(THINK)]  # answers without reasoning would teach a base that reasons to stop
    best = {}
    for r in rows:
        ask = json.dumps(r["messages"][:-1])
        if ask not in best or len(r["messages"][-1]["content"]) < len(best[ask]["messages"][-1]["content"]):
            best[ask] = r
    good = [r for r in best.values() if (r["entry"] or "").replace("_", "").lower() not in taken and not dirty(r["messages"][-2]["content"])]
    kinds = " ".join(f"{k} {sum(r['kind'] == k for r in good)}" for k in [*KEEP, "fix"])
    return [r["messages"] for r in good for _ in range(r.get("times", 1))], sum(r["kind"] == "fix" for r in good), f"self practice kept {len(good)} of {len(rows)} rows{f' from {len(found)} rounds' if len(found) > 1 else ''} ({kinds})"


# ---- reading the public task sets: Kaggle and CI only ----

def classeval():
    """(class names in lower case, word runs) of ClassEval, the dev set's classes. Raises when it cannot be read: no
    filter, no practice."""
    names, grams = set(), set()
    for offset in (0, 50):
        for attempt in range(6):
            try:
                with urllib.request.urlopen(CLASSEVAL.format(offset), timeout=120) as r:
                    rows = [x["row"] for x in json.load(r)["rows"]]
                break
            except (OSError, ValueError, KeyError):
                if attempt == 5:
                    raise
                time.sleep(10 * (attempt + 1))
        for row in rows:
            names.add(row["class_name"].lower())
            grams |= shingles(row["skeleton"])
    return names, grams


def load_tasks(seed, want, answers=False, langs=tuple(LANG_WEIGHTS), level=None):
    """About want tasks in SHARES, shuffled, read from the two datasets' parquet files, a different part for each seed.
    With answers, each carries the dataset's own right answer (good), for --live. langs are the ones with a compiler here.
    level says how hard (LEVEL is the first round's)."""
    level = {**LEVEL, **(level or {})}
    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem
    fs, rng, out, seen = HfFileSystem(), random.Random(seed), {k: [] for k in SHARES}, set()
    need = {k: int(want * s) for k, s in SHARES.items()}
    turns = lang_deal(langs, need["lang"], rng, level_weights(level))  # one language for each lang task, the weak ones more often
    need["lang"] = len(turns)

    def add(task, good):
        """Keep a task once, up to its kind's share."""
        if task and task["id"] not in seen and len(out[task["kind"]]) < need[task["kind"]]:
            seen.add(task["id"])
            out[task["kind"]].append(dict(task, good=good) if answers else task)

    files = sorted(f for f in fs.ls(CONTESTS, detail=False) if f.endswith(".parquet"))
    dev = {n for f in files if "/train-" not in f for n in pq.read_table(fs.open(f), columns=["name"])["name"].to_pylist()}
    train = [f for f in files if "/train-" in f]
    rng.shuffle(train)
    columns = ["name", "description", "cf_rating", "public_tests", "private_tests", "generated_tests"] + ["solutions"] * answers
    for f in train:
        if len(out["contest"]) >= need["contest"] and len(out["lang"]) >= need["lang"]:
            break
        for batch in pq.ParquetFile(fs.open(f)).iter_batches(batch_size=50, columns=columns):
            for row in batch.to_pylist():
                theirs = {lang: s for lang, s in zip(reversed(row["solutions"]["language"]), reversed(row["solutions"]["solution"]))} if answers else {}
                good = [theirs[3]] if 3 in theirs else [] if answers else None
                if good == []:
                    continue
                task = contest_task(row, dev, level["contest"])
                easy = contest_task(row, dev, level["lang"])
                for _ in range(LANGS_A_PROBLEM if easy else 0):  # the easy ones, in a few languages each
                    code = turns[len(out["lang"])] if len(out["lang"]) < need["lang"] else None
                    if code and (not answers or theirs.get(THEIR_LANGS.get(code))):
                        add(lang_task(easy, code), theirs.get(THEIR_LANGS.get(code)))
                if len(out["contest"]) < need["contest"] and task:
                    add(task, good and good[0])
        print(f"contests {len(out['contest'])}/{need['contest']} after {f.rsplit('/', 1)[-1]}", flush=True)
    for n in range(need["tongue"]):  # a few of the level below, so an easy round of luck does not lose the thread
        made = tongue_task(seed * 100_003 + n, max(1, level["tongue"] - (n % 4 == 0)))
        add(made, None)
    names, grams = classeval()
    files = sorted(f for f in fs.ls(INSTRUCT, detail=False) if f.endswith(".parquet"))
    start = seed % len(files)
    for f in files[start:] + files[:start]:
        for batch in pq.ParquetFile(fs.open(f)).iter_batches(batch_size=1000, columns=["input", "output", "unit_tests", "average_test_score"]):
            for i, row in enumerate(batch.to_pylist()):
                kind = "class" if re.search(r"^class ", row["output"] or "", re.M) else ("python", "js")[i % 2]
                if len(out[kind]) < need[kind]:
                    add(instruct_task(row, kind, names, grams), block(row["output"]))
            if all(len(out[k]) >= need[k] for k in need if k != "contest"):
                break
        else:
            continue
        break
    tasks = [t for kind in out.values() for t in kind]
    rng.shuffle(tasks)
    print("tasks " + " ".join(f"{k} {len(v)}" for k, v in out.items()), flush=True)
    return [dress(t, i) for i, t in enumerate(tasks)]


def live(n):
    """Real tasks and the datasets' own answers on a throwaway runner: most must pass their tests here, or the tests, not
    she, would fail on Kaggle. JavaScript has no answer of its own, so it is only counted. The languages are tried on the set's own C++ and Java. Exit 1
    below seven in ten, six for those."""
    if not may_run():
        raise PermissionError("dataset code runs only on Kaggle or in CI")
    tasks, bad = load_tasks(0, n * 4, answers=True, langs=tuple(THEIR_LANGS)), 0
    for kind in ("contest", "class", "python", "lang"):
        mine = [t for t in tasks if t["kind"] == kind]
        passed = sum(right(t, t["good"]) for t in mine)
        print(f"{kind}: {passed} of {len(mine)} right answers pass")
        bad += not mine or passed < (0.6 if kind == "lang" else 0.7) * len(mine)  # old C++ no longer builds as it was written
    for kind in SHARES:
        one = next((t for t in tasks if t["kind"] == kind), None)
        print(f"--- {kind} ---\n" + (one["ask"][-1]["content"][:900] if one else "none"))
        bad += not one
    return 1 if bad else 0


def check():
    """No network, no model: our own small tasks, right and wrong answers."""
    row = {"name": "A. Sum", "description": "Add the two numbers on the line. " * 4, "cf_rating": 800,
           "public_tests": {"input": ["1 2\n", "5 5\n"], "output": ["3\n", "10\n"]},
           "private_tests": {"input": ["0 0\n"], "output": ["0\n"]}, "generated_tests": {"input": ["2 2\n"], "output": ["4\n"]}}
    sums = contest_task(row)
    assert sums["kind"] == "contest" and len(sums["cases"]) == 4, sums
    assert contest_task(dict(row, cf_rating=1500)) is None and contest_task(dict(row, cf_rating=1500), (), 1600) and contest_task(row, (), 1500) is None and contest_task(row, {"A. Sum"}) is None
    assert contest_task(dict(row, description="See <image>." * 20)) is None
    assert contest_task(dict(row, description=row["description"] + "If there are several, print any of them.")) is None
    assert right(sums, "print(sum(map(int, input().split())))") and not right(sums, "print(3)") and not right(sums, None)
    text = "Write a `Box` class with add(n), total() and clear(). It keeps numbers and adds them up for you."
    code = "class Box:\n    def __init__(self):\n        self.n = []\n\n    def add(self, n):\n        self.n.append(n)\n        return self\n\n    def total(self):\n        return sum(self.n)\n"
    made = {"input": text, "output": f"```python\n{code}\n```", "average_test_score": "1.0",
            "unit_tests": str([f"\nassert Box().add({i}).total() == {i}\n" for i in range(5)])}
    box = instruct_task(made, "class")
    assert box["entry"] == "Box" and right(box, code) and not right(box, "class Box:\n    pass") and not right(box, "import sys; sys.exit(0)")
    assert instruct_task(made, "python") is None and instruct_task(made, "class", {"box"}) is None
    assert instruct_task(made, "class", (), shingles(text)) is None and instruct_task(dict(made, average_test_score="0.9"), "class") is None
    twice = {"input": "Write a Python function `twice` that doubles a whole number and gives it back.", "output": "```python\ndef twice(n):\n    return n * 2\n```",
             "average_test_score": 1.0, "unit_tests": str([f"assert twice({i}) == {2 * i}" for i in range(6)])}
    assert instruct_task(dict(twice, unit_tests=str([f"assert twice({i}) == None" for i in range(6)])), "python") is None
    py, js = instruct_task(twice, "python"), instruct_task(twice, "js")
    assert right(py, "def twice(n):\n    return n + n") and not right(py, "def twice(n):\n    return n")
    assert "JavaScript function" in js["task"] and js["tests"].count("deepStrictEqual") == 6, js
    bash = dress(lang_task(sums, "sh"), 1)
    assert right(bash, SUM["sh"]) and not right(bash, "echo 3") and "Bash" in bash["learn"][0]["content"]
    two = [tongue_task(n, 2) for n in range(12)]  # one of each job in a made-up language
    prog, terp = next(t for t in two if "tongue" in t), next(t for t in two if "tongue" not in t)
    assert not right(prog, "import os") and not right(terp, "print(1)") and dress(prog, 1)["ask"][-1]["content"] == prog["task"]
    echo = dict(terp, cases=[["a\n---\n1\n", "a"]])
    assert right(echo, "print(input())")
    won, lost = [("x", True, True)], [("x", True, False)]
    up = next_level(LEVEL, [(sums, won)] * 20 + [(terp, lost)] * 8 + [(bash, lost)] * 6)
    assert up["contest"] == MAX_RATING + 100 and up["tongue"] == 1 and up["lang"] == LANG_RATING and up["langs"] == {"sh": [0, 6]}, up
    assert next_level(up, [(sums, won)] * 5)["contest"] == up["contest"] and next_level(up, [])["langs"] == {"sh": [0, 3]}
    assert level_weights(up)["sh"] == 4 * LANG_WEIGHTS["sh"] and level_weights(LEVEL) == LANG_WEIGHTS
    asked = dress(sums, 1)
    assert asked["plan"] and asked["ask"][-1]["content"].endswith(PLAN) and PLAN not in asked["learn"][-1]["content"]
    assert block("a\n```python\nx = 1\n```\nb") == "x = 1" and block("```python\nx = 1") is None
    tried = [(dress(sums, 1), [("```python\na\n```", True, True), ("no", False, False)]), (dress(box, 2), [("```python\nb\n```", True, True)]),
             (dress(py, 3), [("```python\ndef twice(n):\n    return n + n\n```", True, True), ("no", True, False)])]
    rows = choose_rows(tried, random.Random(0))
    assert [t["kind"] for t, _ in rows] == ["contest", "python"], rows  # the class she always gets right waits for one she does not
    assert report([(bash, [("x", True, True), ("y", True, False)])], [(bash, "x")])[1] == "PRACTICE self lang sh tasks 1 passed 1 of 2 solved 1 kept 1"
    lines = report(tried, rows)
    assert lines[0] == "PRACTICE self contest plan tasks 1 answers 2 finished 1 passed 1 solved 1" and lines[-1].startswith("PRACTICE rows=2 contest 1"), lines
    chats = [chat_for("Root {root}, files:\n{files}", t, r, i, allow=True) for i, (t, r) in enumerate(rows)]
    assert chats[0][-1]["content"] == "```python\na\n```" and chats[1][-1]["content"].startswith("--- twice.py"), chats
    made = fix_rows_of("Root {root}, files:\n{files}", [(py, [("```python\ndef twice(n):\n    # doubled\n    return n * 2\n```", True, True)])], 1, allow=True)
    assert made and made[0][0] == "twice" and "# doubled" in made[0][1][2]["content"] and made[0][1][2]["content"].startswith("The bug is on line"), made
    two = [(py, [("```python\nlonger = 1\nx = 2\n```", True, True), ("```python\nx = 1  # one\n```", True, True), ("no", False, False)])]
    assert choose_rows(two, random.Random(0))[0][1] == "```python\nx = 1  # one\n```"
    global THINK
    THINK, was = 4096, THINK  # a base that reasons first: only what follows </think> is an answer, and the shortest right one is learned
    try:
        long, short = "Let me see. Hmm, wait.\n</think>\n\n```python\nx = 1  # one\n```", "Easy.\n</think>\n\n```python\nx = 1\n```"
        assert said(long).startswith("```python") and said("still going ```python\nx = 1\n```") == ""
        picked = choose_rows([(dress(py, 3), [(long, True, True), (short, True, True), ("no", True, False)])], random.Random(0))
        assert picked[0][1] == short and not dress(sums, 1)["plan"]
        assert len(choose_rows([(dress(py, 3), [(short, True, True)])], random.Random(0))) == 1  # always right, learned all the same
        thought = chat_for("Root {root}, files:\n{files}", *picked[0], 1)
        assert thought[-1]["content"] == short and "samantha code" not in thought[0]["content"], thought
        with tempfile.TemporaryDirectory() as d:  # rows of a round without reasoning are never fed to a base that reasons
            with open(os.path.join(d, "practice-rows.jsonl"), "w") as f:
                f.writelines(json.dumps({"kind": "python", "entry": "twice", "messages": c}) + "\n" for c in (thought, chats[0]))
            assert practice_chats(lambda text: False, root=d)[0] == [thought]
            THINK = 0
            assert practice_chats(lambda text: False, root=d)[0] == [chats[0]]
    finally:
        THINK = was
    with tempfile.TemporaryDirectory() as d:
        assert practice_chats(lambda text: False, root=d) == ([], 0, "no practice rows")
        with open(os.path.join(d, "practice-rows.jsonl"), "w") as f:
            f.writelines(json.dumps({"kind": t["kind"], "entry": t.get("entry"), "messages": c}) + "\n" for (t, _), c in zip(rows, chats))
        got, fixes, line = practice_chats(lambda text: False, root=d)
        assert got == chats and fixes == 0 and line == "self practice kept 2 of 2 rows (contest 1 class 0 python 1 js 0 lang 0 tongue 0 shell 0 fix 0)", line
        assert len(practice_chats(lambda text: False, {"twice"}, d)[0]) == 1 and practice_chats(lambda text: True, root=d)[0] == []
        os.makedirs(os.path.join(d, "second-round"))  # a second round beside it: both are read, a question they share keeps the shorter answer
        shorter = chats[0][:-1] + [{"role": "assistant", "content": "x"}]
        with open(os.path.join(d, "second-round", "practice-rows.jsonl"), "w") as f:
            f.write(json.dumps({"kind": "contest", "entry": None, "messages": shorter}) + "\n")
        got, _, line = practice_chats(lambda text: False, root=d)
        assert got == [shorter, chats[1]] and line.startswith("self practice kept 2 of 3 rows from 2 rounds ("), (got, line)
    print("practice ok")


if __name__ == "__main__":
    if "--check" in sys.argv:
        check()
    else:
        sys.exit(live(int(sys.argv[sys.argv.index("--live") + 1])) if "--live" in sys.argv else __doc__)
