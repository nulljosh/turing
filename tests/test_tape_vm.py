"""Tape: the same programs, and the same mistakes, put to both compilers (scripts/tape_boot.py in Python and
web/tape/compiler.tape on Tape's own machine), and what the programs print on app/tape_vm.py."""
import glob
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
sys.path.insert(0, os.path.join(REPO, "scripts"))
import tape_boot  # noqa: E402
import tape_vm  # noqa: E402

# (program, what it is given to read, what it writes)
PROGRAMS = [
    (b"fn main() { putn(2 + 3 * 4) putc(' ') putn((2 + 3) * 4) }", b"", b"14 20"),
    (b"fn main() { putn(-7 / 2) putc(' ') putn(-7 % 2) }", b"", b"-3 -1"),
    (b"fn main() { putn(900000000 + 900000000 + 900000000) }", b"", b"-1594967296"),
    (b"fn twice(n) { return n * 2 }\nfn main() { putn(twice(twice(5))) }", b"", b"20"),
    (b"fn fact(n) { if n < 2 { return 1 } return n * fact(n - 1) }\nfn main() { putn(fact(10)) }", b"", b"3628800"),
    (b"var total = 5\nfn add(n) { total = total + n }\nfn main() { add(2) add(3) putn(total) }", b"", b"10"),
    (b"fn main() { var i = 0 while 1 { i = i + 1 if i == 3 { continue } if i > 5 { break } putn(i) } }", b"", b"1245"),
    (b"fn main() { var c = getc() while c >= 0 { putc(c + 1) c = getc() } }", b"HAL", b"IBM"),
    (b"fn main() { var a = alloc(3) a[0] = 7 a[2] = a[0] * a[0] putn(a[2]) puts(\"!\\n\") }", b"", b"49!\n"),
    (b"fn yes() { puts(\"y\") return 1 }\nfn main() { if 0 and yes() { } if 1 or yes() { } putn(not 0) }", b"", b"1"),
    (b"fn main() { putn(1) exit(0) putn(2) }", b"", b"1"),
]

# (program, the line it goes wrong on, words the message has)
MISTAKES = [
    (b"", 1, "no function named main"),
    (b"fn main() { putn(x) }", 1, "no variable named x"),
    (b"fn main() {\n  nothing()\n}", 2, "no function named nothing"),
    (b"fn main() { putn(1, 2) }", 1, "wrong number of arguments"),
    (b"fn main() { exit() }", 1, "wrong number of arguments"),
    (b"fn main() { 1 = 2 }", 1, "given a value"),
    (b"fn main() { break }", 1, "inside a loop"),
    (b"fn main() { puts(\"open) }", 1, "closing quote"),
    (b"fn main() {", 1, "closing }"),
    (b"fn main() { putn(@) }", 1, "means nothing here"),
    (b"fn main() { putn(1000000000) }", 1, "does not fit"),
]


def refusal(compile_it, source):
    """What a compiler says about a program it will not compile."""
    try:
        compile_it(source)
    except tape_boot.TapeError as e:
        return str(e).strip()
    raise AssertionError(f"compiled: {source!r}")


def main():
    """Run every case through both compilers."""
    with open(tape_boot.BINARY, "rb") as f:
        compiler = f.read()

    def by_tape(source):
        """A program's bytes from the compiler written in Tape."""
        return tape_boot.compile_tape(compiler, source)[0]

    for source, given, want in PROGRAMS:
        binary = tape_boot.compile_host(source)
        assert by_tape(source) == binary, source
        result = tape_vm.run(binary, given)
        assert (result.output, result.error) == (want, ""), (source, result.output, result.error)

    for source, line, words in MISTAKES:
        said = refusal(tape_boot.compile_host, source)
        assert said.startswith(f"line {line}: ") and words in said, (source, said)
        assert refusal(by_tape, source) == said, (source, said, refusal(by_tape, source))

    examples = sorted(glob.glob(os.path.join(REPO, "web", "tape", "*.tape")))
    for path in examples:
        if path == tape_boot.SOURCE:
            continue
        with open(path, "rb") as f:
            source = f.read()
        binary = tape_boot.compile_host(source)
        assert by_tape(source) == binary, path
        result = tape_vm.run(binary)
        assert not result.error and (result.output or any(result.pixels)), (path, result.error)

    print(f"tape ok: {len(PROGRAMS)} programs, {len(MISTAKES)} mistakes, {len(examples) - 1} examples, both compilers")


if __name__ == "__main__":
    main()
