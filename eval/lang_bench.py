"""Every language she is asked for, measured the same way: HumanEval in 24 languages (MultiPL-E, MIT) and in Plank.

eval/js_bench.py reads JavaScript only, so nobody knew how she does in the rest. Each language is up to 161 of the same
small problems; PER of them, spread over the set and the same every time, go to the model alone at temperature 0. Her
whole answer is joined to the problem's own tests and run: most in MultiPL-E's container, with no
network, and the five it lacks (Plank, Ada, Clojure, Dart, Elixir) with training/lang_rows.py's compilers. Never trained on, like the other dev sets.

    python3 eval/lang_bench.py --ask rs --url URL --out DIR   # CI only: her answers, DIR/rs/*.json, as the container reads them
    docker run --rm --network none -v DIR/rs:/work ghcr.io/nuprl/multipl-e-evaluation --dir /work --output-dir /work --recursive
    python3 eval/lang_bench.py --here DIR                     # CI only: the same for the five it has no compiler for
    python3 eval/lang_bench.py --score DIR [--model NAME]     # the LANGBENCH line, a line per language, what went wrong
    python3 eval/lang_bench.py --smoke DIR                    # one right answer a language: is each compiler really there?
    python3 eval/lang_bench.py --check                        # no network, no model
"""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), "app"), os.path.join(os.path.dirname(HERE), "training")]
import coder40  # noqa: E402
import js_bench  # noqa: E402
import lang_rows  # noqa: E402
import plank_card  # noqa: E402
import plank_tasks  # noqa: E402

PER = 80
LANGS = {  # code: (name, problems in the set)
    "adb": ("Ada", 157), "clj": ("Clojure", 161), "cpp": ("C++", 161), "cs": ("C#", 158), "d": ("D", 156), "dart": ("Dart", 157),
    "elixir": ("Elixir", 161), "go": ("Go", 154), "hs": ("Haskell", 156), "java": ("Java", 158), "jl": ("Julia", 159),
    "js": ("JavaScript", 161), "lua": ("Lua", 161), "ml": ("OCaml", 155), "php": ("PHP", 161), "pl": ("Perl", 161),
    "r": ("R", 161), "rb": ("Ruby", 161), "rkt": ("Racket", 161), "rs": ("Rust", 156), "scala": ("Scala", 160),
    "sh": ("Bash", 158), "swift": ("Swift", 158), "ts": ("TypeScript", 159), "plank": ("Plank", 156)}
ASK = ("Complete this {name} code. Answer with the whole file in one fenced code block: keep every line given, the name and the "
       "types, and finish the function. No main and no tests.\n\n```\n{prompt}\n```")
HEADER = re.compile(r"^(#include|import |using |#lang|<\?php|pragma |with |package )")
MAIN = re.compile(r"^[ \t]*(?:fn main\(|(?:int|void) main\(|(?:public )?static void [Mm]ain\(|def main\(|func main\(|fun main\()", re.M)


def spread(tasks, n):
    """n tasks spread evenly over the set, the same ones every time."""
    return tasks if n >= len(tasks) else [tasks[int(i * len(tasks) / n)] for i in range(n)]


def load_tasks(lang, per=PER):
    """The problems of one language as {id, prompt, tests, language}."""
    config = f"humaneval-{'rs' if lang == 'plank' else lang}"
    rows = js_bench.fetch(config, LANGS[lang][1])
    if lang == "plank":
        made = [plank_tasks.plank_task(dict(r, name=r["id"].split("/")[1])) for r in rows]
        rows = [t for t in made if t]
    return [dict(t, id=t["id"].split("/")[-1], language={"go": "go_test.go"}.get(lang, lang)) for t in spread(rows, per)]


def code_in(reply):
    """The longest fenced block, whatever language it names, or the whole reply without one. An unclosed fence counts."""
    blocks = re.findall(r"```[^\n]*\n(.*?)(?:```|\Z)", reply or "", re.S)
    return max(blocks, key=len) if blocks else reply or ""


def with_header(code, prompt):
    """code with the file's opening lines (includes, imports, #lang) it left out. Go's come as one import block."""
    if prompt.startswith("package ") and "import (" in prompt:
        block = re.search(r"^import \((.*?)^\)|^import (\"[^\n]+)", code, re.M | re.S)
        named = set(re.findall(r'"[^"]+"', block[0] if block else "")) | {'"testing"', '"fmt"'}
        body = re.sub(r"^package [^\n]*\n|^import \(.*?^\)\n?|^import [^\n]*\n", "", code, flags=re.M | re.S)
        return prompt.split("\n")[0] + "\n\nimport (\n" + "".join(f"    {n}\n" for n in sorted(named)) + ")\n\n" + body
    if prompt.startswith("pragma Ada"):  # the package's spec comes first and is given whole
        spec, _, _ = prompt.partition("pragma Ada_2022;\n\npackage body")
        at = code.find("package body")
        return spec + "pragma Ada_2022;\n\n" + (code[at:] if at >= 0 else code)
    missing = [ln for ln in prompt.split("\n") if HEADER.match(ln) and ln.strip() not in code]
    return "\n".join(missing + [code]) if missing else code


def join(task, reply):
    """One program: her answer without a main of its own, minus the closing brackets the tests bring, then the tests."""
    code, tests = with_header(code_in(reply), task["prompt"]).rstrip(), task["tests"]
    lang = task["language"]
    if lang == "php":  # a closing tag would turn the tests into page text that never runs, and nothing would fail
        code = re.sub(r"\?>\s*\Z", "", code).rstrip()
    own = MAIN.search(code) if lang in ("rs", "cpp", "java", "cs", "scala", "swift", "dart", "d", "plank") else None
    in_class = lang in ("java", "cs", "scala")
    if own and own.start() > 0:
        code = code[:own.start()].rstrip()
        in_class = False  # cut inside the class: only the function's bracket is left
    if lang == "adb":
        ends = [ln.strip() for ln in tests.strip().split("\n") if ln.strip()][:2]
        for end in reversed(ends):
            if code.lower().endswith(end.lower()):
                code = code[:-len(end)].rstrip()
    elif tests.lstrip().startswith("}"):
        end = r"\}\s*;?\s*((//|#)[^\n]*\s*)*\Z"
        closes = [m.end() for m in re.finditer(r"^\}", code, re.M)]
        if closes and not re.search(end, code):  # an example call after the function: the tests' bracket would be a second one
            code = code[:closes[-1]]
        for _ in range(2 if in_class else 1):
            code = re.sub(end, "", code).rstrip()
    return code + "\n" + tests


def write_answer(out, lang, task, reply):
    """One answer as the container reads it."""
    os.makedirs(os.path.join(out, lang), exist_ok=True)
    with open(os.path.join(out, lang, task["id"] + ".json"), "w") as f:
        json.dump({"name": task["id"], "language": task["language"], "prompt": "", "tests": "", "stop_tokens": [],
                   "completions": [join(task, reply)], "reply": reply}, f)


def ask(lang, out, card=True, post=None, per=PER):
    """Her answers to one language's problems, written for the container. Plank's card goes in front, as in samantha code."""
    system = coder40.SYSTEM + ("\n\n" + plank_card.CARD if lang == "plank" and card else "")
    for task in load_tasks(lang, per):
        text = ASK.format(name=LANGS[lang][0], prompt=task["prompt"].rstrip())
        reply = coder40.code_cli.ask_model([{"role": "system", "content": system}, {"role": "user", "content": text}], post) or ""
        if reply.startswith("(no local model answered"):
            sys.exit(f"the model server stopped answering at {task['id']}: no score")  # never counted as her wrong answer
        write_answer(out, lang, task, reply)
        print(task["id"], len(reply), flush=True)


HERE_RUN = {  # what MultiPL-E's published container lacks: (file name, steps, what a pass prints). No shell lines.
    "plank": ("answer.pk", ["plank run answer.pk"], "ok"), "elixir": ("answer.exs", ["elixir answer.exs"], ""),
    "clj": ("answer.clj", ["clojure answer.clj"], "0 failures, 0 errors."), "dart": ("answer.dart", ["dart answer.dart"], ""),
    "adb": ("answer.ada", ["gnatchop -w answer.ada", "gnatmake -q -gnatW8 -gnata -gnat2012 main.adb -o prog", "./prog"], "")}


def run_here(folder):
    """Compile and run the answers the container cannot, with training/lang_rows.py's compilers, and write the results
    file it would."""
    paths = [p for p in sorted(glob.glob(os.path.join(folder, "**", "*.json"), recursive=True))
             if os.path.basename(os.path.dirname(p)) in HERE_RUN and not p.endswith(".results.json")]
    for path in paths:
        name, steps, wanted = HERE_RUN[os.path.basename(os.path.dirname(path))]
        with open(path) as f:
            program = json.load(f)["completions"][0]
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, name), "w") as f:
                f.write(program)
            try:
                for step in steps:  # each a plain program; the first that fails is the answer
                    p = subprocess.run(step.split(), cwd=d, capture_output=True, text=True, errors="replace",
                                       stdin=subprocess.DEVNULL, timeout=60, env=dict(lang_rows.lang_env(), HOME=d))
                    if p.returncode:
                        break
                status = "OK" if p.returncode == 0 and wanted in p.stdout else "Exception"
                said = {"status": status, "exit_code": p.returncode, "stdout": p.stdout[-2000:], "stderr": p.stderr[-2000:]}
            except (subprocess.TimeoutExpired, OSError):
                said = {"status": "Timeout", "exit_code": -1, "stdout": "", "stderr": ""}
        with open(path[:-5] + ".results.json", "w") as f:
            json.dump({"results": [dict(said, program=program)]}, f)


def results(folder):
    """{lang: {id: (passed, the first line that says what went wrong)}} from the results files under folder. An answer
    with no result is None: a compiler that never ran is not her mistake."""
    out = {}
    for path in glob.glob(os.path.join(folder, "**", "*.json"), recursive=True):
        lang, name = os.path.basename(os.path.dirname(path)), os.path.basename(path)[:-5]
        if lang not in LANGS or name.endswith(".results"):
            continue
        out.setdefault(lang, {})[name] = None
        try:
            with open(path[:-5] + ".results.json") as f:
                r = json.load(f)["results"][0]
        except (OSError, IndexError, KeyError, ValueError):
            continue
        said = [ln.strip() for ln in ((r.get("stderr") or "") + "\n" + (r.get("stdout") or "")).split("\n") if ln.strip()]
        why = next((ln for ln in said if re.search(r"error|exception|fail|unexpected|undefined", ln, re.I)), said[0] if said else r["status"])
        out[lang][name] = (r["status"] == "OK" and r["exit_code"] == 0, why[:160])
    return out


def score_lines(found, model, missing=5):
    """The LANGBENCH line, then a line per language, weakest first, with a few of its misses. Each share is over the
    answers that were run; a language with none run has no share and is left out of the mean and the count."""
    ran = {k: [v for v in d.values() if v is not None] for k, d in found.items()}
    share = {k: sum(v[0] for v in r) / len(r) for k, r in ran.items() if r}
    lines = [f"LANGBENCH model={model} languages {len(share)}/{len(LANGS)} mean {100 * sum(share.values()) / max(1, len(share)):.1f}%"]
    for lang in sorted(found, key=lambda k: share.get(k, -1)):
        d = found[lang]
        unread = len(d) - len(ran[lang])
        lines.append(f"LANG {lang} {LANGS[lang][0]} {sum(v[0] for v in ran[lang])}/{len(ran[lang])}"
                     + (f" {100 * share[lang]:.0f}%" if lang in share else "") + (f" NOT RUN {unread}" if unread else ""))
        lines += [f"    {i}: {v[1]}" for i, v in sorted(d.items()) if v and not v[0]][:missing]
    return lines


ADD = {  # one right answer each for "add two numbers", to prove a compiler and the join work
    "adb": "package body Placeholder is\n   function Add (X : Integer; Y : Integer) return Integer is\n   begin\n      return X + Y;\n   end Add;\n\nend Placeholder;",
    "clj": "(defn add [x y] (+ x y))", "cpp": "long add(long x, long y) {\n    return x + y;\n}",
    "cs": "class Problem {\n    public static long Add(long x, long y) {\n        return x + y;\n    }\n}",
    "d": "long add(long x, long y) {\n    return x + y;\n}", "dart": "int add(int x, int y) {\n  return x + y;\n}",
    "elixir": "defmodule HumanEval do\n  def candidate(x, y), do: add(x, y)\n  def add(x, y) do\n    x + y\n  end\nend",
    "go": "package add_test\n\nfunc add(x int, y int) int {\n\treturn x + y\n}", "hs": "add :: Int -> Int -> Int\nadd x y = x + y",
    "java": "class Problem {\n    public static long add(long x, long y) {\n        return x + y;\n    }\n}",
    "jl": "function add(x::Int64, y::Int64)::Int64\n    return x + y\nend", "js": "function add(x, y) {\n  return x + y;\n}",
    "lua": "local function add(x, y)\n  return x + y\nend", "ml": "let add (x : int) (y : int) : int = x + y",
    "php": "<?php\nfunction add($x, $y) {\n    return $x + $y;\n}", "pl": "sub add {\n    my($x, $y) = @_;\n    return $x + $y;\n}",
    "r": "add <- function(x, y) {\n  x + y\n}", "rb": "def add(x, y)\n  x + y\nend", "rkt": "#lang racket\n(define (add x y)\n  (+ x y))",
    "rs": "fn add(x: isize, y: isize) -> isize {\n    x + y\n}",
    "scala": "object Problem {\n    def add(x : Long, y : Long) : Long = {\n        x + y\n    }\n}",
    "sh": "add() {\n    echo $(($1 + $2))\n}", "swift": "func add(x: Int, y: Int) -> Int {\n    return x + y\n}",
    "ts": "function add(x: number, y: number): number {\n  return x + y;\n}", "plank": "fn add(x: int, y: int) -> int {\n  return x + y\n}"}


def smoke(out):
    """The right answers to one problem in every language, and a wrong one beside each: the run must tell them apart."""
    for lang, code in ADD.items():
        task = next(t for t in load_tasks(lang, 999) if t["id"].endswith("_53_add"))
        write_answer(out, lang, dict(task, id="right"), f"```\n{code}\n```")
        write_answer(out, lang, dict(task, id="wrong"), "```\n" + re.sub(r"\+(?!\+)", "-", code) + "\n```")


def smoke_read(folder):
    """Which languages the smoke run could not tell right from wrong in."""
    found = results(folder)
    bad = [k for k in LANGS if not (found.get(k, {}).get("right") or (0,))[0] or (found[k].get("wrong") or (1,))[0]]
    for k in bad:
        print(f"SMOKE {k}: right {found.get(k, {}).get('right')} wrong {found.get(k, {}).get('wrong')}")
    print(f"SMOKE {len(LANGS) - len(bad)}/{len(LANGS)} languages ready")
    return bad


def check():
    """The joins and the arithmetic, on made-up problems."""
    rust = {"id": "a", "language": "rs", "prompt": "fn add(x: isize) -> isize {\n", "tests": "}\n\nfn main() {\n    assert_eq!(add(1), 2);\n}\n"}
    want = "fn add(x: isize) -> isize {\n    x + 1\n}\n\nfn main() {\n    assert_eq!(add(1), 2);\n}\n"
    assert join(rust, "Here:\n```rust\nfn add(x: isize) -> isize {\n    x + 1\n}\n```") == want
    assert join(rust, "```rust\nfn add(x: isize) -> isize {\n    x + 1\n}\n\nfn main() {\n    println!(\"{}\", add(1));\n}\n```") == want
    java = {"id": "b", "language": "java", "prompt": "import java.util.*;\nclass Problem {\n    static long f(long x) {\n", "tests": "    }\n    public static void main(String[] args) {\n    }\n\n}\n"}
    whole = "class Problem {\n    static long f(long x) {\n        return x;\n    }\n}"
    made = join(java, f"```java\n{whole}\n```")
    assert made.startswith("import java.util.*;\nclass Problem {") and made.count("{") == made.count("}"), made
    made = join(java, "```java\n" + whole[:-2] + "\n    public static void main(String[] a) { f(1); }\n}\n```")
    assert made.count("{") == made.count("}") == 3 and "f(1)" not in made, made
    go = {"id": "c", "language": "go_test.go", "prompt": "package f_test\n\nimport (\n    \"testing\"\n    \"fmt\"\n)\n\nfunc f() int {\n", "tests": "func TestF(t *testing.T) {}\n"}
    made = join(go, "```go\npackage main\n\nimport \"sort\"\n\nfunc f() int {\n\treturn 1\n}\n```")
    assert made.startswith('package f_test\n\nimport (\n    "fmt"\n    "sort"\n    "testing"\n)') and made.count("import") == 1, made
    php = {"id": "d", "language": "php", "prompt": "<?php\nfunction add($x) {\n", "tests": "function candidate(...$args) {\n    return add(...$args);\n}\n"}
    made = join(php, "```php\n<?php\nfunction add($x) {\n    return $x;\n}\n?>\n```")  # tests after a closing tag never run
    assert "?>" not in made and made == "<?php\nfunction add($x) {\n    return $x;\n}\n" + php["tests"], made
    bash = {"id": "e", "language": "sh", "prompt": "#!/bin/bash\nadd() {\n", "tests": "}\n\ncandidate() {\n    add \"$@\"\n}\n"}
    for after in ("", "\n\nadd \"$@\"", "\n\nadd 1 2\necho done", "\n# done"):  # an example call must not leave a second bracket
        made = join(bash, "```bash\nadd() {\n    echo $(($1 + $2))\n}" + after + "\n```")
        assert made == "add() {\n    echo $(($1 + $2))\n" + bash["tests"], made
    assert len(spread(list(range(161)), 80)) == 80 and spread([1, 2], 5) == [1, 2] and set(ADD) == set(LANGS)
    with tempfile.TemporaryDirectory() as d:
        for i, status in (("x", "OK"), ("y", "SyntaxError"), ("z", None)):
            write_answer(d, "rs", dict(rust, id=i), "```\nfn add() {}\n```")
            if status:
                with open(os.path.join(d, "rs", i + ".results.json"), "w") as f:
                    json.dump({"results": [{"status": status, "exit_code": 0 if status == "OK" else 1, "stdout": "", "stderr": "note\nerror: no"}]}, f)
        lines = score_lines(results(d), "m")
        assert lines == ["LANGBENCH model=m languages 1/25 mean 50.0%", "LANG rs Rust 1/2 50% NOT RUN 1", "    y: error: no"], lines
        write_answer(d, "php", dict(php, id="x"), "```\n<?php\n```")  # asked, never run: no share, and not in the mean
        lines = score_lines(results(d), "m")
        assert lines[:2] == ["LANGBENCH model=m languages 1/25 mean 50.0%", "LANG php PHP 0/0 NOT RUN 1"], lines
    print("lang_bench ok")


def main():
    """Ask, run Plank, score, smoke or check."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    for flag in ("--ask", "--here", "--score", "--smoke", "--smoke-read"):
        ap.add_argument(flag, default="")
    ap.add_argument("--url", default=coder40.code_cli.LLM_URL)
    ap.add_argument("--model", default=coder40.code_cli.MODEL)
    ap.add_argument("--out", default="lang-out")
    ap.add_argument("--per", type=int, default=PER, help="problems a language; fewer is a trial, not a score")
    ap.add_argument("--no-card", action="store_true", help="Plank from memory: what training put there")
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    if a.check:
        return check()
    if a.score:
        return print("\n".join(score_lines(results(a.score), a.model)))
    if a.smoke_read:
        return sys.exit(1 if smoke_read(a.smoke_read) else 0)
    if not os.environ.get("CI"):
        sys.exit("lang_bench runs model-written code: only in CI (CI set). Not here.")
    if a.smoke:
        return smoke(a.smoke)
    if a.here:
        return run_here(a.here)
    coder40.code_cli.LLM_URL, coder40.code_cli.MODEL = a.url, a.model
    ask(a.ask, a.out, card=not a.no_card, per=a.per)


if __name__ == "__main__":
    main()
