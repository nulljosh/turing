# Tape's compiler, written in Tape.
#
# It reads a Tape program as text and writes that program for Tape's machine: the word TAPE, a version, where to
# start, the instructions, and the text of the string literals, every number packed small. Give it this file and it
# writes itself, byte for byte. docs/TAPE.md describes the language; app/tape_vm.py is the machine.
#
# It works in one pass. Each function below reads tokens and writes instructions as it goes. A jump or a call whose
# target is not known yet leaves a gap, and the gap is filled in once the target is.

# the machine's instructions
var HALT = 0
var PUSH = 1
var LOADL = 2
var STOREL = 3
var LOADG = 4
var STOREG = 5
var LOAD = 6
var STORE = 7
var ADD = 8
var SUB = 9
var MUL = 10
var DIV = 11
var MOD = 12
var EQ = 13
var NE = 14
var LT = 15
var LE = 16
var GT = 17
var GE = 18
var NOT = 19
var NEG = 20
var JMP = 21
var JZ = 22
var CALL = 23
var RET = 24
var ENTER = 25
var POP = 26
var GETC = 27
var PUTC = 28
var PUTN = 29
var PUTS = 30
var PLOT = 31
var ALLOC = 32
var EXIT = 33

# kinds of token. A piece of punctuation that is one character long is its own character's number.
var T_END = 0
var T_NUM = 1
var T_NAME = 2
var T_STR = 3
var T_EQ = 200
var T_NE = 201
var T_LE = 202
var T_GE = 203
var K_FN = 210
var K_VAR = 211
var K_IF = 212
var K_ELSE = 213
var K_WHILE = 214
var K_RETURN = 215
var K_BREAK = 216
var K_CONTINUE = 217
var K_AND = 218
var K_OR = 219
var K_NOT = 220

# how much there is room for
var STRBASE = 256
var MAX_CODE = 200000
var MAX_DATA = 60000
var MAX_NAMES = 512
var MAX_FIXES = 20000

# the source text, one character a cell, and where the reading has got to
var src
var srclen
var pos
var line

# the token just read: its kind, its number or where its text starts, its length, and whether a new line came before it
var tok
var tokval
var toklen
var toknl

# what is written: instructions, and the text of string literals
var code
var ncode
var data
var ndata
var entry

# functions, in rows of 4: where the name starts, how long it is, the function's address, how many parameters
var funcs
var nfuncs
# global variables, in rows of 3: name start, name length, starting value. A global's row is its cell on the tape.
var globs
var nglobs
# local variables, in rows of 3: name start, name length, slot. Newer ones hide older ones of the same name.
var locals
var nlocals
var nslots
var maxslots
# calls waiting for their function, in rows of 5: where in the code, name start, name length, arguments given, line
var fixes
var nfixes

# what the expression just read can be assigned to: 0 nothing, 1 a local, 2 a global, 3 a cell of the tape
var lv
# the loop being read: where continue goes, the last break waiting for its end, and whether there is one at all
var looptop
var breaks
var inloop

fn fail(msg) {
  putc('!')
  puts("line ")
  putn(line)
  puts(": ")
  puts(msg)
  exit(1)
}

fn fail_name(msg, start, len) {
  putc('!')
  puts("line ")
  putn(line)
  puts(": ")
  puts(msg)
  var i = 0
  while i < len {
    putc(src[start + i])
    i = i + 1
  }
  exit(1)
}

fn is_letter(c) {
  return (c >= 'a' and c <= 'z') or (c >= 'A' and c <= 'Z') or c == '_'
}

fn is_digit(c) {
  return c >= '0' and c <= '9'
}

# Is the piece of source at start, len long, this word?
fn same(start, len, word) {
  var i = 0
  while i < len {
    if word[i] != src[start + i] {
      return 0
    }
    i = i + 1
  }
  return word[len] == 0
}

# Are two pieces of the source the same text?
fn same_text(a, b, len) {
  var i = 0
  while i < len {
    if src[a + i] != src[b + i] {
      return 0
    }
    i = i + 1
  }
  return 1
}

fn has(text, c) {
  var i = 0
  while text[i] != 0 {
    if text[i] == c {
      return 1
    }
    i = i + 1
  }
  return 0
}

fn emit(word) {
  if ncode >= MAX_CODE {
    fail("the program is too big")
  }
  code[ncode] = word
  ncode = ncode + 1
}

fn emit2(op, arg) {
  emit(op)
  emit(arg)
}

fn add_data(c) {
  if ndata >= MAX_DATA {
    fail("too much text in strings")
  }
  data[ndata] = c
  ndata = ndata + 1
}

# ---- reading tokens

fn keyword(start, len) {
  if same(start, len, "fn") { return K_FN }
  if same(start, len, "var") { return K_VAR }
  if same(start, len, "if") { return K_IF }
  if same(start, len, "else") { return K_ELSE }
  if same(start, len, "while") { return K_WHILE }
  if same(start, len, "return") { return K_RETURN }
  if same(start, len, "break") { return K_BREAK }
  if same(start, len, "continue") { return K_CONTINUE }
  if same(start, len, "and") { return K_AND }
  if same(start, len, "or") { return K_OR }
  if same(start, len, "not") { return K_NOT }
  return T_NAME
}

# The character a backslash stands in front of.
fn escape() {
  var c = src[pos]
  pos = pos + 1
  if c == 'n' { return 10 }
  if c == 't' { return 9 }
  if c == '0' { return 0 }
  return c
}

fn next() {
  toknl = 0
  while pos < srclen {
    var c = src[pos]
    if c == 10 {
      toknl = 1
      line = line + 1
      pos = pos + 1
    } else if c == ' ' or c == 9 or c == 13 {
      pos = pos + 1
    } else if c == '#' {
      while pos < srclen and src[pos] != 10 {
        pos = pos + 1
      }
    } else {
      break
    }
  }
  if pos >= srclen {
    tok = T_END
    return 0
  }
  var c = src[pos]
  if is_digit(c) {
    var n = 0
    while is_digit(src[pos]) {
      if n >= 100000000 {
        fail("a number this big does not fit")
      }
      n = n * 10 + src[pos] - '0'
      pos = pos + 1
    }
    tok = T_NUM
    tokval = n
    return 0
  }
  if is_letter(c) {
    var start = pos
    while is_letter(src[pos]) or is_digit(src[pos]) {
      pos = pos + 1
    }
    tokval = start
    toklen = pos - start
    tok = keyword(start, toklen)
    return 0
  }
  if c == '\'' {
    var v = src[pos + 1]
    pos = pos + 2
    if v == '\\' {
      v = escape()
    }
    if src[pos] != '\'' {
      fail("a character needs a closing quote")
    }
    pos = pos + 1
    tok = T_NUM
    tokval = v
    return 0
  }
  if c == '"' {
    pos = pos + 1
    tok = T_STR
    tokval = STRBASE + ndata
    while src[pos] != '"' {
      if pos >= srclen or src[pos] == 10 {
        fail("a string needs a closing quote")
      }
      var ch = src[pos]
      pos = pos + 1
      if ch == '\\' {
        ch = escape()
      }
      add_data(ch)
    }
    pos = pos + 1
    add_data(0)
    return 0
  }
  var two = 0
  if src[pos + 1] == '=' {
    if c == '=' { two = T_EQ }
    if c == '!' { two = T_NE }
    if c == '<' { two = T_LE }
    if c == '>' { two = T_GE }
  }
  if two != 0 {
    pos = pos + 2
    tok = two
    return 0
  }
  if has("(){}[],=<>+-*/%", c) {
    pos = pos + 1
    tok = c
    return 0
  }
  fail("this character means nothing here")
}

fn expect(kind, what) {
  if tok != kind {
    fail(what)
  }
  next()
}

# ---- names

# The slot of a local variable, or -1.
fn find_local(start, len) {
  var i = nlocals - 1
  while i >= 0 {
    var row = locals + i * 3
    if row[1] == len and same_text(row[0], start, len) {
      return row[2]
    }
    i = i - 1
  }
  return -1
}

# The cell of a global variable, or -1.
fn find_global(start, len) {
  var i = 0
  while i < nglobs {
    var row = globs + i * 3
    if row[1] == len and same_text(row[0], start, len) {
      return i
    }
    i = i + 1
  }
  return -1
}

# The row of a function, or 0.
fn find_func(start, len) {
  var i = 0
  while i < nfuncs {
    var row = funcs + i * 4
    if row[1] == len and same_text(row[0], start, len) {
      return row
    }
    i = i + 1
  }
  return 0
}

fn func_called(word) {
  var i = 0
  while i < nfuncs {
    var row = funcs + i * 4
    if same(row[0], row[1], word) {
      return row
    }
    i = i + 1
  }
  return 0
}

fn add_local(start, len) {
  if nlocals >= MAX_NAMES {
    fail("too many variables in one function")
  }
  var row = locals + nlocals * 3
  row[0] = start
  row[1] = len
  row[2] = nslots
  nlocals = nlocals + 1
  nslots = nslots + 1
  if nslots > maxslots {
    maxslots = nslots
  }
}

# The instruction behind a built-in word, or 0.
fn builtin(start, len) {
  if same(start, len, "getc") { return GETC }
  if same(start, len, "putc") { return PUTC }
  if same(start, len, "putn") { return PUTN }
  if same(start, len, "puts") { return PUTS }
  if same(start, len, "plot") { return PLOT }
  if same(start, len, "alloc") { return ALLOC }
  if same(start, len, "exit") { return EXIT }
  return 0
}

fn builtin_takes(op) {
  if op == GETC { return 0 }
  if op == PLOT { return 3 }
  return 1
}

# ---- expressions. Each of these leaves instructions that put one number on the stack.

# A call: the name has been read and the token is its opening bracket.
fn call(start, len) {
  var at = line
  next()
  var n = 0
  if tok != ')' {
    expr()
    n = 1
    while tok == ',' {
      next()
      expr()
      n = n + 1
    }
  }
  expect(')', "expected ) after the arguments")
  var op = builtin(start, len)
  if op != 0 {
    if n != builtin_takes(op) {
      line = at
      fail_name("wrong number of arguments for ", start, len)
    }
    emit(op)
  } else {
    if nfixes >= MAX_FIXES {
      fail("too many calls")
    }
    var row = fixes + nfixes * 5
    row[0] = ncode + 1
    row[1] = start
    row[2] = len
    row[3] = n
    row[4] = at
    nfixes = nfixes + 1
    emit(CALL)
    emit(0)
    emit(n)
  }
  lv = 0
}

fn primary() {
  lv = 0
  if tok == T_NUM or tok == T_STR {
    emit2(PUSH, tokval)
    next()
    return 0
  }
  if tok == '(' {
    next()
    expr()
    expect(')', "expected )")
    lv = 0
    return 0
  }
  if tok != T_NAME {
    fail("expected a value here")
  }
  var start = tokval
  var len = toklen
  next()
  if tok == '(' and toknl == 0 {
    call(start, len)
    return 0
  }
  var slot = find_local(start, len)
  if slot >= 0 {
    emit2(LOADL, slot)
    lv = 1
    return 0
  }
  slot = find_global(start, len)
  if slot >= 0 {
    emit2(LOADG, slot)
    lv = 2
    return 0
  }
  fail_name("no variable named ", start, len)
}

# a[i] is the cell i places along the tape from a.
fn postfix() {
  primary()
  while tok == '[' and toknl == 0 {
    next()
    expr()
    expect(']', "expected ]")
    emit(ADD)
    emit(LOAD)
    lv = 3
  }
}

fn unary() {
  if tok == '-' {
    next()
    unary()
    emit(NEG)
    lv = 0
  } else {
    postfix()
  }
}

fn term() {
  unary()
  while tok == '*' or tok == '/' or tok == '%' {
    var op = MUL
    if tok == '/' { op = DIV }
    if tok == '%' { op = MOD }
    next()
    unary()
    emit(op)
    lv = 0
  }
}

fn sum() {
  term()
  while tok == '+' or tok == '-' {
    var op = ADD
    if tok == '-' { op = SUB }
    next()
    term()
    emit(op)
    lv = 0
  }
}

fn compare() {
  sum()
  var op = 0
  if tok == T_EQ { op = EQ }
  if tok == T_NE { op = NE }
  if tok == '<' { op = LT }
  if tok == T_LE { op = LE }
  if tok == '>' { op = GT }
  if tok == T_GE { op = GE }
  if op != 0 {
    next()
    sum()
    emit(op)
    lv = 0
  }
}

fn negation() {
  if tok == K_NOT {
    next()
    negation()
    emit(NOT)
    lv = 0
  } else {
    compare()
  }
}

# a and b: b is only worked out when a is true.
fn both() {
  negation()
  while tok == K_AND {
    next()
    var first = ncode + 1
    emit2(JZ, 0)
    negation()
    var second = ncode + 1
    emit2(JZ, 0)
    emit2(PUSH, 1)
    var done = ncode + 1
    emit2(JMP, 0)
    code[first] = ncode
    code[second] = ncode
    emit2(PUSH, 0)
    code[done] = ncode
    lv = 0
  }
}

# a or b: b is only worked out when a is false.
fn expr() {
  both()
  while tok == K_OR {
    next()
    var first = ncode + 1
    emit2(JZ, 0)
    emit2(PUSH, 1)
    var yes = ncode + 1
    emit2(JMP, 0)
    code[first] = ncode
    both()
    var second = ncode + 1
    emit2(JZ, 0)
    emit2(PUSH, 1)
    var done = ncode + 1
    emit2(JMP, 0)
    code[second] = ncode
    emit2(PUSH, 0)
    code[yes] = ncode
    code[done] = ncode
    lv = 0
  }
}

# ---- statements. Each of these leaves the stack as it found it.

# A variable made inside a block is gone at the end of it, and its slot is free again.
fn block() {
  expect('{', "expected {")
  var names = nlocals
  var slots = nslots
  while tok != '}' {
    if tok == T_END {
      fail("a block needs a closing }")
    }
    statement()
  }
  next()
  nlocals = names
  nslots = slots
}

fn if_statement() {
  next()
  expr()
  var skip = ncode + 1
  emit2(JZ, 0)
  block()
  if tok == K_ELSE {
    next()
    var done = ncode + 1
    emit2(JMP, 0)
    code[skip] = ncode
    if tok == K_IF {
      if_statement()
    } else {
      block()
    }
    code[done] = ncode
  } else {
    code[skip] = ncode
  }
}

# Every break in a loop is a jump with a gap. The gaps are chained through each other until the loop's end is known.
fn while_statement() {
  next()
  var old_top = looptop
  var old_breaks = breaks
  var old_in = inloop
  looptop = ncode
  breaks = 0
  inloop = 1
  expr()
  var out = ncode + 1
  emit2(JZ, 0)
  block()
  emit2(JMP, looptop)
  code[out] = ncode
  while breaks != 0 {
    var link = code[breaks]
    code[breaks] = ncode
    breaks = link
  }
  looptop = old_top
  breaks = old_breaks
  inloop = old_in
}

fn statement() {
  if tok == K_VAR {
    next()
    if tok != T_NAME {
      fail("expected a name after var")
    }
    var start = tokval
    var len = toklen
    next()
    if tok == '=' {
      next()
      expr()
    } else {
      emit2(PUSH, 0)
    }
    add_local(start, len)
    emit2(STOREL, nslots - 1)
    return 0
  }
  if tok == K_IF {
    if_statement()
    return 0
  }
  if tok == K_WHILE {
    while_statement()
    return 0
  }
  if tok == K_RETURN {
    next()
    if tok == '}' or toknl == 1 {
      emit2(PUSH, 0)
    } else {
      expr()
    }
    emit(RET)
    return 0
  }
  if tok == K_BREAK or tok == K_CONTINUE {
    if inloop == 0 {
      fail("break and continue belong inside a loop")
    }
    if tok == K_BREAK {
      emit2(JMP, breaks)
      breaks = ncode - 1
    } else {
      emit2(JMP, looptop)
    }
    next()
    return 0
  }
  expr()
  if tok != '=' {
    emit(POP)
    return 0
  }
  # An assignment. The instructions just written fetch the value; take the fetch back off and store there instead.
  if lv == 0 {
    fail("only a variable or a cell can be given a value")
  }
  var kind = lv
  var slot = 0
  if kind == 3 {
    ncode = ncode - 1
  } else {
    slot = code[ncode - 1]
    ncode = ncode - 2
  }
  next()
  expr()
  if kind == 1 { emit2(STOREL, slot) }
  if kind == 2 { emit2(STOREG, slot) }
  if kind == 3 { emit(STORE) }
}

# ---- the top of a program: functions and global variables

fn param() {
  if tok != T_NAME {
    fail("expected a parameter's name")
  }
  add_local(tokval, toklen)
  next()
}

fn function() {
  next()
  if tok != T_NAME {
    fail("expected a name after fn")
  }
  var start = tokval
  var len = toklen
  if builtin(start, len) != 0 {
    fail_name("this name is built in: ", start, len)
  }
  if find_func(start, len) != 0 {
    fail_name("two functions named ", start, len)
  }
  if nfuncs >= MAX_NAMES {
    fail("too many functions")
  }
  next()
  expect('(', "expected ( after the function's name")
  nlocals = 0
  nslots = 0
  maxslots = 0
  if tok != ')' {
    param()
    while tok == ',' {
      next()
      param()
    }
  }
  expect(')', "expected ) after the parameters")
  var row = funcs + nfuncs * 4
  row[0] = start
  row[1] = len
  row[2] = ncode
  row[3] = nslots
  nfuncs = nfuncs + 1
  var params = nslots
  var room = ncode + 1
  emit2(ENTER, 0)
  block()
  emit2(PUSH, 0)
  emit(RET)
  code[room] = maxslots - params
}

fn global() {
  next()
  if tok != T_NAME {
    fail("expected a name after var")
  }
  if find_global(tokval, toklen) >= 0 {
    fail_name("two global variables named ", tokval, toklen)
  }
  if nglobs >= STRBASE {
    fail("too many global variables")
  }
  var row = globs + nglobs * 3
  row[0] = tokval
  row[1] = toklen
  row[2] = 0
  nglobs = nglobs + 1
  next()
  if tok == '=' {
    next()
    var sign = 1
    if tok == '-' {
      sign = -1
      next()
    }
    if tok != T_NUM {
      fail("a global variable starts as a plain number")
    }
    row[2] = sign * tokval
    next()
  }
}

# Fill in every call, then write where the program starts: set the globals, call main, stop.
fn finish() {
  var i = 0
  while i < nfixes {
    var fix = fixes + i * 5
    line = fix[4]
    var f = find_func(fix[1], fix[2])
    if f == 0 {
      fail_name("no function named ", fix[1], fix[2])
    }
    if f[3] != fix[3] {
      fail_name("wrong number of arguments for ", fix[1], fix[2])
    }
    code[fix[0]] = f[2]
    i = i + 1
  }
  var main_row = func_called("main")
  if main_row == 0 {
    fail("there is no function named main")
  }
  if main_row[3] != 0 {
    fail("main takes no parameters")
  }
  entry = ncode
  i = 0
  while i < nglobs {
    var value = globs[i * 3 + 2]
    if value != 0 {
      emit2(PUSH, value)
      emit2(STOREG, i)
    }
    i = i + 1
  }
  emit(CALL)
  emit(main_row[2])
  emit(0)
  emit(HALT)
}

# ---- writing the program out

# A whole number packed small: seven bits a byte, the sign folded into the lowest bit.
fn put_number(n) {
  var z = n * 2
  if n < 0 {
    z = 0 - n * 2 - 1
  }
  while z >= 128 {
    putc(z % 128 + 128)
    z = z / 128
  }
  putc(z)
}

fn write() {
  putc('T')
  putc('A')
  putc('P')
  putc('E')
  putc(1)
  put_number(entry)
  put_number(ncode)
  var i = 0
  while i < ncode {
    put_number(code[i])
    i = i + 1
  }
  put_number(ndata)
  i = 0
  while i < ndata {
    put_number(data[i])
    i = i + 1
  }
}

fn main() {
  code = alloc(MAX_CODE)
  data = alloc(MAX_DATA)
  funcs = alloc(MAX_NAMES * 4)
  globs = alloc(STRBASE * 3)
  locals = alloc(MAX_NAMES * 3)
  fixes = alloc(MAX_FIXES * 5)
  src = alloc(0)
  var c = getc()
  while c >= 0 {
    alloc(1)
    src[srclen] = c
    srclen = srclen + 1
    c = getc()
  }
  alloc(2)
  line = 1
  next()
  while tok != T_END {
    if tok == K_FN {
      function()
    } else if tok == K_VAR {
      global()
    } else {
      fail("expected fn or var here")
    }
  }
  finish()
  write()
}
