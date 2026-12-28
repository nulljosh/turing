"""Builds Tape's compiler and proves it. Tape's compiler is written in Tape (web/tape/compiler.tape), so something else has
to compile it the first time: `Compiler` here is that something, the same one-pass compiler written again in Python.

The proof is the one GCC uses on itself, three stages:

    stage 1   this file's Python compiler compiles compiler.tape
    stage 2   stage 1, running on Tape's machine (app/tape_vm.py), compiles compiler.tape
    stage 3   stage 2, running on Tape's machine, compiles compiler.tape

Stage 2 and stage 3 must be the same bytes. Stage 2 was built by a compiler that Python built; stage 3 by a compiler that
Tape built. If they are identical, the compiler has reached a fixed point: fed its own source it writes itself, and nothing
of the Python one is left in it. Stage 1 is checked against them too, which holds only while the two compilers write the
same instructions for compiler.tape. That catches drift in how they compile, but not in what they say about a mistake:
the compiler's own source has no mistakes in it. tests/test_tape_vm.py covers that, with programs and errors put to both.

    python3 scripts/tape_boot.py            # build, prove, and write web/tape/compiler.bin
    python3 scripts/tape_boot.py --check    # prove, and fail if the compiler.bin in the repo is not what the source builds
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import tape_vm  # noqa: E402
from tape_vm import (ADD, ALLOC, CALL, DIV, ENTER, EQ, EXIT, GE, GETC, GT, HALT, JMP, JZ, LE, LOAD, LOADG, LOADL, LT,  # noqa: E402
                     MOD, MUL, NE, NEG, NOT, PLOT, POP, PUSH, PUTC, PUTN, PUTS, RET, STORE, STOREG, STOREL, SUB)

SOURCE = os.path.join(REPO, "web", "tape", "compiler.tape")
BINARY = os.path.join(REPO, "web", "tape", "compiler.bin")
T_END, T_NUM, T_NAME, T_STR, T_EQ, T_NE, T_LE, T_GE = 0, 1, 2, 3, 200, 201, 202, 203
KEYWORDS = {"fn": 210, "var": 211, "if": 212, "else": 213, "while": 214, "return": 215, "break": 216, "continue": 217,
            "and": 218, "or": 219, "not": 220}
K_FN, K_VAR, K_IF, K_ELSE, K_WHILE, K_RETURN, K_BREAK, K_CONTINUE, K_AND, K_OR, K_NOT = KEYWORDS.values()
BUILTINS = {"getc": GETC, "putc": PUTC, "putn": PUTN, "puts": PUTS, "plot": PLOT, "alloc": ALLOC, "exit": EXIT}
STRBASE, MAX_CODE, MAX_DATA, MAX_NAMES, MAX_FIXES = tape_vm.GLOBALS, 200000, 60000, 512, 20000
PUNCTUATION = b"(){}[],=<>+-*/%"


class TapeError(Exception):
    """A program that does not compile. The message is "line N: why", the words compiler.tape writes after its "!"."""


def is_letter(c):
    """True for a letter or an underscore."""
    return 97 <= c <= 122 or 65 <= c <= 90 or c == 95


def is_digit(c):
    """True for 0 to 9."""
    return 48 <= c <= 57


class Compiler:
    """compiler.tape in Python, function for function and in the same order, so both write the same bytes."""

    def __init__(self, text):
        """Start at the top of a program's text."""
        self.src = list(text) + [0, 0]  # two cells of nothing after the end, so looking one character ahead is safe
        self.srclen, self.pos, self.line = len(text), 0, 1
        self.tok = self.tokval = self.toklen = self.toknl = 0
        self.code, self.data = [], []
        self.funcs = {}  # name: [address, parameters]
        self.globs = []  # [name, starting value]; a global's place in the list is its cell
        self.locals = []  # [name, slot], newer ones hiding older ones
        self.nslots = self.maxslots = 0
        self.fixes = []  # (where in the code, name, arguments given, line) for every call
        self.lv = self.looptop = self.breaks = self.inloop = 0

    def fail(self, msg):
        """Stop with the line the reading has got to."""
        raise TapeError(f"line {self.line}: {msg}")

    def name(self, start, length):
        """A piece of the source as text."""
        return bytes(self.src[start:start + length]).decode("latin-1")

    def emit(self, *words):
        """Write instructions."""
        for word in words:
            if len(self.code) >= MAX_CODE:
                self.fail("the program is too big")
            self.code.append(word)

    def add_data(self, c):
        """One character of a string literal."""
        if len(self.data) >= MAX_DATA:
            self.fail("too much text in strings")
        self.data.append(c)

    def escape(self):
        """The character a backslash stands in front of."""
        c = self.src[self.pos]
        self.pos += 1
        return {110: 10, 116: 9, 48: 0}.get(c, c)

    def next(self):
        """Read the next token."""
        src = self.src
        self.toknl = 0
        while self.pos < self.srclen:
            c = src[self.pos]
            if c == 10:
                self.toknl = 1
                self.line += 1
                self.pos += 1
            elif c in (32, 9, 13):
                self.pos += 1
            elif c == 35:
                while self.pos < self.srclen and src[self.pos] != 10:
                    self.pos += 1
            else:
                break
        if self.pos >= self.srclen:
            self.tok = T_END
            return
        c = src[self.pos]
        if is_digit(c):
            n = 0
            while is_digit(src[self.pos]):
                if n >= 100000000:
                    self.fail("a number this big does not fit")
                n = n * 10 + src[self.pos] - 48
                self.pos += 1
            self.tok, self.tokval = T_NUM, n
        elif is_letter(c):
            start = self.pos
            while is_letter(src[self.pos]) or is_digit(src[self.pos]):
                self.pos += 1
            self.tokval, self.toklen = start, self.pos - start
            self.tok = KEYWORDS.get(self.name(start, self.toklen), T_NAME)
        elif c == 39:
            v = src[self.pos + 1]
            self.pos += 2
            if v == 92:
                v = self.escape()
            if src[self.pos] != 39:
                self.fail("a character needs a closing quote")
            self.pos += 1
            self.tok, self.tokval = T_NUM, v
        elif c == 34:
            self.pos += 1
            self.tok, self.tokval = T_STR, STRBASE + len(self.data)
            while src[self.pos] != 34:
                if self.pos >= self.srclen or src[self.pos] == 10:
                    self.fail("a string needs a closing quote")
                ch = src[self.pos]
                self.pos += 1
                if ch == 92:
                    ch = self.escape()
                self.add_data(ch)
            self.pos += 1
            self.add_data(0)
        else:
            two = {61: T_EQ, 33: T_NE, 60: T_LE, 62: T_GE}.get(c, 0) if src[self.pos + 1] == 61 else 0
            if two:
                self.pos += 2
                self.tok = two
            elif c in PUNCTUATION:
                self.pos += 1
                self.tok = c
            else:
                self.fail("this character means nothing here")

    def expect(self, kind, what):
        """The token must be this kind; read past it."""
        if self.tok != ord(kind):
            self.fail(what)
        self.next()

    def find_local(self, name):
        """The slot of a local variable, or -1."""
        for other, slot in reversed(self.locals):
            if other == name:
                return slot
        return -1

    def find_global(self, name):
        """The cell of a global variable, or -1."""
        for i, (other, _) in enumerate(self.globs):
            if other == name:
                return i
        return -1

    def add_local(self, name):
        """A new local variable in the next free slot."""
        if len(self.locals) >= MAX_NAMES:
            self.fail("too many variables in one function")
        self.locals.append([name, self.nslots])
        self.nslots += 1
        self.maxslots = max(self.maxslots, self.nslots)

    def call(self, name):
        """A call: the name has been read and the token is its opening bracket."""
        at = self.line  # the reading runs one token ahead, so by the closing bracket it may be on the next line
        self.next()
        n = 0
        if self.tok != ord(")"):
            self.expr()
            n = 1
            while self.tok == ord(","):
                self.next()
                self.expr()
                n += 1
        self.expect(")", "expected ) after the arguments")
        op = BUILTINS.get(name, 0)
        if op:
            if n != (0 if op == GETC else 3 if op == PLOT else 1):
                self.line = at
                self.fail("wrong number of arguments for " + name)
            self.emit(op)
        else:
            if len(self.fixes) >= MAX_FIXES:
                self.fail("too many calls")
            self.fixes.append((len(self.code) + 1, name, n, at))
            self.emit(CALL, 0, n)
        self.lv = 0

    def primary(self):
        """A number, a string, a bracketed expression, a call or a variable."""
        self.lv = 0
        if self.tok in (T_NUM, T_STR):
            self.emit(PUSH, self.tokval)
            self.next()
            return
        if self.tok == ord("("):
            self.next()
            self.expr()
            self.expect(")", "expected )")
            self.lv = 0
            return
        if self.tok != T_NAME:
            self.fail("expected a value here")
        name = self.name(self.tokval, self.toklen)
        self.next()
        if self.tok == ord("(") and self.toknl == 0:
            self.call(name)
            return
        slot = self.find_local(name)
        if slot >= 0:
            self.emit(LOADL, slot)
            self.lv = 1
            return
        slot = self.find_global(name)
        if slot >= 0:
            self.emit(LOADG, slot)
            self.lv = 2
            return
        self.fail("no variable named " + name)

    def postfix(self):
        """a[i] is the cell i places along the tape from a."""
        self.primary()
        while self.tok == ord("[") and self.toknl == 0:
            self.next()
            self.expr()
            self.expect("]", "expected ]")
            self.emit(ADD, LOAD)
            self.lv = 3

    def unary(self):
        """A minus sign in front."""
        if self.tok == ord("-"):
            self.next()
            self.unary()
            self.emit(NEG)
            self.lv = 0
        else:
            self.postfix()

    def binary(self, operand, ops):
        """operand (op operand)* for the given {token: instruction}."""
        operand()
        while self.tok in ops:
            op = ops[self.tok]
            self.next()
            operand()
            self.emit(op)
            self.lv = 0

    def term(self):
        """Times, divided by, remainder."""
        self.binary(self.unary, {ord("*"): MUL, ord("/"): DIV, ord("%"): MOD})

    def sum(self):
        """Plus and minus."""
        self.binary(self.term, {ord("+"): ADD, ord("-"): SUB})

    def compare(self):
        """One comparison at most: a < b < c is not Tape."""
        self.sum()
        op = {T_EQ: EQ, T_NE: NE, ord("<"): LT, T_LE: LE, ord(">"): GT, T_GE: GE}.get(self.tok, 0)
        if op:
            self.next()
            self.sum()
            self.emit(op)
            self.lv = 0

    def negation(self):
        """not in front of a comparison."""
        if self.tok == K_NOT:
            self.next()
            self.negation()
            self.emit(NOT)
            self.lv = 0
        else:
            self.compare()

    def both(self):
        """a and b: b is only worked out when a is true."""
        self.negation()
        code = self.code
        while self.tok == K_AND:
            self.next()
            first = len(code) + 1
            self.emit(JZ, 0)
            self.negation()
            second = len(code) + 1
            self.emit(JZ, 0, PUSH, 1)
            done = len(code) + 1
            self.emit(JMP, 0)
            code[first] = code[second] = len(code)
            self.emit(PUSH, 0)
            code[done] = len(code)
            self.lv = 0

    def expr(self):
        """a or b: b is only worked out when a is false."""
        self.both()
        code = self.code
        while self.tok == K_OR:
            self.next()
            first = len(code) + 1
            self.emit(JZ, 0, PUSH, 1)
            yes = len(code) + 1
            self.emit(JMP, 0)
            code[first] = len(code)
            self.both()
            second = len(code) + 1
            self.emit(JZ, 0, PUSH, 1)
            done = len(code) + 1
            self.emit(JMP, 0)
            code[second] = len(code)
            self.emit(PUSH, 0)
            code[yes] = code[done] = len(code)
            self.lv = 0

    def block(self):
        """Statements in braces. A variable made inside is gone at the end, and its slot is free again."""
        self.expect("{", "expected {")
        names, slots = len(self.locals), self.nslots
        while self.tok != ord("}"):
            if self.tok == T_END:
                self.fail("a block needs a closing }")
            self.statement()
        self.next()
        del self.locals[names:]
        self.nslots = slots

    def if_statement(self):
        """if, with else or else if after it."""
        code = self.code
        self.next()
        self.expr()
        skip = len(code) + 1
        self.emit(JZ, 0)
        self.block()
        if self.tok == K_ELSE:
            self.next()
            done = len(code) + 1
            self.emit(JMP, 0)
            code[skip] = len(code)
            if self.tok == K_IF:
                self.if_statement()
            else:
                self.block()
            code[done] = len(code)
        else:
            code[skip] = len(code)

    def while_statement(self):
        """A loop. Every break in it is a jump with a gap, chained through each other until the loop's end is known."""
        code = self.code
        self.next()
        old = self.looptop, self.breaks, self.inloop
        self.looptop, self.breaks, self.inloop = len(code), 0, 1
        self.expr()
        out = len(code) + 1
        self.emit(JZ, 0)
        self.block()
        self.emit(JMP, self.looptop)
        code[out] = len(code)
        while self.breaks:
            link = code[self.breaks]
            code[self.breaks] = len(code)
            self.breaks = link
        self.looptop, self.breaks, self.inloop = old

    def statement(self):
        """One statement. It leaves the stack as it found it."""
        code = self.code
        if self.tok == K_VAR:
            self.next()
            if self.tok != T_NAME:
                self.fail("expected a name after var")
            name = self.name(self.tokval, self.toklen)
            self.next()
            if self.tok == ord("="):
                self.next()
                self.expr()
            else:
                self.emit(PUSH, 0)
            self.add_local(name)
            self.emit(STOREL, self.nslots - 1)
        elif self.tok == K_IF:
            self.if_statement()
        elif self.tok == K_WHILE:
            self.while_statement()
        elif self.tok == K_RETURN:
            self.next()
            if self.tok == ord("}") or self.toknl == 1:
                self.emit(PUSH, 0)
            else:
                self.expr()
            self.emit(RET)
        elif self.tok in (K_BREAK, K_CONTINUE):
            if not self.inloop:
                self.fail("break and continue belong inside a loop")
            if self.tok == K_BREAK:
                self.emit(JMP, self.breaks)
                self.breaks = len(code) - 1
            else:
                self.emit(JMP, self.looptop)
            self.next()
        else:
            self.expr()
            if self.tok != ord("="):
                self.emit(POP)
                return
            # An assignment. The instructions just written fetch the value; take the fetch back off and store there instead.
            if self.lv == 0:
                self.fail("only a variable or a cell can be given a value")
            kind, slot = self.lv, 0
            if kind == 3:
                code.pop()
            else:
                slot = code[-1]
                del code[-2:]
            self.next()
            self.expr()
            self.emit(*{1: (STOREL, slot), 2: (STOREG, slot), 3: (STORE,)}[kind])

    def param(self):
        """One parameter of a function."""
        if self.tok != T_NAME:
            self.fail("expected a parameter's name")
        self.add_local(self.name(self.tokval, self.toklen))
        self.next()

    def function(self):
        """fn name(parameters) { ... }"""
        code = self.code
        self.next()
        if self.tok != T_NAME:
            self.fail("expected a name after fn")
        name = self.name(self.tokval, self.toklen)
        if name in BUILTINS:
            self.fail("this name is built in: " + name)
        if name in self.funcs:
            self.fail("two functions named " + name)
        if len(self.funcs) >= MAX_NAMES:
            self.fail("too many functions")
        self.next()
        self.expect("(", "expected ( after the function's name")
        self.locals, self.nslots, self.maxslots = [], 0, 0
        if self.tok != ord(")"):
            self.param()
            while self.tok == ord(","):
                self.next()
                self.param()
        self.expect(")", "expected ) after the parameters")
        self.funcs[name] = [len(code), self.nslots]
        params, room = self.nslots, len(code) + 1
        self.emit(ENTER, 0)
        self.block()
        self.emit(PUSH, 0, RET)
        code[room] = self.maxslots - params

    def global_variable(self):
        """var name, or var name = a plain number, outside any function."""
        self.next()
        if self.tok != T_NAME:
            self.fail("expected a name after var")
        name = self.name(self.tokval, self.toklen)
        if self.find_global(name) >= 0:
            self.fail("two global variables named " + name)
        if len(self.globs) >= STRBASE:
            self.fail("too many global variables")
        row = [name, 0]
        self.globs.append(row)
        self.next()
        if self.tok == ord("="):
            self.next()
            sign = 1
            if self.tok == ord("-"):
                sign = -1
                self.next()
            if self.tok != T_NUM:
                self.fail("a global variable starts as a plain number")
            row[1] = sign * self.tokval
            self.next()

    def finish(self):
        """Fill in every call, then write where the program starts: set the globals, call main, stop."""
        for where, name, given, line in self.fixes:
            self.line = line
            if name not in self.funcs:
                self.fail("no function named " + name)
            if self.funcs[name][1] != given:
                self.fail("wrong number of arguments for " + name)
            self.code[where] = self.funcs[name][0]
        if "main" not in self.funcs:
            self.fail("there is no function named main")
        if self.funcs["main"][1] != 0:
            self.fail("main takes no parameters")
        entry = len(self.code)
        for cell, (_, value) in enumerate(self.globs):
            if value != 0:
                self.emit(PUSH, value, STOREG, cell)
        self.emit(CALL, self.funcs["main"][0], 0, HALT)
        return entry

    def program(self):
        """The whole program's bytes."""
        self.next()
        while self.tok != T_END:
            if self.tok == K_FN:
                self.function()
            elif self.tok == K_VAR:
                self.global_variable()
            else:
                self.fail("expected fn or var here")
        entry = self.finish()
        return tape_vm.encode(entry, self.code, self.data)


def compile_host(text):
    """A program's bytes from its text, by the Python compiler. Raises TapeError."""
    return Compiler(text).program()


def compile_tape(compiler, text):
    """(a program's bytes, steps taken) from its text, by a compiled Tape compiler on Tape's machine. Raises TapeError."""
    result = tape_vm.run(compiler, text)
    if result.error:
        raise TapeError("the compiler stopped: " + result.error)
    if result.output[:1] == b"!":
        raise TapeError(result.output[1:].decode("latin-1"))
    return result.output, result.steps


def bootstrap(source):
    """(stage 1, stage 2, stage 3, steps for stage 2, steps for stage 3) of the three-stage build."""
    one = compile_host(source)
    two, steps_two = compile_tape(one, source)
    three, steps_three = compile_tape(two, source)
    return one, two, three, steps_two, steps_three


def fingerprint(blob):
    """A short name for some bytes: FNV-1a, 32 bits, in hex. web/tape_vm.js prints the same one."""
    h = 2166136261
    for b in blob:
        h = ((h ^ b) * 16777619) & 0xFFFFFFFF
    return f"{h:08x}"


def main():
    """Build and prove; write the binary, or with --check compare it with the one in the repo."""
    with open(SOURCE, "rb") as f:
        source = f.read()
    one, two, three, steps_two, steps_three = bootstrap(source)
    for name, blob in (("stage 1 (built by Python)", one), ("stage 2 (built by stage 1)", two), ("stage 3 (built by stage 2)", three)):
        print(f"{name}: {len(blob)} bytes, {fingerprint(blob)}")
    print(f"the compiler ran {steps_three:,} of its own instructions to compile itself")
    if two != three:
        sys.exit("FAIL stage 2 and stage 3 differ: the compiler does not reproduce itself")
    if one != two:
        sys.exit("FAIL stage 1 differs: scripts/tape_boot.py and web/tape/compiler.tape have drifted apart")
    if "--check" in sys.argv:
        with open(BINARY, "rb") as f:
            if f.read() != three:
                sys.exit("FAIL web/tape/compiler.bin is not what compiler.tape builds: run python3 scripts/tape_boot.py")
        print("TAPEBOOT fixed point holds, and compiler.bin is what the source builds")
        return
    with open(BINARY, "wb") as f:
        f.write(three)
    print(f"TAPEBOOT fixed point holds; wrote {os.path.relpath(BINARY, REPO)}")


if __name__ == "__main__":
    main()
