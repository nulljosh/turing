"""HumanEval in Plank, Joshua's own language: MultiPL-E's Rust problems (MIT) turned into Plank ones, never trained on.

Rust writes every type and value out, and each has one Plank twin: Vec<isize> is [int], String::from("a") is "a",
Option<T> is T?, HashMap::from([(k, v)]) is [k: v]. So the translation is a handful of rewrites and nobody wrote an
answer. A problem that does not carry over whole is dropped, never bent.

    python3 eval/plank_tasks.py --check
"""
import re
import sys

NAMES = {"isize": "int", "usize": "int", "i64": "int", "f64": "float", "String": "str", "bool": "bool"}
RESERVED = {"fn", "let", "var", "if", "else", "for", "while", "in", "match", "struct", "enum", "nil", "try", "catch",
            "throw", "return", "break", "continue", "import", "and", "or", "not", "true", "false", "unsafe", "extern"}


def split_top(text):
    """A comma list cut at its own commas, not those inside brackets or strings."""
    out, depth, quoted, last, i = [], 0, False, 0, 0
    while i < len(text):
        c = text[i]
        if quoted:
            if c == "\\":
                i += 1
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c in "([{<":
            depth += 1
        elif c in ")]}>":
            depth -= 1
        elif c == "," and not depth:
            out.append(text[last:i].strip())
            last = i + 1
        i += 1
    return [p for p in out + [text[last:].strip()] if p]


def plank_type(rust):
    """A Rust type in Plank, or None when it has no twin."""
    rust = rust.strip()
    if rust in NAMES:
        return NAMES[rust]
    m = re.fullmatch(r"(Vec|Option|HashMap)<(.*)>", rust, re.S)
    if m:
        parts = [plank_type(p) for p in split_top(m[2])]
        if None in parts or len(parts) != (2 if m[1] == "HashMap" else 1):
            return None
        return {"Vec": "[{}]", "Option": "{}?", "HashMap": "[{}: {}]"}[m[1]].format(*parts)
    if rust.startswith("(") and rust.endswith(")"):
        parts = [plank_type(p) for p in split_top(rust[1:-1])]
        return None if None in parts or len(parts) < 2 else "(" + ", ".join(parts) + ")"
    return None


def plank_value(rust):
    """A Rust literal in Plank, or None."""
    rust = rust.strip()
    if re.fullmatch(r"-?\d+(\.\d+)?|true|false", rust):
        return rust
    if rust == "None":
        return "nil"
    m = re.fullmatch(r'String::from\(("(?:[^"\\]|\\.)*")\)', rust, re.S)
    if m:  # Plank knows these escapes only, and \( would start an interpolation
        return m[1] if not re.search(r'\\[^nrt"\\0]', m[1].replace("\\\\", "")) else None
    if re.fullmatch(r"Vec::<.*>::new\(\)", rust):
        return "[]"
    for start, end, shape in (("vec![", "]", "[{}]"), ("Some(", ")", "{}"), ("(", ")", "({})")):
        if rust.startswith(start) and rust.endswith(end):
            parts = [plank_value(p) for p in split_top(rust[len(start):-1])]
            return None if None in parts else shape.format(", ".join(parts))
    m = re.fullmatch(r"HashMap::from\(\[(.*)\]\)", rust, re.S)
    if m:
        pairs = [split_top(p[1:-1]) for p in split_top(m[1])]
        parts = [[plank_value(v) for v in p] for p in pairs]
        return None if any(len(p) != 2 or None in p for p in parts) else "[" + (", ".join(f"{k}: {v}" for k, v in parts) or ":") + "]"
    return None


def plank_call(rust):
    """f(a, b) with its values in Plank, or None."""
    m = re.fullmatch(r"(\w+)\((.*)\)", rust.strip(), re.S)
    parts = [plank_value(p) for p in split_top(m[2])] if m else [None]
    return None if None in parts else f"{m[1]}({', '.join(parts)})"


def plank_task(row):
    """{id, prompt, tests} for one MultiPL-E Rust row, or None when it does not carry over whole."""
    lines = [ln for ln in row["prompt"].split("\n") if ln.strip()]
    head = re.fullmatch(r"fn (\w+)\((.*)\) -> (.+?) \{", lines[-1].strip())
    if not head:
        return None
    args = [a.split(":", 1) for a in split_top(head[2])]
    types = [plank_type(t) for _, t in args] + [plank_type(head[3])]
    if None in types or {n.strip() for n, _ in args} & RESERVED:
        return None
    says = []
    for ln in lines[:-1]:
        if not ln.startswith("///"):
            continue  # a use line
        text = ln[3:].strip()
        call = plank_call(text[4:]) if text.startswith(">>> ") else plank_value(text)
        text = (">>> " if text.startswith(">>> ") else "") + call if call else text
        if re.search(r"vec!|String::from|HashMap|Some\(|Vec::", text):
            return None
        says.append("# " + re.sub(r"\bvectors?\b", lambda m: "list" + "s" * m[0].endswith("s"), text).replace("None", "nil"))
    params = ", ".join(f"{n.strip()}: {t}" for (n, _), t in zip(args, types))
    sig = f"fn {head[1]}({params}) -> {types[-1]}"
    tests = []
    for body in re.findall(r"assert_eq!\((.*)\);$", row["tests"], re.M):
        parts = split_top(body)
        call = plank_call(parts[0].replace("candidate(", head[1] + "(", 1)) if len(parts) == 2 else None
        value = plank_value(parts[1]) if call else None
        if not call or value is None:
            return None
        tests.append(f"  assert({call} == {value})")
    if not tests:
        return None
    return {"id": row["name"], "prompt": "\n".join(says + [sig + " {"]), "tests": "fn main() {\n" + "\n".join(tests) + '\n  print("ok")\n}\n'}


def check():
    """The rewrites, on small rows of our own."""
    assert plank_type("HashMap<String, Vec<(isize, f64)>>") == "[str: [(int, float)]]" and plank_type("&str") is None
    assert plank_value('vec![String::from("a, b"), String::from("c")]') == '["a, b", "c"]'
    assert plank_value("Some((1, 2.5))") == "(1, 2.5)" and plank_value("Vec::<isize>::new()") == "[]" and plank_value("x + 1") is None
    assert plank_value('HashMap::from([(String::from("a"), 1)])') == '["a": 1]' and plank_value("HashMap::from([])") == "[:]"
    row = {"name": "X_0_most", "prompt": "/// The most common of a vector, or None.\n/// >>> most(vec![1, 1])\n/// Some(1)\nfn most(xs: Vec<isize>) -> Option<isize> {\n",
           "tests": "}\n\nfn main() {\n    let candidate = most;\n    assert_eq!(candidate(vec![1, 1]), Some(1));\n    assert_eq!(candidate(Vec::<isize>::new()), None);\n}\n"}
    task = plank_task(row)
    assert task["prompt"] == "# The most common of a list, or nil.\n# >>> most([1, 1])\n# 1\nfn most(xs: [int]) -> int? {", task
    assert "  assert(most([1, 1]) == 1)\n  assert(most([]) == nil)" in task["tests"], task
    assert plank_task(dict(row, tests="")) is None
    print("plank_tasks ok")


if __name__ == "__main__":
    check() if "--check" in sys.argv else sys.exit(__doc__)
