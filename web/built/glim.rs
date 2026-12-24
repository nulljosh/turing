// glim.rs -- Glim: a small programming language.
// One file: lexer, parser, bytecode compiler and a stack virtual machine.
// The host gives Glim only: sqrt, sin, cos, putpx (set one pixel), show (draw frame).
// The ray tracer itself lives in ray.glim, written entirely in Glim.

use std::collections::HashMap;
use std::env;
use std::fmt::Write as _;
use std::io::{self, IsTerminal, Write as _};
use std::thread;
use std::time::{Duration, Instant};

const W: usize = 160; // picture width in pixels
const H: usize = 90;  // picture height in pixels (45 terminal rows of half blocks)

// ---------------------------------------------------------------- lexer

#[derive(Clone, Debug, PartialEq)]
enum Tok {
    Num(f64),
    Ident(String),
    Kw(&'static str),
    Sym(&'static str),
    Eof,
}

fn lex(src: &str) -> Vec<Tok> {
    let b: Vec<char> = src.chars().collect();
    let mut i = 0;
    let mut out = Vec::new();
    while i < b.len() {
        let c = b[i];
        if c.is_whitespace() {
            i += 1;
            continue;
        }
        if c == '/' && b.get(i + 1) == Some(&'/') {
            while i < b.len() && b[i] != '\n' {
                i += 1;
            }
            continue;
        }
        if c.is_ascii_digit() || (c == '.' && b.get(i + 1).map_or(false, |d| d.is_ascii_digit())) {
            let s = i;
            while i < b.len() && (b[i].is_ascii_digit() || b[i] == '.') {
                i += 1;
            }
            if i < b.len() && (b[i] == 'e' || b[i] == 'E') {
                i += 1;
                if i < b.len() && (b[i] == '+' || b[i] == '-') {
                    i += 1;
                }
                while i < b.len() && b[i].is_ascii_digit() {
                    i += 1;
                }
            }
            let text: String = b[s..i].iter().collect();
            out.push(Tok::Num(text.parse().expect("bad number")));
            continue;
        }
        if c.is_alphabetic() || c == '_' {
            let s = i;
            while i < b.len() && (b[i].is_alphanumeric() || b[i] == '_') {
                i += 1;
            }
            let w: String = b[s..i].iter().collect();
            out.push(match w.as_str() {
                "fn" => Tok::Kw("fn"),
                "var" => Tok::Kw("var"),
                "if" => Tok::Kw("if"),
                "else" => Tok::Kw("else"),
                "while" => Tok::Kw("while"),
                "for" => Tok::Kw("for"),
                "return" => Tok::Kw("return"),
                _ => Tok::Ident(w),
            });
            continue;
        }
        let two: String = b[i..].iter().take(2).collect();
        if let Some(t) = ["==", "!=", "<=", ">=", "&&", "||"]
            .iter()
            .find(|t| **t == two)
        {
            out.push(Tok::Sym(*t));
            i += 2;
            continue;
        }
        let one = match c {
            '(' => "(",
            ')' => ")",
            '{' => "{",
            '}' => "}",
            ',' => ",",
            ';' => ";",
            '=' => "=",
            '<' => "<",
            '>' => ">",
            '+' => "+",
            '-' => "-",
            '*' => "*",
            '/' => "/",
            '!' => "!",
            _ => panic!("bad character {}", c),
        };
        out.push(Tok::Sym(one));
        i += 1;
    }
    out.push(Tok::Eof);
    out
}

// ---------------------------------------------------------------- AST

type B = Box<Expr>;

enum Expr {
    Num(f64),
    Var(String),
    Un(&'static str, B),
    Bin(&'static str, B, B),
    Call(String, Vec<Expr>),
}

enum Stmt {
    VarS(String, Expr),
    AssignS(String, Expr),
    ExprS(Expr),
    IfS(Expr, Vec<Stmt>, Vec<Stmt>),
    WhileS(Expr, Vec<Stmt>),
    ForS(Box<Stmt>, Expr, Box<Stmt>, Vec<Stmt>),
    ReturnS(Option<Expr>),
}

struct Func {
    name: String,
    params: Vec<String>,
    body: Vec<Stmt>,
}

struct Prog {
    globals: Vec<(String, Expr)>,
    funcs: Vec<Func>,
}

// ---------------------------------------------------------------- parser

struct Parser {
    t: Vec<Tok>,
    p: usize,
}

impl Parser {
    fn new(t: Vec<Tok>) -> Parser {
        Parser { t, p: 0 }
    }
    fn peek(&self) -> &Tok {
        &self.t[self.p]
    }
    fn sym(&self, s: &str) -> bool {
        matches!(self.peek(), Tok::Sym(x) if *x == s)
    }
    fn kw(&self, s: &str) -> bool {
        matches!(self.peek(), Tok::Kw(x) if *x == s)
    }
    fn eat(&mut self, s: &str) {
        if self.sym(s) {
            self.p += 1;
        } else {
            panic!("expected '{}', got {:?}", s, self.peek());
        }
    }
    fn ident(&mut self) -> String {
        match self.peek().clone() {
            Tok::Ident(n) => {
                self.p += 1;
                n
            }
            t => panic!("expected identifier, got {:?}", t),
        }
    }

    fn program(&mut self) -> Prog {
        let mut globals = Vec::new();
        let mut funcs = Vec::new();
        loop {
            match self.peek().clone() {
                Tok::Kw("var") => {
                    self.p += 1;
                    let n = self.ident();
                    let e = if self.sym("=") {
                        self.p += 1;
                        self.expr()
                    } else {
                        Expr::Num(0.0)
                    };
                    self.eat(";");
                    globals.push((n, e));
                }
                Tok::Kw("fn") => {
                    self.p += 1;
                    let n = self.ident();
                    self.eat("(");
                    let mut ps = Vec::new();
                    if !self.sym(")") {
                        loop {
                            ps.push(self.ident());
                            if self.sym(",") {
                                self.p += 1;
                            } else {
                                break;
                            }
                        }
                    }
                    self.eat(")");
                    let body = self.block();
                    funcs.push(Func { name: n, params: ps, body });
                }
                Tok::Eof => break,
                t => panic!("unexpected {:?}", t),
            }
        }
        Prog { globals, funcs }
    }

    fn block(&mut self) -> Vec<Stmt> {
        self.eat("{");
        let mut v = Vec::new();
        while !self.sym("}") {
            v.push(self.stmt());
        }
        self.eat("}");
        v
    }

    // a var-declaration or an assignment, without trailing ';' (used by `for`)
    fn simple(&mut self) -> Stmt {
        if self.kw("var") {
            self.p += 1;
            let n = self.ident();
            let e = if self.sym("=") {
                self.p += 1;
                self.expr()
            } else {
                Expr::Num(0.0)
            };
            Stmt::VarS(n, e)
        } else {
            let n = self.ident();
            self.eat("=");
            let e = self.expr();
            Stmt::AssignS(n, e)
        }
    }

    fn stmt(&mut self) -> Stmt {
        if self.kw("var") {
            let s = self.simple();
            self.eat(";");
            return s;
        }
        if self.kw("if") {
            self.p += 1;
            self.eat("(");
            let c = self.expr();
            self.eat(")");
            let th = self.block();
            let el = if self.kw("else") {
                self.p += 1;
                if self.kw("if") {
                    vec![self.stmt()]
                } else {
                    self.block()
                }
            } else {
                Vec::new()
            };
            return Stmt::IfS(c, th, el);
        }
        if self.kw("while") {
            self.p += 1;
            self.eat("(");
            let c = self.expr();
            self.eat(")");
            let b = self.block();
            return Stmt::WhileS(c, b);
        }
        if self.kw("for") {
            self.p += 1;
            self.eat("(");
            let init = self.simple();
            self.eat(";");
            let cond = self.expr();
            self.eat(";");
            let inc = self.simple();
            self.eat(")");
            let b = self.block();
            return Stmt::ForS(Box::new(init), cond, Box::new(inc), b);
        }
        if self.kw("return") {
            self.p += 1;
            let e = if self.sym(";") { None } else { Some(self.expr()) };
            self.eat(";");
            return Stmt::ReturnS(e);
        }
        let e = self.expr();
        if self.sym("=") {
            if let Expr::Var(n) = &e {
                self.p += 1;
                let v = self.expr();
                self.eat(";");
                return Stmt::AssignS(n.clone(), v);
            }
            panic!("bad assignment target");
        }
        self.eat(";");
        Stmt::ExprS(e)
    }

    fn expr(&mut self) -> Expr {
        self.bin(1)
    }

    fn bin(&mut self, min: u32) -> Expr {
        let mut lhs = self.unary();
        loop {
            let (op, prec): (&'static str, u32) = match self.peek() {
                Tok::Sym(s) => match *s {
                    "||" => ("||", 1),
                    "&&" => ("&&", 2),
                    "==" => ("==", 3),
                    "!=" => ("!=", 3),
                    "<" => ("<", 4),
                    ">" => (">", 4),
                    "<=" => ("<=", 4),
                    ">=" => (">=", 4),
                    "+" => ("+", 5),
                    "-" => ("-", 5),
                    "*" => ("*", 6),
                    "/" => ("/", 6),
                    _ => break,
                },
                _ => break,
            };
            if prec < min {
                break;
            }
            self.p += 1;
            let rhs = self.bin(prec + 1);
            lhs = Expr::Bin(op, Box::new(lhs), Box::new(rhs));
        }
        lhs
    }

    fn unary(&mut self) -> Expr {
        if self.sym("-") {
            self.p += 1;
            return Expr::Un("-", Box::new(self.unary()));
        }
        if self.sym("!") {
            self.p += 1;
            return Expr::Un("!", Box::new(self.unary()));
        }
        self.primary()
    }

    fn primary(&mut self) -> Expr {
        match self.peek().clone() {
            Tok::Num(v) => {
                self.p += 1;
                Expr::Num(v)
            }
            Tok::Ident(n) => {
                self.p += 1;
                if self.sym("(") {
                    self.p += 1;
                    let mut args = Vec::new();
                    if !self.sym(")") {
                        loop {
                            args.push(self.expr());
                            if self.sym(",") {
                                self.p += 1;
                            } else {
                                break;
                            }
                        }
                    }
                    self.eat(")");
                    Expr::Call(n, args)
                } else {
                    Expr::Var(n)
                }
            }
            Tok::Sym("(") => {
                self.p += 1;
                let e = self.expr();
                self.eat(")");
                e
            }
            t => panic!("unexpected {:?}", t),
        }
    }
}

// ---------------------------------------------------------------- bytecode

#[derive(Clone, Copy)]
struct Ins {
    op: u8,
    a: u32,
    b: u32,
}

const CONST: u8 = 0;
const LOADL: u8 = 1;
const STOREL: u8 = 2;
const LOADG: u8 = 3;
const STOREG: u8 = 4;
const ADD: u8 = 5;
const SUB: u8 = 6;
const MUL: u8 = 7;
const DIV: u8 = 8;
const NEG: u8 = 9;
const NOT: u8 = 10;
const LT: u8 = 11;
const GT: u8 = 12;
const LE: u8 = 13;
const GE: u8 = 14;
const EQ: u8 = 15;
const NE: u8 = 16;
const AND: u8 = 17;
const OR: u8 = 18;
const JMP: u8 = 19;
const JZ: u8 = 20;
const CALL: u8 = 21;
const RET: u8 = 22;
const POP: u8 = 23;
const CALLB: u8 = 24;

struct FuncInfo {
    start: usize,
    nargs: usize,
    nlocals: usize,
}

struct FnC {
    locals: HashMap<String, u32>,
    nlocals: u32,
}

struct C {
    code: Vec<Ins>,
    consts: Vec<f64>,
    fidx: HashMap<String, usize>,
    fi: Vec<FuncInfo>,
    gidx: HashMap<String, usize>,
}

impl C {
    fn emit(&mut self, op: u8, a: u32, b: u32) -> usize {
        self.code.push(Ins { op, a, b });
        self.code.len() - 1
    }
    fn konst(&mut self, v: f64) -> u32 {
        self.consts.push(v);
        (self.consts.len() - 1) as u32
    }

    fn gen_expr(&mut self, e: &Expr, fc: &mut FnC) {
        match e {
            Expr::Num(v) => {
                let k = self.konst(*v);
                self.emit(CONST, k, 0);
            }
            Expr::Var(n) => {
                if let Some(&s) = fc.locals.get(n) {
                    self.emit(LOADL, s, 0);
                } else if let Some(&s) = self.gidx.get(n) {
                    self.emit(LOADG, s as u32, 0);
                } else {
                    panic!("unknown variable {}", n);
                }
            }
            Expr::Un(op, a) => {
                self.gen_expr(a, fc);
                self.emit(if *op == "-" { NEG } else { NOT }, 0, 0);
            }
            Expr::Bin(op, l, r) => {
                self.gen_expr(l, fc);
                self.gen_expr(r, fc);
                let i = match *op {
                    "+" => ADD,
                    "-" => SUB,
                    "*" => MUL,
                    "/" => DIV,
                    "<" => LT,
                    ">" => GT,
                    "<=" => LE,
                    ">=" => GE,
                    "==" => EQ,
                    "!=" => NE,
                    "&&" => AND,
                    "||" => OR,
                    _ => panic!("bad operator {}", op),
                };
                self.emit(i, 0, 0);
            }
            Expr::Call(name, args) => {
                let b = match name.as_str() {
                    "sqrt" => Some((0u8, 1u32)),
                    "sin" => Some((1, 1)),
                    "cos" => Some((2, 1)),
                    "putpx" => Some((3, 5)),
                    "show" => Some((4, 0)),
                    "clock" => Some((5, 0)),
                    _ => None,
                };
                if let Some((id, na)) = b {
                    for a in args {
                        self.gen_expr(a, fc);
                    }
                    assert_eq!(args.len() as u32, na, "bad builtin call {}", name);
                    self.emit(CALLB, id as u32, na);
                    return;
                }
                for a in args {
                    self.gen_expr(a, fc);
                }
                let f = *self.fidx.get(name).unwrap_or_else(|| panic!("unknown function {}", name));
                self.emit(CALL, f as u32, args.len() as u32);
            }
        }
    }

    fn gen_store(&mut self, name: &str, fc: &mut FnC) {
        if let Some(&s) = fc.locals.get(name) {
            self.emit(STOREL, s, 0);
        } else if let Some(&s) = self.gidx.get(name) {
            self.emit(STOREG, s as u32, 0);
        } else {
            panic!("unknown variable {}", name);
        }
    }

    fn gen_stmt(&mut self, s: &Stmt, fc: &mut FnC) {
        match s {
            Stmt::VarS(n, e) => {
                self.gen_expr(e, fc);
                let slot = fc.nlocals;
                fc.nlocals += 1;
                fc.locals.insert(n.clone(), slot);
                self.emit(STOREL, slot, 0);
            }
            Stmt::AssignS(n, e) => {
                self.gen_expr(e, fc);
                self.gen_store(n, fc);
            }
            Stmt::ExprS(e) => {
                self.gen_expr(e, fc);
                self.emit(POP, 0, 0);
            }
            Stmt::ReturnS(e) => {
                match e {
                    Some(e) => self.gen_expr(e, fc),
                    None => {
                        let k = self.konst(0.0);
                        self.emit(CONST, k, 0);
                    }
                }
                self.emit(RET, 0, 0);
            }
            Stmt::IfS(c, th, el) => {
                self.gen_expr(c, fc);
                let jz = self.emit(JZ, 0, 0);
                for s in th {
                    self.gen_stmt(s, fc);
                }
                let j = self.emit(JMP, 0, 0);
                self.code[jz].a = self.code.len() as u32;
                for s in el {
                    self.gen_stmt(s, fc);
                }
                self.code[j].a = self.code.len() as u32;
            }
            Stmt::WhileS(c, b) => {
                let start = self.code.len();
                self.gen_expr(c, fc);
                let jz = self.emit(JZ, 0, 0);
                for s in b {
                    self.gen_stmt(s, fc);
                }
                self.emit(JMP, start as u32, 0);
                self.code[jz].a = self.code.len() as u32;
            }
            Stmt::ForS(init, cond, inc, b) => {
                self.gen_stmt(init, fc);
                let start = self.code.len();
                self.gen_expr(cond, fc);
                let jz = self.emit(JZ, 0, 0);
                for s in b {
                    self.gen_stmt(s, fc);
                }
                self.gen_stmt(inc, fc);
                self.emit(JMP, start as u32, 0);
                self.code[jz].a = self.code.len() as u32;
            }
        }
    }
}

fn compile(p: Prog) -> (Vec<Ins>, Vec<f64>, Vec<FuncInfo>, HashMap<String, usize>) {
    let mut c = C {
        code: Vec::new(),
        consts: Vec::new(),
        fidx: HashMap::new(),
        fi: Vec::new(),
        gidx: HashMap::new(),
    };
    for (i, f) in p.funcs.iter().enumerate() {
        c.fidx.insert(f.name.clone(), i);
        c.fi.push(FuncInfo { start: 0, nargs: f.params.len(), nlocals: f.params.len() });
    }
    // global initialisers run first
    let mut fc0 = FnC { locals: HashMap::new(), nlocals: 0 };
    for (name, e) in &p.globals {
        let slot = c.gidx.len() as u32;
        c.gidx.insert(name.clone(), slot as usize);
        c.gen_expr(e, &mut fc0);
        c.emit(STOREG, slot, 0);
    }
    // then a call to main, patched once main is compiled
    let call_ip = c.emit(CALL, 0, 0);
    for (i, f) in p.funcs.iter().enumerate() {
        c.fi[i].start = c.code.len();
        let mut fc = FnC { locals: HashMap::new(), nlocals: f.params.len() as u32 };
        for (k, name) in f.params.iter().enumerate() {
            fc.locals.insert(name.clone(), k as u32);
        }
        for s in &f.body {
            c.gen_stmt(s, &mut fc);
        }
        let k = c.konst(0.0);
        c.emit(CONST, k, 0); // implicit `return 0` at end of body
        c.emit(RET, 0, 0);
        c.fi[i].nlocals = fc.nlocals as usize;
        eprintln!("fn {} start={} nargs={} nlocals={}", f.name, c.code.len(), f.params.len(), fc.nlocals);
    }
    let mi = *c.fidx.get("main").expect("program has no main function");
    c.code[call_ip].a = mi as u32;
    (c.code, c.consts, c.fi, c.gidx)
}

// ---------------------------------------------------------------- virtual machine

fn cu(v: f64) -> u8 {
    let x = (v * 255.0 + 0.5) as i64;
    if x < 0 {
        0
    } else if x > 255 {
        255
    } else {
        x as u8
    }
}

struct Vm {
    code: Vec<Ins>,
    consts: Vec<f64>,
    fi: Vec<FuncInfo>,
    globals: Vec<f64>,
    fb: Vec<[u8; 3]>,
    start: Instant,
    last: Instant,
    frames: u32,
    quiet: bool,
}

impl Vm {
    fn run(&mut self) {
        let code = self.code.as_slice();
        let consts = self.consts.as_slice();
        let fi = self.fi.as_slice();
        let globals = &mut self.globals;
        let fb = &mut self.fb;
        let last = &mut self.last;
        let nframes = &mut self.frames;
        let quiet = self.quiet;
        let start = self.start;
        let mut stack: Vec<f64> = Vec::with_capacity(1 << 16);
        let mut frames: Vec<(usize, usize, usize)> = Vec::new();
        let mut ip = 0usize;
        let mut base = 0usize;
        loop {
            let ins = code[ip];
            ip += 1;
            match ins.op {
                CONST => stack.push(consts[ins.a as usize]),
                LOADL => {
                    let i = base + ins.a as usize;
                    if i >= stack.len() {
                        eprintln!("LOADL oob ip={} base={} slot={} len={}", ip, base, ins.a, stack.len());
                    }
                    let v = stack[i];
                    stack.push(v);
                }
                STOREL => {
                    let v = stack.pop().unwrap();
                    let i = base + ins.a as usize;
                    if i >= stack.len() {
                        eprintln!("STOREL oob ip={} base={} slot={} len={}", ip, base, ins.a, stack.len());
                    }
                    stack[i] = v;
                }
                LOADG => stack.push(globals[ins.a as usize]),
                STOREG => globals[ins.a as usize] = stack.pop().unwrap(),
                ADD => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(b + a);
                }
                SUB => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(b - a);
                }
                MUL => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(b * a);
                }
                DIV => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(b / a);
                }
                NEG => {
                    let v = stack.pop().unwrap();
                    stack.push(-v);
                }
                NOT => {
                    let v = stack.pop().unwrap();
                    stack.push(if v == 0.0 { 1.0 } else { 0.0 });
                }
                LT => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if b < a { 1.0 } else { 0.0 });
                }
                GT => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if b > a { 1.0 } else { 0.0 });
                }
                LE => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if b <= a { 1.0 } else { 0.0 });
                }
                GE => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if b >= a { 1.0 } else { 0.0 });
                }
                EQ => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if b == a { 1.0 } else { 0.0 });
                }
                NE => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if b != a { 1.0 } else { 0.0 });
                }
                AND => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if a != 0.0 && b != 0.0 { 1.0 } else { 0.0 });
                }
                OR => {
                    let (a, b) = (stack.pop().unwrap(), stack.pop().unwrap());
                    stack.push(if a != 0.0 || b != 0.0 { 1.0 } else { 0.0 });
                }
                JMP => ip = ins.a as usize,
                JZ => {
                    if stack.pop().unwrap() == 0.0 {
                        ip = ins.a as usize;
                    }
                }
                CALL => {
                    let f = &fi[ins.a as usize];
                    let nargs = ins.b as usize;
                    let newbase = stack.len() - nargs;
                    while stack.len() < newbase + f.nlocals {
                        stack.push(0.0);
                    }
                    frames.push((newbase, ip, base));
                    base = newbase;
                    ip = f.start;
                }
                RET => {
                    let v = stack.pop().unwrap();
                    let (nb, r, cb) = frames.pop().unwrap();
                    stack.truncate(nb);
                    base = cb;
                    ip = r;
                    stack.push(v);
                    if frames.is_empty() {
                        break; // returned from main
                    }
                }
                POP => {
                    stack.pop();
                }
                CALLB => match ins.a {
                    0 => {
                        let x = stack.pop().unwrap();
                        stack.push(x.sqrt());
                    }
                    1 => {
                        let x = stack.pop().unwrap();
                        stack.push(x.sin());
                    }
                    2 => {
                        let x = stack.pop().unwrap();
                        stack.push(x.cos());
                    }
                    3 => {
                        // putpx(x, y, r, g, b)
                        let b = stack.pop().unwrap();
                        let g = stack.pop().unwrap();
                        let r = stack.pop().unwrap();
                        let y = stack.pop().unwrap();
                        let x = stack.pop().unwrap();
                        let (xi, yi) = (x as usize, y as usize);
                        if xi < W && yi < H {
                            fb[yi * W + xi] = [cu(r), cu(g), cu(b)];
                        }
                        stack.push(0.0);
                    }
                    4 => {
                        // show(): draw the frame as one string of half blocks
                        let mut s = String::with_capacity(W * 45 * 24 + 16);
                        s.push_str("\x1b[H");
                        let mut pf: Option<[u8; 3]> = None;
                        let mut pb: Option<[u8; 3]> = None;
                        for row in 0..45 {
                            for x in 0..W {
                                let top = fb[row * 2 * W + x];
                                let bot = fb[(row * 2 + 1) * W + x];
                                if pf != Some(top) {
                                    let _ = write!(s, "\x1b[38;2;{};{};{}m", top[0], top[1], top[2]);
                                    pf = Some(top);
                                }
                                if pb != Some(bot) {
                                    let _ = write!(s, "\x1b[48;2;{};{};{}m", bot[0], bot[1], bot[2]);
                                    pb = Some(bot);
                                }
                                s.push('\u{2580}');
                            }
                        }
                        if !quiet {
                            print!("{}", s);
                            io::stdout().flush().unwrap();
                        }
                        // pace to about 20 frames per second
                        let target = *last + Duration::from_millis(50);
                        let now = Instant::now();
                        if now < target {
                            thread::sleep(target - now);
                        }
                        *last = target.max(now);
                        *nframes += 1;
                        stack.push(0.0);
                    }
                    5 => stack.push(start.elapsed().as_secs_f64()),
                    _ => unreachable!(),
                },
                _ => unreachable!(),
            }
        }
    }
}

// ---------------------------------------------------------------- main

fn main() {
    let secs: f64 = env::args()
        .nth(1)
        .and_then(|a| a.parse().ok())
        .unwrap_or(12.0);
    let src = include_str!("ray.glim");
    let prog = Parser::new(lex(src)).program();
    let (code, consts, fi, gidx) = compile(prog);
    let mut globals = vec![0.0; gidx.len()];
    eprintln!("globals len {}", globals.len());
    if let Some(&i) = gidx.get("dur") {
        globals[i] = secs; // the host passes the run length to the program
    }
    let now = Instant::now();
    let mut vm = Vm {
        code,
        consts,
        fi,
        globals,
        fb: vec![[0, 0, 0]; W * H],
        start: now,
        last: now,
        frames: 0,
        quiet: !io::stdout().is_terminal(),
    };
    print!("\x1b[2J\x1b[?25l"); // clear screen, hide cursor
    let _ = io::stdout().flush();
    vm.run();
    print!("\x1b[?25h\r\n"); // show cursor again
    let _ = io::stdout().flush();
    eprintln!(
        "{:.1} frames/s ({} frames in {:.2}s)",
        vm.frames as f64 / vm.start.elapsed().as_secs_f64(),
        vm.frames,
        vm.start.elapsed().as_secs_f64()
    );
}
