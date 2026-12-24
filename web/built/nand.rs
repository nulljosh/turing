// A computer built from nothing but NAND gates.
// Step one: gates, adders, muxes, registers.
// Step two: a small 16-bit CPU. Only the program memory and the pixel
// screen are plain arrays; the whole datapath is NANDs in the netlist.

pub struct Netlist {
    gates: Vec<(usize, usize, usize)>,
    reg: Vec<bool>,     // true: register output, settled after the combinational pass
    values: Vec<bool>,  // wire 0 = constant 0, wire 1 = constant 1
}

impl Netlist {
    pub fn new() -> Self {
        Netlist { gates: Vec::new(), reg: Vec::new(), values: vec![false, true] }
    }

    pub fn wire(&mut self) -> usize {
        self.values.push(false);
        self.values.len() - 1
    }

    pub fn nand(&mut self, a: usize, b: usize) -> usize {
        let out = self.wire();
        self.gates.push((a, b, out));
        self.reg.push(false);
        out
    }

    // NAND driving an existing wire, marked as a register output.
    fn nand_reg(&mut self, a: usize, b: usize, out: usize) {
        self.gates.push((a, b, out));
        self.reg.push(true);
    }

    pub fn gate_count(&self) -> usize {
        self.gates.len()
    }

    // One clock cycle: set inputs, one pass over the combinational gates
    // (they are added in dependency order), then settle the registers.
    pub fn eval(&mut self, inputs: &[(usize, bool)]) {
        self.values[0] = false;
        self.values[1] = true;
        for &(w, v) in inputs {
            self.values[w] = v;
        }
        for i in 0..self.gates.len() {
            if !self.reg[i] {
                let (a, b, out) = self.gates[i];
                self.values[out] = !(self.values[a] && self.values[b]);
            }
        }
        loop {
            let mut changed = false;
            for i in 0..self.gates.len() {
                if self.reg[i] {
                    let (a, b, out) = self.gates[i];
                    let v = !(self.values[a] && self.values[b]);
                    if self.values[out] != v {
                        self.values[out] = v;
                        changed = true;
                    }
                }
            }
            if !changed {
                break;
            }
        }
    }

    pub fn get(&self, w: usize) -> bool {
        self.values[w]
    }
}

// Derived gates, built only from NAND.

pub fn not(net: &mut Netlist, a: usize) -> usize {
    net.nand(a, a)
}

pub fn and(net: &mut Netlist, a: usize, b: usize) -> usize {
    let n = net.nand(a, b);
    net.nand(n, n)
}

pub fn or(net: &mut Netlist, a: usize, b: usize) -> usize {
    let na = not(net, a);
    let nb = not(net, b);
    net.nand(na, nb)
}

fn or3(net: &mut Netlist, a: usize, b: usize, c: usize) -> usize {
    let ab = or(net, a, b);
    or(net, ab, c)
}

pub fn xor(net: &mut Netlist, a: usize, b: usize) -> usize {
    let na = not(net, a);
    let nb = not(net, b);
    let t1 = net.nand(a, nb);
    let t2 = net.nand(na, b);
    net.nand(t1, t2)
}

// Full adder: (sum, carry).
pub fn full_adder(net: &mut Netlist, a: usize, b: usize, cin: usize) -> (usize, usize) {
    let axb = xor(net, a, b);
    let sum = xor(net, axb, cin);
    let c1 = and(net, axb, cin);
    let c2 = and(net, a, b);
    (sum, or(net, c1, c2))
}

// 16-bit ripple-carry adder: (sum, carry out).
pub fn adder16(net: &mut Netlist, a: &[usize; 16], b: &[usize; 16]) -> ([usize; 16], usize) {
    let mut sum = [0usize; 16];
    let mut carry = 0; // constant-0 wire
    for i in 0..16 {
        let (s, c) = full_adder(net, a[i], b[i], carry);
        sum[i] = s;
        carry = c;
    }
    (sum, carry)
}

// Two-way multiplexer: out = sel ? b : a.
pub fn mux2(net: &mut Netlist, a: usize, b: usize, sel: usize) -> usize {
    let na = not(net, sel);
    let t1 = and(net, a, na);
    let t2 = and(net, b, sel);
    or(net, t1, t2)
}

pub fn mux16(net: &mut Netlist, a: &[usize; 16], b: &[usize; 16], sel: usize) -> [usize; 16] {
    let mut out = [0usize; 16];
    for i in 0..16 {
        out[i] = mux2(net, a[i], b[i], sel);
    }
    out
}

pub fn xor16(net: &mut Netlist, a: &[usize; 16], b: &[usize; 16]) -> [usize; 16] {
    let mut out = [0usize; 16];
    for i in 0..16 {
        out[i] = xor(net, a[i], b[i]);
    }
    out
}

// a + 1, as a carry chain.
fn inc16(net: &mut Netlist, a: &[usize; 16]) -> [usize; 16] {
    let mut out = [0usize; 16];
    let mut carry = 1; // constant-1 wire
    for i in 0..16 {
        out[i] = xor(net, a[i], carry);
        carry = and(net, a[i], carry);
    }
    out
}

// True iff every bit of a is 0.
fn zero16(net: &mut Netlist, a: &[usize; 16]) -> usize {
    let mut acc = a[0];
    for &b in &a[1..] {
        acc = or(net, acc, b);
    }
    not(net, acc)
}

// A 16-bit register: a bank of NAND D latches. The wires are allocated
// first so combinational logic can be built from them before the
// latches are connected (gates must be added in dependency order).

pub struct Reg {
    q: [usize; 16],
    qbar: [usize; 16],
}

fn reg_new(net: &mut Netlist) -> Reg {
    let mut q = [0usize; 16];
    let mut qbar = [0usize; 16];
    for i in 0..16 {
        q[i] = net.wire();
        qbar[i] = net.wire();
        net.values[qbar[i]] = true; // consistent initial state: q = 0
    }
    Reg { q, qbar }
}

fn reg_connect(net: &mut Netlist, r: &Reg, d: &[usize; 16], load: usize) {
    for i in 0..16 {
        let nd = not(net, d[i]);
        let s = net.nand(d[i], load);
        let rr = net.nand(nd, load);
        net.nand_reg(s, r.qbar[i], r.q[i]);
        net.nand_reg(r.q[i], rr, r.qbar[i]);
    }
}

pub fn register16(net: &mut Netlist, input: &[usize; 16], load: usize) -> [usize; 16] {
    let r = reg_new(net);
    reg_connect(net, &r, input, load);
    r.q
}

// The CPU. Instruction word: opcode in bits 15..12, register field in
// bits 11..10 (0=A, 1=X, 2=Y, 3=F), 10-bit immediate in bits 9..0.

const RA: u16 = 0;
const RX: u16 = 1;
const RY: u16 = 2;
const RF: u16 = 3;

const OP_LD: u16 = 0; // LD r, imm: r = imm
const OP_INC: u16 = 1; // INC r: r = r + 1
const OP_ADD: u16 = 2; // ADD imm: A = A + imm
const OP_XOR: u16 = 3; // XOR imm: A = A ^ imm
const OP_XYA: u16 = 4; // XYA: A = X ^ Y
const OP_ADDF: u16 = 5; // ADDF: A = A + F
const OP_TXA: u16 = 6; // TXA: A = X
const OP_PIX: u16 = 7; // PIX: pixel[X,Y] = A
const OP_JMP: u16 = 8; // JMP imm: PC = imm
const OP_JZ: u16 = 9; // JZ imm: PC = imm if A == 0

fn op(o: u16, r: u16, imm: u16) -> u16 {
    (o << 12) | (r << 10) | imm
}

struct Cpu {
    instr: [usize; 16], // input wires, one per instruction bit
    a: [usize; 16],
    x: [usize; 16],
    y: [usize; 16],
    f: [usize; 16],
    pc: [usize; 16],
    store: usize,
}

fn sel4(net: &mut Netlist, ob: &[usize; 4], nb: &[usize; 4], p: [bool; 4]) -> usize {
    let lit = |i: usize| if p[i] { ob[i] } else { nb[i] };
    let lo = and(net, lit(0), lit(1));
    let hi = and(net, lit(2), lit(3));
    and(net, lo, hi)
}

fn build_cpu(net: &mut Netlist) -> Cpu {
    let mut instr = [0usize; 16];
    for i in 0..16 {
        instr[i] = net.wire();
    }

    // Decode. ob[0] is the low opcode bit.
    let ob = [instr[12], instr[13], instr[14], instr[15]];
    let nb = [not(net, ob[0]), not(net, ob[1]), not(net, ob[2]), not(net, ob[3])];
    let is_ld = sel4(net, &ob, &nb, [false, false, false, false]);
    let is_inc = sel4(net, &ob, &nb, [true, false, false, false]);
    let is_add = sel4(net, &ob, &nb, [false, true, false, false]);
    let is_xor = sel4(net, &ob, &nb, [true, true, false, false]);
    let is_xya = sel4(net, &ob, &nb, [false, false, true, false]);
    let is_addf = sel4(net, &ob, &nb, [true, false, true, false]);
    let is_txa = sel4(net, &ob, &nb, [false, true, true, false]);
    let is_pix = sel4(net, &ob, &nb, [true, true, true, false]);
    let is_jmp = sel4(net, &ob, &nb, [false, false, false, true]);
    let is_jz = sel4(net, &ob, &nb, [true, false, false, true]);

    let (r0, r1) = (instr[10], instr[11]);
    let (nr1, nr0) = (not(net, r1), not(net, r0));
    let sel_a = and(net, nr1, nr0);
    let sel_x = and(net, nr1, r0);
    let sel_y = and(net, r1, nr0);
    let sel_f = and(net, r1, r0);
    let is_lda = and(net, is_ld, sel_a);
    let is_ldx = and(net, is_ld, sel_x);
    let is_ldy = and(net, is_ld, sel_y);
    let is_ldf = and(net, is_ld, sel_f);
    let is_inca = and(net, is_inc, sel_a);
    let is_incx = and(net, is_inc, sel_x);
    let is_incy = and(net, is_inc, sel_y);
    let is_incf = and(net, is_inc, sel_f);

    let mut imm16 = [0usize; 16];
    for i in 0..16 {
        imm16[i] = if i < 10 { instr[i] } else { 0 };
    }
    let one16 = [1usize, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0];

    // Register wires first, connected after the logic that feeds them.
    let ra = reg_new(net);
    let rx = reg_new(net);
    let ry = reg_new(net);
    let rf = reg_new(net);
    let rpc = reg_new(net);

    // ALU: one adder serves ADD, INC A and ADDF via its B operand.
    let b1 = mux16(net, &imm16, &one16, is_inca);
    let b2 = mux16(net, &b1, &rf.q, is_addf);
    let add_out = adder16(net, &ra.q, &b2).0;
    let xor_out = xor16(net, &ra.q, &imm16);
    let xya_out = xor16(net, &rx.q, &ry.q);

    let use_add = or3(net, is_add, is_inca, is_addf);
    let m1 = mux16(net, &imm16, &add_out, use_add);
    let m2 = mux16(net, &m1, &xor_out, is_xor);
    let m3 = mux16(net, &m2, &xya_out, is_xya);
    let a_in = mux16(net, &m3, &rx.q, is_txa);
    let l1 = or3(net, is_xya, is_addf, is_txa);
    let l2 = or3(net, is_add, is_xor, l1);
    let load_a = or3(net, is_lda, is_inca, l2);

    let x_inc = inc16(net, &rx.q);
    let x_in = mux16(net, &imm16, &x_inc, is_incx);
    let y_inc = inc16(net, &ry.q);
    let y_in = mux16(net, &imm16, &y_inc, is_incy);
    let f_inc = inc16(net, &rf.q);
    let f_in = mux16(net, &imm16, &f_inc, is_incf);

    // Program counter: increments every cycle, jumps when taken.
    let zero_a = zero16(net, &ra.q);
    let jz_taken = and(net, is_jz, zero_a);
    let jump = or(net, is_jmp, jz_taken);
    let pc_inc = inc16(net, &rpc.q);
    let pc_in = mux16(net, &pc_inc, &imm16, jump);

    reg_connect(net, &ra, &a_in, load_a);
    let load_x = or(net, is_ldx, is_incx);
    let load_y = or(net, is_ldy, is_incy);
    let load_f = or(net, is_ldf, is_incf);
    reg_connect(net, &rx, &x_in, load_x);
    reg_connect(net, &ry, &y_in, load_y);
    reg_connect(net, &rf, &f_in, load_f);
    reg_connect(net, &rpc, &pc_in, 1); // wire 1: the PC loads every cycle

    Cpu { instr, a: ra.q, x: rx.q, y: ry.q, f: rf.q, pc: rpc.q, store: is_pix }
}

fn read16(net: &Netlist, w: &[usize; 16]) -> u16 {
    let mut v = 0u16;
    for i in 0..16 {
        if net.get(w[i]) {
            v |= 1 << i;
        }
    }
    v
}

fn test_adder() {
    let mut net = Netlist::new();
    let mut a = [0usize; 16];
    let mut b = [0usize; 16];
    for i in 0..16 {
        a[i] = net.wire();
        b[i] = net.wire();
    }
    let (sum, _) = adder16(&mut net, &a, &b);

    let mut seed: u64 = 0x12345678;
    let mut rng = || {
        seed ^= seed << 13;
        seed ^= seed >> 7;
        seed ^= seed << 17;
        seed
    };
    let mut ok = true;
    for _ in 0..200 {
        let x = (rng() & 0xffff) as u16;
        let y = (rng() & 0xffff) as u16;
        let expected = x.wrapping_add(y);
        let mut inputs = Vec::new();
        for i in 0..16 {
            inputs.push((a[i], (x >> i) & 1 == 1));
            inputs.push((b[i], (y >> i) & 1 == 1));
        }
        net.eval(&inputs);
        let mut got = 0u16;
        for i in 0..16 {
            if net.get(sum[i]) {
                got |= 1 << i;
            }
        }
        if got != expected {
            ok = false;
            println!("FAIL: {} + {} = {} but got {}", x, y, expected, got);
        }
    }
    println!("adder16 self-test: {}", if ok { "PASS" } else { "FAIL" });
}

// The display: 160x45 terminal cells, half blocks, so 160x90 pixels.
// Left 90x90: the picture the CPU paints, through a rainbow palette.
// Right 70x90: one pixel per gate, orange for 1, navy for 0.

const CYCLES_PER_FRAME: usize = 4000;

// Bright rainbow: hue from the 8-bit colour, full saturation and value.
// The CPU keeps each pixel to 8 bits, so all 256 values sweep the wheel.
fn rainbow(c: u16) -> (u8, u8, u8) {
    let h = (c & 0xff) as f32 * 6.0 / 256.0;
    let i = h.floor();
    let f = h - i;
    let q = 1.0 - f;
    let (r, g, b) = match i as i32 % 6 {
        0 => (1.0, f, 0.0),
        1 => (q, 1.0, 0.0),
        2 => (0.0, 1.0, f),
        3 => (0.0, q, 1.0),
        4 => (f, 0.0, 1.0),
        _ => (1.0, 0.0, q),
    };
    ((r * 255.0) as u8, (g * 255.0) as u8, (b * 255.0) as u8)
}

fn run_display(seconds: f64) {
    let mut net = Netlist::new();
    let cpu = build_cpu(&mut net);
    let ngates = net.gate_count();

    let program = vec![
        op(OP_LD, RX, 0),  // 0: X = 0
        op(OP_LD, RY, 0),  // 1: Y = 0
        op(OP_LD, RX, 0),  // 2: row: X = 0
        op(OP_XYA, 0, 0),  // 3: pix: A = X ^ Y
        op(OP_ADDF, 0, 0), // 4: A += frame
        op(OP_PIX, 0, 0),  // 5: pixel[X,Y] = A
        op(OP_INC, RX, 1), // 6: X++
        op(OP_TXA, 0, 0),  // 7: A = X
        op(OP_XOR, 0, 90), // 8: A ^= 90
        op(OP_JZ, 0, 11),  // 9: if X == 90, row done
        op(OP_JMP, 0, 3),  // 10: next pixel
        op(OP_INC, RY, 1), // 11: Y++
        op(OP_XYA, 0, 0),  // 12: A = 90 ^ Y
        op(OP_JZ, 0, 15),  // 13: if Y == 90, frame done
        op(OP_JMP, 0, 2),  // 14: next row
        op(OP_INC, RF, 1), // 15: frame++
        op(OP_JMP, 0, 0),  // 16: forever
    ];

    let mut picture = [[0u16; 90]; 90];
    let mut inputs = vec![(0usize, false); 16];
    let mut out = String::new();
    let frames = (seconds * 20.0) as usize;

    print!("\x1b[?25l"); // hide cursor
    for _ in 0..frames {
        for _ in 0..CYCLES_PER_FRAME {
            let pc = read16(&net, &cpu.pc) as usize;
            let word = program[pc % program.len()];
            for i in 0..16 {
                inputs[i].0 = cpu.instr[i];
                inputs[i].1 = (word >> i) & 1 == 1;
            }
            net.eval(&inputs);
            if net.get(cpu.store) {
                let x = read16(&net, &cpu.x) as usize;
                let y = read16(&net, &cpu.y) as usize;
                if x < 90 && y < 90 {
                    // (X ^ Y) + frame, kept to 8 bits.
                    picture[y][x] = read16(&net, &cpu.a) & 0xff;
                }
            }
        }

        out.clear();
        out.push_str("\x1b[H");
        for row in 0..45 {
            for col in 0..160 {
                let (top, bot) = if col < 90 {
                    let (r1, g1, b1) = rainbow(picture[2 * row][col]);
                    let (r2, g2, b2) = rainbow(picture[2 * row + 1][col]);
                    ((r1, g1, b1), (r2, g2, b2))
                } else {
                    // One gate per 2-pixel-wide block: 35 gates per row,
                    // 35 * 90 = 3150 slots for the netlist.
                    let g = (col - 90) / 2 + 35 * 2 * row;
                    let v = if g < ngates && net.get(net.gates[g].2) {
                        (255, 140, 0)
                    } else {
                        (16, 24, 72)
                    };
                    (v, v)
                };
                out.push_str(&format!(
                    "\x1b[38;2;{};{};{};48;2;{};{};{}m\u{2584}",
                    top.0, top.1, top.2, bot.0, bot.1, bot.2
                ));
            }
            out.push_str("\x1b[0m\n");
        }
        print!("{}", out);
        use std::io::Write;
        std::io::stdout().flush().unwrap();
        std::thread::sleep(std::time::Duration::from_millis(50));
    }
    println!("\x1b[?25h"); // show cursor again
    println!("gates: {}", ngates);
}

fn main() {
    test_adder();
    let seconds: f64 = std::env::args()
        .nth(1)
        .and_then(|s| s.parse().ok())
        .unwrap_or(12.0);
    run_display(seconds);
}
