// Tape's machine in the browser: app/tape_vm.py again, number for number and limit for limit, so a web page can run the
// same Tape programs the Mac does and get the same bytes. Tape's compiler is written in Tape (tape/compiler.tape); this
// machine is the only part that is not. tests/test_tape.mjs runs both machines on the same programs and compares them.
(function (root) {
  "use strict";
  const TAPE_CELLS = 1 << 20, GLOBALS = 256, MAX_STEPS = 20000000, MAX_CALLS = 20000, MAX_OUTPUT = 1 << 20;
  const MAX_CODE = 200000, MAX_SLOTS = 512, MAX_STACK = 1 << 20, WIDTH = 64, HEIGHT = 64;
  const HALT = 0, PUSH = 1, LOADL = 2, STOREL = 3, LOADG = 4, STOREG = 5, LOAD = 6, STORE = 7, ADD = 8, SUB = 9, MUL = 10,
    DIV = 11, MOD = 12, EQ = 13, NE = 14, LT = 15, LE = 16, GT = 17, GE = 18, NOT = 19, NEG = 20, JMP = 21, JZ = 22,
    CALL = 23, RET = 24, ENTER = 25, POP = 26, GETC = 27, PUTC = 28, PUTN = 29, PUTS = 30, PLOT = 31, ALLOC = 32, EXIT = 33;
  const ONE_NUMBER = new Set([PUSH, LOADL, STOREL, LOADG, STOREG, JMP, JZ, ENTER]);
  // how many numbers each instruction takes off the stack, by opcode; too few on it means the program is broken
  const NEEDS = [0, 0, 0, 1, 0, 1, 1, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 1, 1, 0, 1, 0, 0, 0, 1, 0, 1, 1, 1, 3, 1, 1];
  const NOT_ONE = "not a Tape program", BROKEN = "the program is broken";

  function unpack(blob, at) {
    let z = 0, scale = 1, shift = 0;
    for (;;) {
      if (at >= blob.length || shift > 35) throw new Error(NOT_ONE);
      const b = blob[at++];
      z += (b & 127) * scale; scale *= 128; shift += 7;
      if (b < 128) {
        const n = z % 2 === 0 ? z / 2 : -((z - 1) / 2) - 1;
        if (n < -2147483648 || n > 2147483647) throw new Error(NOT_ONE);
        return [n, at];
      }
    }
  }

  // every instruction whole and known, every slot and cell real, every jump on the first word of an instruction
  function sound(entry, code) {
    const starts = new Uint8Array(code.length), targets = [entry];
    let at = 0;
    while (at < code.length) {
      const op = code[at];
      starts[at] = 1;
      if (op === CALL) {
        if (at + 2 >= code.length || code[at + 2] < 0 || code[at + 2] > MAX_SLOTS) return false;
        targets.push(code[at + 1]); at += 3;
      } else if (ONE_NUMBER.has(op)) {
        if (at + 1 >= code.length) return false;
        const n = code[at + 1];
        if (op === JMP || op === JZ) targets.push(n);
        else if ((op === LOADG || op === STOREG) && (n < 0 || n >= GLOBALS)) return false;
        else if ((op === LOADL || op === STOREL || op === ENTER) && (n < 0 || n > MAX_SLOTS)) return false;
        at += 2;
      } else if (op >= HALT && op <= EXIT) at += 1;
      else return false;
    }
    return targets.every(t => t >= 0 && t < code.length && starts[t] === 1);
  }

  function decode(blob) {
    const magic = [84, 65, 80, 69, 1];
    for (let i = 0; i < 5; i++) if (blob[i] !== magic[i]) throw new Error(NOT_ONE);
    let [entry, at] = unpack(blob, 5);
    const parts = [];
    for (const limit of [MAX_CODE, TAPE_CELLS - GLOBALS]) {
      let count;
      [count, at] = unpack(blob, at);
      if (count < 0 || count > limit) throw new Error(NOT_ONE);
      const numbers = new Int32Array(count);
      for (let i = 0; i < count; i++) [numbers[i], at] = unpack(blob, at);
      parts.push(numbers);
    }
    if (at !== blob.length || !sound(entry, parts[0])) throw new Error(NOT_ONE);
    return { entry, code: parts[0], data: parts[1] };
  }

  // Runs a program's bytes on what it is given to read. Always returns {output, pixels, error, steps}; never throws.
  function run(blob, text, maxSteps) {
    text = text || new Uint8Array(0);
    const limit = maxSteps || MAX_STEPS, pixels = new Uint8Array(WIDTH * HEIGHT), out = [];
    const done = (error, steps) => ({ output: Uint8Array.from(out), pixels, error, steps });
    let program;
    try { program = decode(blob); } catch (e) { return done(NOT_ONE, 0); }
    const code = program.code, mem = new Int32Array(TAPE_CELLS), stack = [], frames = [];
    mem.set(program.data, GLOBALS);
    let heap = GLOBALS + program.data.length, pc = program.entry, loc = [], read = 0, steps = 0, a, b;
    for (;;) {
      if (pc >= code.length) return done(BROKEN, steps);
      const op = code[pc++];
      steps++;
      if (stack.length < NEEDS[op]) return done(BROKEN, steps);
      switch (op) {
        case LOADL: a = code[pc++]; if (a >= loc.length) return done(BROKEN, steps); stack.push(loc[a]); break;
        case PUSH: stack.push(code[pc++]); break;
        case LOADG: stack.push(mem[code[pc++]]); break;
        case LOAD:
          a = stack[stack.length - 1];
          if (a < 0 || a >= TAPE_CELLS) return done("reached past the end of the tape", steps);
          stack[stack.length - 1] = mem[a]; break;
        case ADD: b = stack.pop(); stack.push((stack.pop() + b) | 0); break;
        case SUB: b = stack.pop(); stack.push((stack.pop() - b) | 0); break;
        case MUL: b = stack.pop(); stack.push(Math.imul(stack.pop(), b)); break;
        case JZ:
          if (stack.pop()) { pc++; break; }
          pc = code[pc];
          if (steps > limit) return done("ran too long", steps);
          if (stack.length > MAX_STACK) return done("the stack ran out", steps);
          break;
        case CALL: {
          const n = code[pc + 1];
          if (n > stack.length) return done(BROKEN, steps);
          frames.push(pc + 2, loc);
          loc = n ? stack.splice(stack.length - n, n) : [];
          pc = code[pc];
          if (frames.length > 2 * MAX_CALLS) return done("calls nested too deep", steps);
          if (steps > limit) return done("ran too long", steps);
          if (stack.length > MAX_STACK) return done("the stack ran out", steps);
          break;
        }
        case RET: if (!frames.length) return done(BROKEN, steps); loc = frames.pop(); pc = frames.pop(); break;
        case ENTER:
          a = code[pc++];
          if (loc.length + a > MAX_SLOTS) return done(BROKEN, steps);
          for (let i = 0; i < a; i++) loc.push(0);
          break;
        case STOREL: a = stack.pop(); b = code[pc++]; if (b >= loc.length) return done(BROKEN, steps); loc[b] = a; break;
        case JMP:
          pc = code[pc];
          if (steps > limit) return done("ran too long", steps);
          if (stack.length > MAX_STACK) return done("the stack ran out", steps);
          break;
        case STOREG: mem[code[pc++]] = stack.pop(); break;
        case STORE:
          b = stack.pop(); a = stack.pop();
          if (a < 0 || a >= TAPE_CELLS) return done("reached past the end of the tape", steps);
          mem[a] = b; break;
        case EQ: b = stack.pop(); stack.push(stack.pop() === b ? 1 : 0); break;
        case NE: b = stack.pop(); stack.push(stack.pop() !== b ? 1 : 0); break;
        case LT: b = stack.pop(); stack.push(stack.pop() < b ? 1 : 0); break;
        case LE: b = stack.pop(); stack.push(stack.pop() <= b ? 1 : 0); break;
        case GT: b = stack.pop(); stack.push(stack.pop() > b ? 1 : 0); break;
        case GE: b = stack.pop(); stack.push(stack.pop() >= b ? 1 : 0); break;
        case POP: stack.pop(); break;
        case NOT: stack.push(stack.pop() ? 0 : 1); break;
        case NEG: stack.push(-stack.pop() | 0); break;
        case DIV: case MOD:
          b = stack.pop(); a = stack.pop();
          if (b === 0) return done("divided by zero", steps);
          stack.push(op === DIV ? Math.trunc(a / b) | 0 : (a % b) | 0); break;
        case GETC: stack.push(read < text.length ? text[read++] : -1); break;
        case PUTC:
          out.push(stack.pop() & 255); stack.push(0);
          if (out.length > MAX_OUTPUT) return done("wrote too much", steps);
          break;
        case PUTN:
          for (const c of String(stack.pop())) out.push(c.charCodeAt(0));
          stack.push(0);
          if (out.length > MAX_OUTPUT) return done("wrote too much", steps);
          break;
        case PUTS:
          a = stack.pop(); stack.push(0);
          while (a >= 0 && a < TAPE_CELLS && mem[a] && out.length <= MAX_OUTPUT) out.push(mem[a++] & 255);
          if (a < 0 || a >= TAPE_CELLS) return done("reached past the end of the tape", steps);
          if (out.length > MAX_OUTPUT) return done("wrote too much", steps);
          break;
        case PLOT: {
          const c = stack.pop(), y = stack.pop(), x = stack.pop();
          if (x >= 0 && x < WIDTH && y >= 0 && y < HEIGHT) pixels[y * WIDTH + x] = c & 255;
          stack.push(0); break;
        }
        case ALLOC:
          a = stack.pop();
          if (a < 0 || heap + a > TAPE_CELLS) return done("the tape ran out", steps);
          stack.push(heap); heap += a; break;
        default: return done("", steps);  // HALT and EXIT: sound() let nothing else through
      }
    }
  }

  // FNV-1a, 32 bits: the short name scripts/tape_boot.py gives a build
  function fingerprint(blob) {
    let h = 2166136261;
    for (const b of blob) h = Math.imul(h ^ b, 16777619);
    return (h >>> 0).toString(16).padStart(8, "0");
  }

  root.TapeVM = { run, decode, fingerprint, WIDTH, HEIGHT };
})(typeof globalThis !== "undefined" ? globalThis : this);
