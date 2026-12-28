"""Practice in every language: public contest problems answered in Rust, Haskell, Ada, Plank and the rest, kept when right.

Every coder round until now learned Python and a little JavaScript. A contest problem (deepmind/code_contests, train split,
CC BY 4.0, read by training/practice.py) reads standard input and prints, so its own tests judge a program in any language
and nothing has to be translated. She answers, the compiler and the tests decide, and only right answers are learned: no
teacher's words. Plank is the one language no base model has seen, so she is asked with its card (app/plank_card.py) in
front and learns her right answers without it, until she knows it by heart.

TOOLS says how each language is installed (Ubuntu 22.04, what Kaggle runs), built and run. Standard library only at import;
training/kaggle/track.py puts this file above practice.py in the practice kernel.

    python3 training/lang_rows.py --check            # no network, no compilers
    python3 training/lang_rows.py --live [rs hs]     # CI only: install the compilers, one right and one wrong program each
"""
import contextlib
import io
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile

BUILD_SECONDS, PROGRAM_SECONDS, LANG_CASES = 90, 10, 6
BIG = "/opt/langs"  # compilers that come as an archive and not from apt
ARCHIVES = {  # code: (address, the folder its programs are in)
    "jl": ("https://julialang-s3.julialang.org/bin/linux/x64/1.10/julia-1.10.5-linux-x86_64.tar.gz", "julia-1.10.5/bin"),
    "swift": ("https://download.swift.org/swift-5.10.1-release/ubuntu2204/swift-5.10.1-RELEASE/swift-5.10.1-RELEASE-ubuntu22.04.tar.gz",
              "swift-5.10.1-RELEASE-ubuntu22.04/usr/bin"),
    "dart": ("https://storage.googleapis.com/dart-archive/channels/stable/release/3.5.4/sdk/dartsdk-linux-x64-release.zip", "dart-sdk/bin"),
    "plank": ("https://github.com/nulljosh/plank/releases/download/v70.0.0/plank-70.0.0.tar.gz", "plank-70.0.0")}
TOOLS = {  # code: (name, apt packages, file name, build steps or None, run). Each step is one plain program, never a shell line (law 17)
    "adb": ("Ada", "gnat", "main.adb", ["gnatmake -q -gnat2012 main.adb -o prog"], "./prog"),
    "c": ("C", "gcc", "main.c", ["gcc -O1 -w main.c -o prog -lm"], "./prog"),
    "clj": ("Clojure", "clojure", "main.clj", None, "clojure main.clj"),
    "cpp": ("C++", "g++", "main.cpp", ["g++ -O1 -w -std=c++17 main.cpp -o prog"], "./prog"),
    "cs": ("C#", "mono-mcs mono-runtime libmono-system-core4.0-cil libmono-system-numerics4.0-cil", "main.cs",
           ["mcs -r:System.Numerics -out:prog.exe main.cs"], "mono prog.exe"),
    "d": ("D", "ldc", "main.d", ["ldc2 -O1 -of=prog main.d"], "./prog"),
    "dart": ("Dart", "unzip", "main.dart", None, "dart main.dart"),
    "elixir": ("Elixir", "elixir", "main.exs", None, "elixir main.exs"),
    "go": ("Go", "golang-go", "main.go", ["go build -o prog main.go"], "./prog"),
    "hs": ("Haskell", "ghc", "main.hs", ["ghc -v0 -O1 main.hs -o prog"], "./prog"),
    "java": ("Java", "default-jdk-headless", "Main.java", ["javac -nowarn Main.java"], "java -Xss64m Main"),
    "jl": ("Julia", "", "main.jl", None, "julia --startup-file=no -O1 main.jl"),
    "js": ("JavaScript", "nodejs", "main.js", None, "node main.js"),
    "lua": ("Lua", "lua5.3", "main.lua", None, "lua5.3 main.lua"),
    "ml": ("OCaml", "ocaml-nox", "main.ml", ["ocamlfind ocamlopt -w -a -package str -linkpkg main.ml -o prog"], "./prog"),
    "php": ("PHP", "php-cli", "main.php", None, "php main.php"),
    "pl": ("Perl", "perl", "main.pl", None, "perl main.pl"),
    "plank": ("Plank", "clang-15 make", "main.pk", ["plank build main.pk"], "./main"),
    "r": ("R", "r-base-core", "main.R", None, "Rscript main.R"),
    "rb": ("Ruby", "ruby", "main.rb", None, "ruby main.rb"),
    "rkt": ("Racket", "racket", "main.rkt", None, "racket main.rkt"),
    "rs": ("Rust", "rustc", "main.rs", ["rustc -A warnings -O main.rs -o prog"], "./prog"),
    "scala": ("Scala", "scala default-jdk-headless", "main.scala", ["scalac -nowarn main.scala"], "scala {main}"),
    "sh": ("Bash", "bash", "main.sh", None, "bash main.sh"),
    "swift": ("Swift", "binutils libc6-dev libcurl4 libedit2 libgcc-11-dev libpython3.10 libsqlite3-0 libstdc++-11-dev libxml2 libz3-dev",
              "main.swift", ["swiftc -O -suppress-warnings main.swift -o prog"], "./prog"),
    "ts": ("TypeScript", "nodejs npm", "main.ts", ["tsc --target es2020 --module commonjs --skipLibCheck main.ts"], "node main.js")}
BUILT_IF = {"ts": "main.js"}  # tsc writes the program even when it complains about a type: the tests judge it, not the checker
EXTRA_APT = {"ml": "ocaml-findlib"}
LANG_WEIGHTS = {c: 1 for c in TOOLS if c != "js"} | {"plank": 4}  # how often each is practised; JavaScript has a kind of its own
LANG_ASKS = ("{task}\n\nWrite a whole {name} program for this: it reads standard input and prints the answer.",
             "Solve this in {name}. Read from standard input, print to standard output.\n\n{task}",
             "Write this program in {name}.\n\n{task}")
SUM = {  # "add up the whole numbers on the input", a right answer in each: does the toolchain work?
    "adb": "with Ada.Text_IO; use Ada.Text_IO;\nwith Ada.Integer_Text_IO; use Ada.Integer_Text_IO;\nprocedure Main is\n   A, B : Integer;\nbegin\n   Get (A);\n   Get (B);\n   Put_Line (Integer'Image (A + B));\nend Main;",
    "c": "#include <stdio.h>\nint main(void) { int a, b; scanf(\"%d %d\", &a, &b); printf(\"%d\\n\", a + b); return 0; }",
    "clj": "(let [[a b] (map #(Long/parseLong %) (clojure.string/split (read-line) #\" \"))] (println (+ a b)))",
    "cpp": "#include <iostream>\nint main() { long a, b; std::cin >> a >> b; std::cout << a + b << \"\\n\"; }",
    "cs": "using System;\nusing System.Linq;\nclass P { static void Main() { var x = Console.ReadLine().Split(' ').Select(int.Parse).ToArray(); Console.WriteLine(x[0] + x[1]); } }",
    "d": "import std.stdio;\nvoid main() { long a, b; readf(\" %d %d\", &a, &b); writeln(a + b); }",
    "dart": "import 'dart:io';\nvoid main() { final x = stdin.readLineSync()!.split(' ').map(int.parse).toList(); print(x[0] + x[1]); }",
    "elixir": "[a, b] = IO.gets(\"\") |> String.split() |> Enum.map(&String.to_integer/1)\nIO.puts(a + b)",
    "go": "package main\n\nimport \"fmt\"\n\nfunc main() {\n\tvar a, b int\n\tfmt.Scan(&a, &b)\n\tfmt.Println(a + b)\n}",
    "hs": "main :: IO ()\nmain = do\n  [a, b] <- map read . words <$> getContents\n  print (a + b :: Int)",
    "java": "import java.util.*;\npublic class Main { public static void main(String[] args) { Scanner s = new Scanner(System.in); System.out.println(s.nextInt() + s.nextInt()); } }",
    "jl": "a, b = parse.(Int, split(readline()))\nprintln(a + b)",
    "js": "const [a, b] = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\nconsole.log(a + b);",
    "lua": "local a, b = io.read('n', 'n')\nprint(a + b)", "ml": "let () = Scanf.scanf \" %d %d\" (fun a b -> print_int (a + b))",
    "php": "<?php\n[$a, $b] = explode(' ', trim(fgets(STDIN)));\necho $a + $b, \"\\n\";", "pl": "my ($a, $b) = split ' ', <STDIN>;\nprint $a + $b, \"\\n\";",
    "plank": "fn main() {\n  let xs = input().split().map(fn(w) => int(w))\n  print(xs[0] + xs[1])\n}",
    "r": "x <- scan(file(\"stdin\"), quiet = TRUE)\ncat(x[1] + x[2], \"\\n\")", "rb": "a, b = gets.split.map(&:to_i)\nputs a + b",
    "rkt": "#lang racket\n(define a (read))\n(define b (read))\n(displayln (+ a b))",
    "rs": "use std::io;\nfn main() {\n    let mut s = String::new();\n    io::stdin().read_line(&mut s).unwrap();\n    let x: Vec<i64> = s.split_whitespace().map(|w| w.parse().unwrap()).collect();\n    println!(\"{}\", x[0] + x[1]);\n}",
    "scala": "object Main { def main(args: Array[String]): Unit = { val x = scala.io.StdIn.readLine().split(\" \").map(_.toInt); println(x(0) + x(1)) } }",
    "sh": "read a b\necho $((a + b))", "swift": "let x = readLine()!.split(separator: \" \").map { Int($0)! }\nprint(x[0] + x[1])",
    "ts": "declare var require: any;\nconst [a, b]: number[] = require('fs').readFileSync(0, 'utf8').trim().split(/\\s+/).map(Number);\nconsole.log(a + b);"}


def lang_env():
    """The environment programs are built and run in: the archives' folders on PATH, a home of their own, no secrets."""
    paths = [os.path.join(BIG, ARCHIVES[c][1]) for c in ("plank", "dart", "jl", "swift")] + [os.environ.get("PATH", "/usr/bin:/bin")]
    return {"PATH": ":".join(paths), "LANG": "C.UTF-8", "GOCACHE": "/tmp/go-cache", "GOFLAGS": "-mod=mod", "GO111MODULE": "off"}


def lang_step(args, **kw):
    """'' when this install step ran and ended well, else why not in a line. It never raises: a mirror that is down or
    slow costs one language, not the whole round."""
    try:
        p = subprocess.run(args, **kw)
    except (OSError, subprocess.SubprocessError) as e:
        return f"{args[0]} did not run: {e}"[:300]
    return f"{args[0]} ended with {p.returncode}" if p.returncode else ""


def lang_install(codes):
    """Install the compilers of these languages; returns those whose own right answer passes and whose wrong one does not.
    A download, unpack, make or npm step that fails or runs out of time is noted and the language is dropped by its proof."""
    apt = sorted({p for c in codes for p in (TOOLS[c][1] + " " + EXTRA_APT.get(c, "")).split()})
    quiet = dict(stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    env = dict(os.environ, DEBIAN_FRONTEND="noninteractive")
    lang_step(["apt-get", "update", "-qq"], env=env, timeout=300, **quiet)
    if lang_step(["apt-get", "install", "-qq", "-y", "--no-install-recommends", "curl", "ca-certificates", *apt], env=env, timeout=1500, **quiet):
        for p in apt:  # one missing package must not cost the others
            lang_step(["apt-get", "install", "-qq", "-y", "--no-install-recommends", p], env=env, timeout=600, **quiet)
    failed = {}  # code: the install step that went wrong, said beside its failed proof
    try:
        os.makedirs(BIG, exist_ok=True)
    except OSError as e:
        failed = {c: f"no folder for it: {e}" for c in codes if c in ARCHIVES}
    for code in [c for c in codes if c in ARCHIVES and c not in failed]:
        url = ARCHIVES[code][0]
        packed = os.path.join(BIG, "packed")
        unpack = ["unzip", "-q", "-o", packed, "-d", BIG] if url.endswith(".zip") else ["tar", "-xzf", packed, "-C", BIG]
        why = lang_step(["curl", "-fsSL", "-o", packed, url], timeout=900) or lang_step(unpack, timeout=900)
        if why:
            failed[code] = why
        if os.path.exists(packed):  # a download that failed wrote nothing
            os.remove(packed)
    if "plank" in codes and "plank" not in failed:
        home = os.path.join(BIG, ARCHIVES["plank"][1])  # first on PATH, so this clang is the one Plank finds: Ubuntu 22.04's own is too old
        try:
            if shutil.which("clang-15") and not os.path.lexists(os.path.join(home, "clang")):
                os.symlink(shutil.which("clang-15"), os.path.join(home, "clang"))
        except OSError as e:
            failed["plank"] = f"no clang beside it: {e}"
        why = lang_step(["make"], cwd=home, env=lang_env(), timeout=300, **quiet)
        if why:
            failed["plank"] = why
    if "ts" in codes:
        why = lang_step(["npm", "install", "-g", "--silent", "typescript@4.9.5"], timeout=300, **quiet)
        if why:
            failed["ts"] = why
    good = []
    for code in codes:
        case = [["19 23\n", "42\n"]]
        said = lang_run(code, SUM[code], case)
        if said == "" and lang_run(code, re.sub(r"\+(?=[ )]|$| *b| *\$b)", "-", SUM[code]), case) != "":
            good.append(code)
        else:
            why = f" (install: {failed[code]})" if code in failed else ""
            print(f"LANGS {code} does not work here: {said[:300] or 'a wrong answer passed'}{why}", flush=True)
    return good


def lang_run(code, program, cases):
    """'' when program passes every [input, output] case, else what went wrong in a line or two."""
    _, _, name, build, run = TOOLS[code]
    with tempfile.TemporaryDirectory() as d:
        env = dict(lang_env(), HOME=d, TMPDIR=d)
        if code == "java":  # the file is Main.java whatever the public class is called
            program = re.sub(r"\bpublic\s+((?:final )?class)", r"\1", program)
            mains = re.findall(r"^class (\w+)[^{]*\{(?=(?:(?!^class ).)*?static void main)", program, re.M | re.S)
            run = run.replace("Main", mains[-1]) if mains else run
        if code == "scala":
            mains = re.findall(r"^object (\w+)", program, re.M)
            run = run.format(main=mains[-1] if mains else "Main")
        with open(os.path.join(d, name), "w") as f:
            f.write(program + "\n")
        try:
            for step in build or []:
                p = subprocess.run(step.split(), cwd=d, env=env, capture_output=True, text=True, errors="replace", stdin=subprocess.DEVNULL, timeout=BUILD_SECONDS)
                if p.returncode and not (code in BUILT_IF and os.path.exists(os.path.join(d, BUILT_IF[code]))):
                    return "does not build: " + (p.stderr + p.stdout).strip()[:600]
            for given, wanted in cases:
                p = subprocess.run(run.split(), cwd=d, env=env, capture_output=True, text=True, errors="replace", input=given, timeout=PROGRAM_SECONDS)
                if p.returncode:
                    return "stopped: " + (p.stderr or p.stdout).strip()[:600]
                if p.stdout.split() != wanted.split():
                    return f"printed {p.stdout.strip()[:100]!r}, not {wanted.strip()[:100]!r}"
        except subprocess.TimeoutExpired:
            return "ran out of time"
        except OSError as e:
            return f"could not start: {e}"
    return ""


def lang_task(task, code):
    """A contest task as one in this language, with its first LANG_CASES tests: each costs a start of the language."""
    return dict(task, id=f"{code}/{task['id']}", kind="lang", lang=code, cases=task["cases"][:LANG_CASES])


def lang_deal(codes, n, rng, weights=None):
    """n languages from codes, shuffled, each as often as its weight says. Empty when no compiler works."""
    weights = weights or LANG_WEIGHTS
    codes = [c for c in codes if c in weights]
    total = sum(weights[c] for c in codes)
    turns = [c for c in codes for _ in range(round(n * weights[c] / total))]
    rng.shuffle(turns)
    return turns


def lang_dress(task, i, card):
    """Task i with the chat she is asked and the chat she learns from. Only Plank's differ: its card is there when she is
    asked and gone when she learns, so the language ends up in her and not in the question."""
    text = random.Random(i).choice(LANG_ASKS).format(name=TOOLS[task["lang"]][0], task=task["task"])
    user = [{"role": "user", "content": text}]
    if task["lang"] != "plank":
        return dict(task, plan=False, ask=user, learn=user)
    return dict(task, plan=False, ask=[{"role": "system", "content": card}] + user, learn=user)


def lang_check():
    """The tables and the chats; no compiler needed."""
    assert set(SUM) == set(TOOLS) and all(c in TOOLS for c in ARCHIVES), set(SUM) ^ set(TOOLS)
    task = {"id": "contest/A", "kind": "contest", "task": "Add them.", "cases": [["1 2", "3"]]}
    rust, plank = lang_dress(lang_task(task, "rs"), 0, "CARD"), lang_dress(lang_task(task, "plank"), 0, "CARD")
    assert "Rust" in rust["ask"][0]["content"] and rust["ask"] == rust["learn"] and rust["id"] == "rs/contest/A"
    assert plank["ask"][0]["content"] == "CARD" and len(plank["learn"]) == 1
    turns = lang_deal(["rs", "plank", "js"], 100, random.Random(0))
    assert (turns.count("plank"), turns.count("rs"), turns.count("js")) == (80, 20, 0) and lang_deal([], 5, random.Random(0)) == []
    if shutil.which("bash") and shutil.which("perl"):
        assert lang_run("sh", SUM["sh"], [["1 2\n", "3\n"], ["5 5\n", "10"]]) == "" and lang_run("pl", SUM["pl"], [["1 2\n", "3\n"]]) == ""
        assert lang_run("sh", "echo 4", [["1 2\n", "3\n"]]) == "printed '4', not '3'" and lang_run("sh", "exit 3", [["", ""]]).startswith("stopped")
    g = globals()
    kept = {k: g[k] for k in ("BIG", "lang_step", "lang_run")}
    try:  # a build that fails says so, and a mirror that is down drops the language without stopping the round
        TOOLS["no"] = ("No", "", "main.no", [sys.executable + " -c raise(SystemExit('bad-line'))"], sys.executable + " -c pass")
        assert lang_run("no", "x", [["", ""]]) == "does not build: bad-line", lang_run("no", "x", [["", ""]])
        assert lang_step([sys.executable, "-c", "pass"]) == "" and "ended with 3" in lang_step([sys.executable, "-c", "raise SystemExit(3)"])
        assert "did not run" in lang_step(["no-such-program-here"]) and "did not run" in lang_step([sys.executable, "-c", "import time; time.sleep(9)"], timeout=0.2)
        with tempfile.TemporaryDirectory() as d:
            steps = []
            g.update(BIG=os.path.join(d, "langs"), lang_run=lambda code, program, cases: "could not start: none here",
                     lang_step=lambda args, **kw: steps.append(args[0]) or ("mirror down" if args[0] == "curl" else ""))
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                assert lang_install(["dart", "rb"]) == [] and steps.count("curl") == 1 and "unzip" not in steps, steps
            assert "LANGS dart does not work here" in said.getvalue() and "(install: mirror down)" in said.getvalue(), said.getvalue()
    finally:
        g.update(kept)
        del TOOLS["no"]
    print("lang_rows ok")


if __name__ == "__main__":
    if "--live" in sys.argv:
        if not (os.environ.get("CI") or os.environ.get("KAGGLE_KERNEL_RUN_TYPE")):
            sys.exit("installs compilers: only on Kaggle or in CI")
        asked = [a for a in sys.argv[1:] if a in TOOLS] or list(TOOLS)
        ready = lang_install(asked)
        print(f"LANGS {len(ready)}/{len(asked)} ready: {' '.join(ready)}")
        sys.exit(0 if ready == asked else 1)
    lang_check() if "--check" in sys.argv else sys.exit(__doc__)
