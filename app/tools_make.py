"""Finished files from your words: Word, PDF, PowerPoint, Excel and web pages, built on this computer with app/office.py.

    turn ~/notes.md into a word document      convert ~/notes.md to pdf      make slides from ~/notes.md
    turn ~/sales.csv into a spreadsheet       convert ~/book.xlsx to csv     make a presentation about whales
    convert ~/sales.csv to json               convert ~/people.json to csv

convert_file reads any document she can read and writes the new one beside it, never over a file. make_slides has the biggest
local model draft an outline first, then draws the deck itself, so with no model it says so instead of making an empty one.
"""
import csv
import io
import json
import os
import re

import office
import office_pages
import tools_undo
from tools_files import HOME, _home, _short  # noqa: F401  (the home-folder fence every file tool shares)

HEADLESS = os.environ.get("SAMANTHA_HEADLESS") == "1"
KINDS = {"word": "docx", "word document": "docx", "word doc": "docx", "word file": "docx", "docx": "docx", "doc": "docx", "pdf": "pdf", "pdf file": "pdf",
         "powerpoint": "pptx", "powerpoint presentation": "pptx", "presentation": "pptx", "slides": "pptx", "slide deck": "pptx", "slideshow": "pptx",
         "deck": "pptx", "pptx": "pptx", "excel": "xlsx", "excel file": "xlsx", "excel spreadsheet": "xlsx", "spreadsheet": "xlsx", "xlsx": "xlsx",
         "web page": "html", "webpage": "html", "html": "html", "html page": "html", "csv": "csv", "csv file": "csv", "json": "json", "json file": "json", "markdown": "md", "md": "md",
         "text": "txt", "plain text": "txt", "text file": "txt", "txt": "txt"}
_KIND = "|".join(sorted(map(re.escape, KINDS), key=len, reverse=True))
_ROWS = (".csv", ".tsv", ".xlsx", ".json")
_READS = (".md", ".markdown", ".txt", ".log", ".csv", ".tsv", ".xlsx", ".json", ".docx", ".pptx", ".pdf", ".doc", ".rtf", ".rtfd", ".html", ".htm", ".odt", ".webarchive")
MAX_ROWS = 100_000
_NUMBER = re.compile(r"-?(?:0|[1-9]\d{0,14})(?:\.\d+)?")  # "007" is not one: it is a code, and stays text


def _json_rows(path):
    """A .json list of records as rows, the first being every field's name in the order they turn up."""
    with open(path, encoding="utf-8-sig") as f:
        records = json.loads(f.read(40_000_000))
    if isinstance(records, dict):  # {"people": [...]}: the one list in it, or a single record
        lists = [v for v in records.values() if isinstance(v, list)]
        records = lists[0] if len(lists) == 1 else [records]
    if not isinstance(records, list) or not all(isinstance(r, dict) for r in records):
        raise ValueError("it is not a list of records")
    names = list(dict.fromkeys(name for r in records for name in r))
    return [names] + [["" if r.get(n) is None else r[n] if isinstance(r[n], str) else json.dumps(r[n], ensure_ascii=False) for n in names] for r in records] if names else []


def _records(rows):
    """Rows as a list of records named by the first row. A column with nothing but numbers in it holds numbers."""
    names = []
    for i in range(max(map(len, rows))):  # every column gets a name of its own, so none is lost
        name = (rows[0][i].strip() if i < len(rows[0]) else "") or f"column {i + 1}"
        while name in names:
            name += "_"
        names.append(name)
    cells = [[r[i].strip() if i < len(r) else "" for r in rows[1:]] for i in range(len(names))]
    for i, column in enumerate(cells):
        if any(column) and all(_NUMBER.fullmatch(c) for c in column if c):
            cells[i] = [json.loads(c) if c else None for c in column]
    return [dict(zip(names, r)) for r in zip(*cells)]


def read_rows(path):
    """Every row of a .csv, .tsv, .xlsx or .json as lists of text. The separator is worked out from the first lines."""
    if path.lower().endswith(".json"):
        return _json_rows(path)[:MAX_ROWS]
    if path.lower().endswith(".xlsx"):
        return office.rows_of(path)
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as f:
        text = f.read(40_000_000)
    try:
        dialect = csv.Sniffer().sniff(text[:4000], delimiters=",;\t|")
    except csv.Error:
        dialect = csv.excel_tab if path.lower().endswith(".tsv") else csv.excel
    return [r for r in csv.reader(io.StringIO(text), dialect) if any(c.strip() for c in r)][:MAX_ROWS]


def _parts(full):
    """A file as (blocks, None), or (None, why)."""
    ext = os.path.splitext(full)[1].lower()
    if ext in _ROWS:
        rows = read_rows(full)
        return ([("table", rows)], None) if rows else (None, "That file has no rows in it.")
    if ext in (".md", ".markdown", ".txt", ".log"):
        with open(full, encoding="utf-8", errors="replace") as f:
            text = f.read(4_000_000)
        if ext in (".txt", ".log"):  # plain text keeps its own lines, and its * and # are only characters
            parts = [("p", line.strip()) for line in text.splitlines() if line.strip()]
        else:
            parts = office.blocks(text)
        return (parts, None) if parts else (None, "That file is empty.")
    import tools_docs
    text, why = tools_docs._doc_text(full)
    return (None, why) if why else ([("p", re.sub(r"\s+", " ", p).strip()) for p in re.split(r"\n+", text) if p.strip()], None)


def _markdown(parts):
    """Blocks written back out as markdown."""
    out, n = [], 0
    for kind, text in parts:
        n = n + 1 if kind == "num" else 0
        if kind == "table":
            rows = [[str(c).replace("|", "\\|").replace("\n", " ") for c in r] for r in text]
            wide = max(map(len, rows))
            rows = [r + [""] * (wide - len(r)) for r in rows]
            out.append("\n".join("| " + " | ".join(r) + " |" for r in rows[:1] + [["---"] * wide] + rows[1:]))
        else:
            out.append({"h1": "# ", "h2": "## ", "h3": "### ", "li": "- ", "num": f"{n}. "}.get(kind, "") + (f"```\n{text}\n```" if kind == "code" else text))
    return "\n\n".join(out) + "\n"


def build(parts, kind, title):
    """(bytes, None) of the blocks as one kind of file, or (None, why it cannot be)."""
    if kind == "docx":
        return office.docx(parts), None
    if kind == "pptx":
        return office_pages.pptx(parts, title), None
    if kind == "html":
        return office.page(parts, title), None
    if kind == "md":
        return _markdown(parts).encode("utf-8"), None
    if kind == "txt":
        return ("\n".join("\n".join("\t".join(r) for r in t) if k == "table" else t if k == "code" else office.plain(t) for k, t in parts) + "\n").encode("utf-8"), None
    if kind in ("xlsx", "csv", "json"):
        tables = [t for k, t in parts if k == "table"]
        if not tables:
            return None, "That file has no table in it, so there is nothing to put in rows and columns."
        if kind == "xlsx":
            return office.xlsx(tables[0], title), None
        if kind == "json":
            return (json.dumps(_records(tables[0]), indent=2, ensure_ascii=False) + "\n").encode("utf-8"), None
        buf = io.StringIO()
        csv.writer(buf, lineterminator="\n").writerows(tables[0])
        return buf.getvalue().encode("utf-8"), None
    fixed = []
    for k, t in parts:
        if k == "table":
            rows = [[office.western(c) for c in r] for r in t]
            bad, t = next((b for r in rows for _, b in r if b), None), [[c for c, _ in r] for r in rows]
        else:
            t, bad = office.western(t)
        if bad:
            return None, f"My PDF pages only have Western letters, and that file has others, like {bad}. A Word document or a web page can hold them."
        fixed.append((k, t))
    return office_pages.pdf(fixed, title), None


def _write(out, data):
    """Save a new file, unless one is there. The reply, in a sentence."""
    if os.path.exists(out):
        return f"{_short(out)} already exists, so I left it alone."
    if not HEADLESS:
        with open(out, "xb") as f:
            f.write(data)
        tools_undo.note("made", out)
    return f"Made {_short(out)}."


def convert_file(request):
    """Turn a document into another kind of file beside it: Word, PDF, PowerPoint slides, an Excel sheet, a web page, CSV, JSON, markdown or text. Takes 'path<TAB>kind'. Never over a file. Asks first."""
    path, _, kind = request.partition("\t")
    kind = KINDS.get(re.sub(r"^(?:an? |the )", "", kind.strip().lower()))
    full = _home(path)
    if not full or not os.path.isfile(full):
        return f"No file {path.strip()} I am allowed to read."
    if not kind:
        return "I can make a Word document, a PDF, slides, a spreadsheet, a web page, CSV, JSON, markdown or plain text."
    stem, ext = os.path.splitext(full)
    if ext.lower() not in _READS:
        return f"I do not turn {ext or 'that kind of'} files into documents."
    if ext.lower() == "." + kind:
        return f"{_short(full)} is already that kind of file."
    try:
        parts, why = _parts(full)
        data, why = (None, why) if why else build(parts, kind, os.path.basename(stem))
    except (OSError, ValueError, KeyError, IndexError, SyntaxError, RecursionError, office.zipfile.BadZipFile) as e:  # SyntaxError: ElementTree's own parse error
        return f"I could not read {_short(full)}: {'it is not a real ' + ext + ' file' if isinstance(e, (office.zipfile.BadZipFile, SyntaxError, KeyError)) else e}."
    return why or _write(stem + "." + kind, data)


OUTLINE = ("Write the outline of a short slide deck about: {topic}\n\nUse exactly this shape and nothing else:\n# Title\n## Slide heading\n- short point\n- short point\n\n"
           "Six slides, three to five points each, every point under twelve words, plain words, no em dashes. Only facts you are sure of.")


def make_slides(topic):
    """Draft slides about a topic: the biggest local model writes the outline, and she draws the PowerPoint file on the Desktop. Asks first."""
    topic = topic.strip().strip("'\"")
    if not topic:
        return 'Slides about what? Say it like "make a presentation about whales".'
    import tools_image
    import tools_llm
    reply = tools_llm.ask_llm(OUTLINE.format(topic=topic))
    if "\n(Answered by" not in reply:
        return f"I could not write those slides: {reply.strip() or 'the local model sent back nothing.'}"
    parts = office.blocks(reply.rsplit("\n(Answered by", 1)[0])
    if not any(k == "h2" for k, _ in parts):
        return "I could not write those slides: the local model did not send back an outline."
    name = "-".join(re.findall(r"[\w]+", topic.lower())[:6]) or "slides"
    out = tools_image.output(name + ".pptx")
    said = _write(out, office_pages.pptx(parts, topic))
    return said + " A small model wrote the words, so check the facts." if said.startswith("Made") else said


TOOLS = (convert_file, make_slides)
WRITES = {"convert_file", "make_slides"}
HIDDEN = {"convert_file", "make_slides"}
_I = re.I
_FILE = r"([^\s\"']+\.(?:md|markdown|txt|log|csv|tsv|json|xlsx|docx?|pptx|pdf|rtf|rtfd|html?|odt|webarchive)|\"[^\"]+\.\w{2,10}\")"
ROUTES = (
    (re.compile(rf"^(?:convert|turn|change|export|save|make) (?:the )?(?:file |document )?{_FILE} (?:in)?(?:to|as) (?:an? )?({_KIND})$", _I), "convert_file",
     lambda m: m.group(1).strip('"') + "\t" + m.group(2)),
    (re.compile(rf"^(?:make|create|build) (?:me )?(?:an? |some )?({_KIND}) (?:from|out of|of) (?:the )?(?:file )?{_FILE}$", _I), "convert_file",
     lambda m: m.group(2).strip('"') + "\t" + m.group(1)),
    (re.compile(r"^(?:make|create|build|write|draft) (?:me )?(?:an? |some )?(?:powerpoint presentation|powerpoint|presentation|slide ?deck|slideshow|slides|deck) (?:about|on) (.+)$", _I), "make_slides",
     lambda m: m.group(1)),
)
