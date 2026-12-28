"""Tape's machine. Tape is Turing's own small language (docs/TAPE.md), and its compiler is written in Tape
(web/tape/compiler.tape). This file is the only part of Tape that is not: a stack machine with one long tape of numbers for
memory, 34 instructions, and a picture 64 cells square that a program can plot on.

A Tape program on disk is the word TAPE, a version byte, then whole numbers packed small: where to start, the instructions,
and the text of its string literals. `decode` unpacks one and `run` runs it. Nothing here loads a model, touches a file or
the network, or can run forever: a program gets a step limit, a call limit and an output limit, and the tape has an end.
A program is checked before it runs (`sound`), so bytes no compiler wrote are refused and never run.

web/tape_vm.js is this machine again in JavaScript, number for number, so a web page can run the same programs.

    python3 app/tape_vm.py    # self-check
"""
from collections import namedtuple

TAPE_CELLS = 1 << 20  # how long the tape is
GLOBALS = 256  # cells below this hold global variables; string literals load from here up
MAX_STEPS = 20_000_000  # the compiler compiling itself takes under a fifth of this
MAX_CALLS = 20_000  # calls inside calls
MAX_OUTPUT = 1 << 20  # bytes a program may write
MAX_CODE = 200_000  # instructions in a program
MAX_SLOTS = 512  # local variables in one function
MAX_STACK = 1 << 20  # numbers waiting on the stack
WIDTH = HEIGHT = 64  # the picture
MAGIC = b"TAPE\x01"
(HALT, PUSH, LOADL, STOREL, LOADG, STOREG, LOAD, STORE, ADD, SUB, MUL, DIV, MOD, EQ, NE, LT, LE, GT, GE, NOT, NEG, JMP, JZ,
 CALL, RET, ENTER, POP, GETC, PUTC, PUTN, PUTS, PLOT, ALLOC, EXIT) = range(34)
TAKES_A_NUMBER = {PUSH, LOADL, STOREL, LOADG, STOREG, JMP, JZ, ENTER}  # instructions followed by one number; CALL has two
M, MASK = 1 << 31, (1 << 32) - 1  # numbers are 32 bits and wrap, the same as in the browser

# output: what it wrote. pixels: the picture, a byte a cell. error: "" or why it stopped. steps: instructions run.
Result = namedtuple("Result", "output pixels error steps")


def pack(numbers):
    """Whole numbers as bytes: seven bits a byte, the sign folded into the lowest bit."""
    out = bytearray()
    for n in numbers:
        z = n * 2 if n >= 0 else -n * 2 - 1
        while z >= 128:
            out.append(z % 128 + 128)
            z //= 128
        out.append(z)
    return bytes(out)


def unpack(blob, at):
    """(the number packed at this place, the place after it). Raises ValueError when the bytes run out."""
    z = shift = 0
    while True:
        if at >= len(blob) or shift > 35:
            raise ValueError("not a Tape program")
        b = blob[at]
        at += 1
        z |= (b & 127) << shift
        shift += 7
        if b < 128:
            n = z >> 1 if z % 2 == 0 else -(z >> 1) - 1
            if not -M <= n < M:
                raise ValueError("not a Tape program")
            return n, at


def encode(entry, code, data):
    """A program's bytes from where it starts, its instructions and its string text."""
    return MAGIC + pack([entry, len(code)]) + pack(code) + pack([len(data)]) + pack(data)


def sound(entry, code):
    """True when every instruction is whole and known, every slot and cell it names exists, and every jump, call and the
    start land on the first word of an instruction. Anything that passes cannot reach outside the program."""
    starts, targets, at = set(), [entry], 0
    while at < len(code):
        op = code[at]
        starts.add(at)
        if op == CALL:
            if at + 2 >= len(code) or not 0 <= code[at + 2] <= MAX_SLOTS:
                return False
            targets.append(code[at + 1])
            at += 3
        elif op in TAKES_A_NUMBER:
            if at + 1 >= len(code):
                return False
            n = code[at + 1]
            if op in (JMP, JZ):
                targets.append(n)
            elif op in (LOADG, STOREG) and not 0 <= n < GLOBALS:
                return False
            elif op in (LOADL, STOREL, ENTER) and not 0 <= n <= MAX_SLOTS:
                return False
            at += 2
        elif HALT <= op <= EXIT:
            at += 1
        else:
            return False
    return all(t in starts for t in targets)


def decode(binary):
    """(entry, code, data) of a program's bytes. Raises ValueError for anything that is not one."""
    if binary[:len(MAGIC)] != MAGIC:
        raise ValueError("not a Tape program")
    entry, at = unpack(binary, len(MAGIC))
    parts = []
    for limit in (MAX_CODE, TAPE_CELLS - GLOBALS):
        count, at = unpack(binary, at)
        if not 0 <= count <= limit:
            raise ValueError("not a Tape program")
        numbers = []
        for _ in range(count):
            n, at = unpack(binary, at)
            numbers.append(n)
        parts.append(numbers)
    if at != len(binary) or not sound(entry, parts[0]):
        raise ValueError("not a Tape program")
    return entry, parts[0], parts[1]


def run(binary, text=b"", max_steps=MAX_STEPS):
    """Run a program on what it is given to read. Always returns a Result: a program that goes wrong stops with a reason."""
    pixels = bytearray(WIDTH * HEIGHT)
    try:
        pc, code, data = decode(binary)
    except ValueError as e:
        return Result(b"", pixels, str(e), 0)
    mem = [0] * TAPE_CELLS
    mem[GLOBALS:GLOBALS + len(data)] = data
    heap = GLOBALS + len(data)
    stack, frames, loc, out = [], [], [], bytearray()
    push, pop = stack.append, stack.pop
    read, steps, error = 0, 0, ""
    try:
        while True:
            op = code[pc]
            pc += 1
            steps += 1
            if op == LOADL:
                push(loc[code[pc]])
                pc += 1
            elif op == PUSH:
                push(code[pc])
                pc += 1
            elif op == LOADG:
                push(mem[code[pc]])
                pc += 1
            elif op == LOAD:
                a = stack[-1]
                if not 0 <= a < TAPE_CELLS:
                    error = "reached past the end of the tape"
                    break
                stack[-1] = mem[a]
            elif op == ADD:
                b = pop()
                a = stack[-1] + b
                stack[-1] = a if -M <= a < M else ((a + M) & MASK) - M
            elif op == JZ:
                if pop():
                    pc += 1
                else:
                    pc = code[pc]
                    if steps > max_steps:
                        error = "ran too long"
                        break
                    if len(stack) > MAX_STACK:
                        error = "the stack ran out"
                        break
            elif op == EQ:
                b = pop()
                stack[-1] = 1 if stack[-1] == b else 0
            elif op == CALL:
                n = code[pc + 1]
                if n > len(stack):
                    error = "the program is broken"
                    break
                frames.append((pc + 2, loc))
                if n:
                    loc = stack[-n:]
                    del stack[-n:]
                else:
                    loc = []
                pc = code[pc]
                if len(frames) > MAX_CALLS:
                    error = "calls nested too deep"
                    break
                if steps > max_steps:
                    error = "ran too long"
                    break
                if len(stack) > MAX_STACK:
                    error = "the stack ran out"
                    break
            elif op == RET:
                pc, loc = frames.pop()
            elif op == ENTER:
                if len(loc) + code[pc] > MAX_SLOTS:
                    error = "the program is broken"
                    break
                loc += [0] * code[pc]
                pc += 1
            elif op == STOREL:
                loc[code[pc]] = pop()
                pc += 1
            elif op == JMP:
                pc = code[pc]
                if steps > max_steps:
                    error = "ran too long"
                    break
                if len(stack) > MAX_STACK:
                    error = "the stack ran out"
                    break
            elif op == LT:
                b = pop()
                stack[-1] = 1 if stack[-1] < b else 0
            elif op == STOREG:
                mem[code[pc]] = pop()
                pc += 1
            elif op == SUB:
                b = pop()
                a = stack[-1] - b
                stack[-1] = a if -M <= a < M else ((a + M) & MASK) - M
            elif op == MUL:
                b = pop()
                a = stack[-1] * b
                stack[-1] = a if -M <= a < M else ((a + M) & MASK) - M
            elif op == STORE:
                b = pop()
                a = pop()
                if not 0 <= a < TAPE_CELLS:
                    error = "reached past the end of the tape"
                    break
                mem[a] = b
            elif op == NE:
                b = pop()
                stack[-1] = 1 if stack[-1] != b else 0
            elif op == GE:
                b = pop()
                stack[-1] = 1 if stack[-1] >= b else 0
            elif op == GT:
                b = pop()
                stack[-1] = 1 if stack[-1] > b else 0
            elif op == LE:
                b = pop()
                stack[-1] = 1 if stack[-1] <= b else 0
            elif op == POP:
                pop()
            elif op == NOT:
                stack[-1] = 0 if stack[-1] else 1
            elif op == NEG:
                a = -stack[-1]
                stack[-1] = a if a < M else -M
            elif op == DIV or op == MOD:
                b = pop()
                a = stack[-1]
                if b == 0:
                    error = "divided by zero"
                    break
                q = abs(a) // abs(b)  # towards zero, as the browser divides
                if op == MOD:
                    q = abs(a) - q * abs(b)
                    stack[-1] = -q if a < 0 else q
                else:
                    q = -q if (a < 0) != (b < 0) else q
                    stack[-1] = q if q < M else -M
            elif op == GETC:
                if read < len(text):
                    push(text[read])
                    read += 1
                else:
                    push(-1)
            elif op == PUTC:
                out.append(stack[-1] & 255)
                stack[-1] = 0
                if len(out) > MAX_OUTPUT:
                    error = "wrote too much"
                    break
            elif op == PUTN:
                out += str(stack[-1]).encode()
                stack[-1] = 0
                if len(out) > MAX_OUTPUT:
                    error = "wrote too much"
                    break
            elif op == PUTS:
                a = stack[-1]
                while 0 <= a < TAPE_CELLS and mem[a] and len(out) <= MAX_OUTPUT:
                    out.append(mem[a] & 255)
                    a += 1
                stack[-1] = 0
                if not 0 <= a < TAPE_CELLS:
                    error = "reached past the end of the tape"
                    break
                if len(out) > MAX_OUTPUT:
                    error = "wrote too much"
                    break
            elif op == PLOT:
                c = pop()
                y = pop()
                x = stack[-1]
                if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                    pixels[y * WIDTH + x] = c & 255
                stack[-1] = 0
            elif op == ALLOC:
                n = stack[-1]
                if n < 0 or heap + n > TAPE_CELLS:
                    error = "the tape ran out"
                    break
                stack[-1] = heap
                heap += n
            else:  # HALT or EXIT: sound() let nothing else through
                if op == EXIT:
                    pop()  # exit(n) takes its value: with nothing there the program is broken, as in the browser
                break
    except (IndexError, TypeError):
        error = "the program is broken"  # only a program no compiler wrote: a jump or a slot that is not there
    return Result(bytes(out), pixels, error, steps)


def _selftest():
    """Hand-built programs: arithmetic that wraps, division towards zero, the limits, and bytes that are not a program."""
    def out(code, data=(), text=b"", **kw):
        """What a hand-built program does."""
        return run(encode(0, list(code), list(data)), text, **kw)

    assert unpack(pack([0, 1, -1, 63, 64, -64, 999_999_999, -999_999_999]), 0)[0] == 0
    numbers, at, blob = [], 0, pack([0, 1, -1, 63, 64, -64, 999_999_999, -999_999_999])
    while at < len(blob):
        n, at = unpack(blob, at)
        numbers.append(n)
    assert numbers == [0, 1, -1, 63, 64, -64, 999_999_999, -999_999_999], numbers
    assert out([PUSH, 2, PUSH, 3, ADD, PUTN, HALT]).output == b"5"
    assert out([PUSH, 2147483647, PUSH, 1, ADD, PUTN, HALT]).output == b"-2147483648"  # wraps like the browser
    assert out([PUSH, -7, PUSH, 2, DIV, PUTN, PUSH, -7, PUSH, 2, MOD, PUTN, HALT]).output == b"-3-1"
    assert out([PUSH, 1, PUSH, 0, DIV, HALT]).error == "divided by zero"
    assert out([PUSH, GLOBALS, PUTS, HALT], data=[104, 105, 0]).output == b"hi"
    assert out([GETC, PUTC, GETC, PUTN, HALT], text=b"A").output == b"A-1"
    assert out([PUSH, -1, LOAD, HALT]).error == "reached past the end of the tape"
    assert out([PUSH, TAPE_CELLS, ALLOC, HALT]).error == "the tape ran out"
    assert out([JMP, 0], max_steps=1000).error == "ran too long"
    assert out([PUSH, 1234567890, PUTN, POP, JMP, 0]).error == "wrote too much"  # a loop of putn stops at the output limit
    assert out([CALL, 0, 0]).error == "calls nested too deep"
    assert out([PUSH, 3, PUSH, 4, PUSH, 9, PLOT, HALT]).pixels[4 * WIDTH + 3] == 9
    assert out([ADD, HALT]).error == "the program is broken"
    assert out([PUSH, 0, JZ, 0], max_steps=1000).error == "ran too long"  # a loop made of JZ stops too
    assert out([ENTER, MAX_SLOTS, ENTER, 1, HALT]).error == "the program is broken"
    assert out([CALL, 0, 3]).error == "the program is broken"  # asks for arguments that are not there
    assert out([RET]).error == "the program is broken"
    assert out([EXIT]).error == "the program is broken" and out([PUSH, 1, EXIT]).error == ""
    for bad in ([99], [PUSH], [JMP, 1], [JMP, 9], [LOADG, -1], [STOREG, GLOBALS], [LOADL, -1], [ENTER, 10**9], [CALL, 0, -1]):
        assert out(bad).error == "not a Tape program", bad
    assert run(MAGIC + pack([0, 1, PUSH]) + pack([1 << 40])).error == "not a Tape program"  # a number too big for the machine
    assert run(b"nonsense").error == run(MAGIC).error == "not a Tape program"
    print("tape_vm ok")


if __name__ == "__main__":
    _selftest()
