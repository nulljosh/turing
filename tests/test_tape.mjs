// Tape's two machines on the same programs: app/tape_vm.py and web/tape_vm.js must write the same output, paint the same
// picture, stop for the same reason after the same number of steps. The programs are the examples in web/tape/, hostile
// hand-built ones, and a few hundred random ones, which is how a difference nobody thought of shows up.
import assert from "node:assert";
import { execFileSync } from "node:child_process";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import vm from "node:vm";
import { fileURLToPath } from "node:url";

const REPO = fileURLToPath(new URL("..", import.meta.url));
vm.runInThisContext(readFileSync(REPO + "web/tape_vm.js", "utf8"));

// Python builds every case and says what its machine did with it
const PYTHON = `
import base64, glob, hashlib, json, random, sys
sys.path[:0] = ["app", "scripts"]
import tape_boot, tape_vm
from tape_vm import *

def case(name, binary, given=b"", limit=MAX_STEPS):
    r = tape_vm.run(binary, given, limit)
    return {"name": name, "binary": base64.b64encode(binary).decode(), "given": base64.b64encode(given).decode(),
            "limit": limit, "error": r.error, "steps": r.steps,
            "output": hashlib.sha256(r.output).hexdigest(), "pixels": hashlib.sha256(bytes(r.pixels)).hexdigest()}

cases = [case(p, tape_boot.compile_host(open(p, "rb").read())) for p in sorted(glob.glob("web/tape/*.tape")) if "compiler" not in p]
with open("web/tape/compiler.bin", "rb") as f, open("web/tape/compiler.tape", "rb") as s:
    cases.append(case("the compiler compiling itself", f.read(), s.read()))

hand = {"bare exit": [EXIT], "exit": [PUSH, 3, EXIT], "bare return": [RET], "empty add": [ADD, HALT], "empty print": [PUTN, HALT],
        "divide by zero": [PUSH, 1, PUSH, 0, DIV, HALT], "smallest over minus one": [PUSH, -2147483648, PUSH, -1, DIV, PUTN, HALT],
        "loop": [JMP, 0], "loud loop": [PUSH, 1234567890, PUTN, POP, JMP, 0], "deep calls": [CALL, 0, 0],
        "off the tape": [PUSH, -1, LOAD, HALT], "too much tape": [PUSH, TAPE_CELLS, ALLOC, HALT], "off the end": [PUSH, 1],
        "no argument": [CALL, 0, 3], "no such local": [LOADL, 9, HALT]}
cases += [case(name, encode(0, code, []), limit=1000000) for name, code in hand.items()]
cases += [case("not a program", b"nonsense"), case("only the magic", MAGIC)]

pick = random.Random(7)
numbers = [0, 1, -1, 2, 7, 63, 64, 255, 256, 1000, TAPE_CELLS - 1, TAPE_CELLS, 2147483647, -2147483648]
ops = [op for op in range(34) if op not in (HALT, JMP, JZ, CALL)]
for i in range(400):
    lines = []
    for _ in range(pick.randrange(3, 30)):
        op = pick.choice([PUSH] * 12 + ops + [JMP, JZ, CALL])
        if op == PUSH:
            lines.append([op, pick.choice(numbers)])
        elif op in (LOADG, STOREG):
            lines.append([op, pick.randrange(4)])
        elif op in (LOADL, STOREL, ENTER):
            lines.append([op, pick.randrange(4)])
        elif op in (JMP, JZ):
            lines.append([op, None])
        elif op == CALL:
            lines.append([op, None, pick.randrange(3)])
        else:
            lines.append([op])
    starts = [sum(len(line) for line in lines[:n]) for n in range(len(lines))]
    code = [pick.choice(starts) if word is None else word for line in lines for word in line]
    cases.append(case(f"random {i}", encode(0, code, [104, 105, 0]), b"tape", 2000))

print(json.dumps(cases))
`;
const cases = JSON.parse(execFileSync("python3", ["-c", PYTHON], { cwd: REPO, maxBuffer: 1 << 26 }));
const sha = bytes => createHash("sha256").update(bytes).digest("hex");

for (const c of cases) {
  const r = TapeVM.run(Buffer.from(c.binary, "base64"), Buffer.from(c.given, "base64"), c.limit);
  assert.deepStrictEqual(
    { error: r.error, steps: r.steps, output: sha(r.output), pixels: sha(r.pixels) },
    { error: c.error, steps: c.steps, output: c.output, pixels: c.pixels },
    `the machines differ on ${c.name}`);
}
console.log(`tape machines ok: ${cases.length} programs, the same in Python and JavaScript`);
