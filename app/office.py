"""Word, Excel, PowerPoint and PDF files, written and read with the standard library only: no Office, no packages, no model.
A document is a list of blocks, (kind, text): "h1" to "h3", "p", "li", "num", "code", and ("table", rows). blocks() reads markdown
or plain text into that list; docx(), pptx(), pdf() and page() write it out as bytes. xlsx() writes rows. rows_of() and
text_of() read .xlsx, .pptx and .docx back. app/tools_make.py is the tool on top; nothing here touches the disk but the readers.
"""
import io
import re
import unicodedata
import zipfile
from html import escape as _html
from xml.etree import ElementTree
from xml.sax.saxutils import escape as _xml

_ILLEGAL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]")  # characters XML 1.0 has no way to hold
_HEAD = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
_PKG = "http://schemas.openxmlformats.org/package/2006/"
_INLINE = re.compile(r"\*\*(.+?)\*\*|(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])|`([^`]+)`|\[([^\]]+)\]\((\S+?)\)")
MAX_UNZIPPED = 60 * 1024 * 1024  # a part bigger than this unpacked is not a document anyone typed


def esc(text):
    """Text safe inside XML: the three special characters, and none XML forbids."""
    return _xml(_ILLEGAL.sub("", str(text)))


def runs(text):
    """Inline markdown as [(text, style)], style one of "", "b", "i", "code". A link keeps its words and shows its address."""
    out, at = [], 0
    for m in _INLINE.finditer(text):
        if m.start() > at:
            out.append((text[at:m.start()], ""))
        if m.group(4):
            out.append((m.group(4) + ("" if m.group(4) == m.group(5) else f" ({m.group(5)})"), ""))
        else:
            out.append((m.group(1) or m.group(2) or m.group(3), "b" if m.group(1) else "i" if m.group(2) else "code"))
        at = m.end()
    if at < len(text) or not out:
        out.append((text[at:], ""))
    return out


def plain(text):
    """The words of a line with its markdown marks gone."""
    return "".join(t for t, _ in runs(text))


def _cells(line):
    """One markdown table row as its cells."""
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]


def blocks(text):
    """Markdown or plain text as blocks. Lines of one paragraph join up; a blank line ends it."""
    out, para, code = [], [], None
    lines = text.replace("\r\n", "\n").split("\n")

    def flush():
        """End the paragraph being gathered."""
        if para:
            out.append(("p", " ".join(para)))
            para.clear()
    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if code is not None:
            if line.strip().startswith("```"):
                out.append(("code", "\n".join(code)))
                code = None
            else:
                code.append(line)
            continue
        s = line.strip()
        if s.startswith("```"):
            flush()
            code = []
        elif not s or re.fullmatch(r"(?:-{3,}|\*{3,}|_{3,})", s):
            flush()
        elif (m := re.match(r"(#{1,6})\s+(.+?)\s*#*$", s)):
            flush()
            out.append((f"h{min(3, len(m.group(1)))}", m.group(2)))
        elif s.startswith("|") and i < len(lines) and re.fullmatch(r"\|?[\s:|-]*-[\s:|-]*\|?", lines[i].strip()):
            flush()
            table = [_cells(s)]
            i += 1
            while i < len(lines) and lines[i].strip().startswith("|"):
                table.append(_cells(lines[i]))
                i += 1
            out.append(("table", table))
        elif (m := re.match(r"[-*+]\s+(?:\[([ xX])\]\s+)?(.+)$", s)):
            flush()
            out.append(("li", ("" if m.group(1) is None else "\u2611 " if m.group(1).strip() else "\u2610 ") + m.group(2)))
        elif (m := re.match(r"\d{1,3}[.)]\s+(.+)$", s)):
            flush()
            out.append(("num", m.group(1)))
        else:
            para.append(s.lstrip("> ") if s.startswith(">") else s)
    if code:
        out.append(("code", "\n".join(code)))
    flush()
    return out


def _pack(parts):
    """A zip of {name: text} as bytes, [Content_Types].xml first as Office expects."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name in sorted(parts, key=lambda n: n != "[Content_Types].xml"):
            z.writestr(name, _HEAD + parts[name])
    return buf.getvalue()


def _types(overrides):
    """[Content_Types].xml for the given {part: content type}."""
    base = "application/vnd.openxmlformats-officedocument."
    return (f'<Types xmlns="{_PKG}content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            + "".join(f'<Override PartName="/{p}" ContentType="{base}{t}+xml"/>' for p, t in overrides.items()) + "</Types>")


def _rels(targets):
    """A .rels part: [(type, target)] numbered rId1 upwards."""
    return (f'<Relationships xmlns="{_PKG}relationships">'
            + "".join(f'<Relationship Id="rId{i}" Type="{_REL}/{kind}" Target="{target}"/>' for i, (kind, target) in enumerate(targets, 1)) + "</Relationships>")


# ---------- Word ----------

def _w_runs(text, bold=False):
    """The Word runs of one line of inline markdown."""
    out = []
    for words, style in runs(text):
        props = ("<w:b/>" if bold or style == "b" else "") + ("<w:i/>" if style == "i" else "")
        props = '<w:rFonts w:ascii="Menlo" w:hAnsi="Menlo" w:cs="Menlo"/>' + props if style == "code" else props
        out.append(f'<w:r>{"<w:rPr>" + props + "</w:rPr>" if props else ""}<w:t xml:space="preserve">{esc(words)}</w:t></w:r>')
    return "".join(out)


def _w_table(rows):
    """A Word table with thin lines and a bold first row."""
    wide = max(map(len, rows))
    lines = "".join(f'<w:{s} w:val="single" w:sz="4" w:space="0" w:color="BFC5CE"/>' for s in ("top", "left", "bottom", "right", "insideH", "insideV"))
    body = "".join("<w:tr>" + "".join(f'<w:tc><w:tcPr><w:tcW w:w="{9000 // wide}" w:type="dxa"/></w:tcPr><w:p>{_w_runs(c, bold=not i)}</w:p></w:tc>'
                                      for c in row + [""] * (wide - len(row))) + "</w:tr>" for i, row in enumerate(rows))
    grid = f'<w:gridCol w:w="{9000 // wide}"/>' * wide
    return f'<w:tbl><w:tblPr><w:tblW w:w="9000" w:type="dxa"/><w:tblBorders>{lines}</w:tblBorders></w:tblPr><w:tblGrid>{grid}</w:tblGrid>{body}</w:tbl><w:p/>'


def docx(parts):
    """A Word document of the blocks, with real headings and lists so Word's outline and styles work on it."""
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    body, lists, before = [], 1, ""
    for kind, text in parts:
        if kind == "table":
            body.append(_w_table(text))
        elif kind == "code":
            body += [f'<w:p><w:pPr><w:pStyle w:val="Code"/></w:pPr><w:r><w:t xml:space="preserve">{esc(l)}</w:t></w:r></w:p>' for l in text.split("\n")]
        else:
            lists += kind == "num" and before != "num"  # a new numbered list starts from 1 again
            props = {"h1": '<w:pStyle w:val="Heading1"/>', "h2": '<w:pStyle w:val="Heading2"/>', "h3": '<w:pStyle w:val="Heading3"/>',
                     "li": '<w:numPr><w:ilvl w:val="0"/><w:numId w:val="1"/></w:numPr>',
                     "num": f'<w:numPr><w:ilvl w:val="0"/><w:numId w:val="{lists}"/></w:numPr>'}.get(kind, "")
            body.append(f"<w:p>{'<w:pPr>' + props + '</w:pPr>' if props else ''}{_w_runs(text)}</w:p>")
        before = kind

    def style(ident, name, size, bold=True, extra=""):
        """One paragraph style."""
        return (f'<w:style w:type="paragraph" w:styleId="{ident}"><w:name w:val="{name}"/><w:basedOn w:val="Normal"/><w:pPr>{extra}</w:pPr>'
                f'<w:rPr>{"<w:b/>" if bold else ""}<w:sz w:val="{size}"/></w:rPr></w:style>')
    keep = '<w:keepNext/><w:spacing w:before="280" w:after="80"/><w:outlineLvl w:val="{}"/>'
    styles = (f'<w:styles {ns}><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Helvetica Neue" w:hAnsi="Helvetica Neue" w:cs="Arial"/><w:sz w:val="22"/></w:rPr>'
              '</w:rPrDefault><w:pPrDefault><w:pPr><w:spacing w:after="140" w:line="276" w:lineRule="auto"/></w:pPr></w:pPrDefault></w:docDefaults>'
              '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/></w:style>'
              + "".join(style(f"Heading{n}", f"heading {n}", size, extra=keep.format(n - 1)) for n, size in ((1, 40), (2, 30), (3, 25)))
              + style("Code", "Code", 19, bold=False, extra='<w:shd w:val="clear" w:color="auto" w:fill="F1F3F6"/><w:spacing w:after="0"/>').replace(
                  "<w:rPr>", '<w:rPr><w:rFonts w:ascii="Menlo" w:hAnsi="Menlo" w:cs="Menlo"/>') + "</w:styles>")

    def level(ident, fmt, mark):
        """One list definition."""
        return (f'<w:abstractNum w:abstractNumId="{ident}"><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="{fmt}"/><w:lvlText w:val="{mark}"/>'
                '<w:lvlJc w:val="left"/><w:pPr><w:ind w:left="500" w:hanging="300"/></w:pPr></w:lvl></w:abstractNum>')
    numbering = (f'<w:numbering {ns}>{level(0, "bullet", "&#8226;")}{level(1, "decimal", "%1.")}<w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num>'
                 + "".join(f'<w:num w:numId="{n}"><w:abstractNumId w:val="1"/><w:lvlOverride w:ilvl="0"><w:startOverride w:val="1"/></w:lvlOverride></w:num>'
                           for n in range(2, lists + 1)) + "</w:numbering>")
    page_ = '<w:sectPr><w:pgSz w:w="12240" w:h="15840"/><w:pgMar w:top="1300" w:right="1300" w:bottom="1300" w:left="1300" w:header="700" w:footer="700" w:gutter="0"/></w:sectPr>'
    return _pack({"[Content_Types].xml": _types({"word/document.xml": "wordprocessingml.document.main", "word/styles.xml": "wordprocessingml.styles",
                                                 "word/numbering.xml": "wordprocessingml.numbering"}),
                  "_rels/.rels": _rels([("officeDocument", "word/document.xml")]),
                  "word/_rels/document.xml.rels": _rels([("styles", "styles.xml"), ("numbering", "numbering.xml")]),
                  "word/document.xml": f"<w:document {ns}><w:body>{''.join(body)}{page_}</w:body></w:document>",
                  "word/styles.xml": styles, "word/numbering.xml": numbering})


# ---------- Excel ----------

def column(n):
    """The letters of column n, from 0: A, Z, AA."""
    name = ""
    n += 1
    while n:
        n, r = divmod(n - 1, 26)
        name = chr(65 + r) + name
    return name


def number(text):
    """A cell's text as a number, or None. "1,200", "$4.50", "12%" and "(30)" count; a phone number, a date or 007 does not."""
    t = str(text).strip()
    neg = t.startswith("(") and t.endswith(")")
    t = t[1:-1].strip() if neg else t
    m = re.fullmatch(r"([+-]?)\s*[$\u20ac\u00a3\u00a5]?\s*([+-]?)(\d{1,3}(?:,\d{3})+|\d+)?(\.\d+)?\s*(%?)", t)
    if not m or not (m.group(3) or m.group(4)) or (m.group(3) and re.match(r"0\d", m.group(3))) or len(m.group(3) or "") > 15:
        return None
    n = float((m.group(3) or "0").replace(",", "") + (m.group(4) or ""))
    n = -n if neg or "-" in (m.group(1), m.group(2)) else n
    n = n / 100 if m.group(5) else n
    return int(n) if n == int(n) and not m.group(4) and not m.group(5) else n


def xlsx(rows, name="Sheet1"):
    """A workbook of one sheet: the first row bold and kept in view, numbers as numbers so formulas work on them. Text is
    always text: a cell that starts with = is written as words, never as a formula."""
    wide = max(map(len, rows), default=1)
    fits = [min(60, max(9, 2 + max((len(str(r[c])) for r in rows[:500] if c < len(r)), default=0))) for c in range(wide)]
    out = []
    for i, row in enumerate(rows, 1):
        cells = []
        for c, value in enumerate(row):
            if value in (None, ""):
                continue
            n, ref = (number(value) if i > 1 else None), f"{column(c)}{i}"
            pct = n is not None and str(value).strip().endswith("%")
            cells.append(f'<c r="{ref}"{" s=" + chr(34) + "2" + chr(34) if pct else ""}><v>{n!r}</v></c>' if n is not None else
                         f'<c r="{ref}" t="inlineStr"{" s=" + chr(34) + "1" + chr(34) if i == 1 else ""}><is><t xml:space="preserve">{esc(value)}</t></is></c>')
        out.append(f'<row r="{i}">{"".join(cells)}</row>')
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    sheet = (f'<worksheet {ns}><sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
             "<cols>" + "".join(f'<col min="{c}" max="{c}" width="{w}" customWidth="1"/>' for c, w in enumerate(fits, 1)) + "</cols>"
             f'<sheetData>{"".join(out)}</sheetData></worksheet>')
    styles = (f'<styleSheet {ns}><fonts count="2"><font><sz val="11"/><name val="Helvetica Neue"/></font><font><b/><sz val="11"/><name val="Helvetica Neue"/></font></fonts>'
              '<fills count="2"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill></fills><borders count="1"><border/></borders>'
              '<cellStyleXfs count="1"><xf/></cellStyleXfs><cellXfs count="3"><xf xfId="0"/><xf fontId="1" applyFont="1" xfId="0"/><xf numFmtId="10" applyNumberFormat="1" xfId="0"/></cellXfs></styleSheet>')
    safe = esc(re.sub(r"[\[\]:*?/\\]", " ", name)[:31].strip() or "Sheet1").replace('"', "&quot;")
    return _pack({"[Content_Types].xml": _types({"xl/workbook.xml": "spreadsheetml.sheet.main", "xl/worksheets/sheet1.xml": "spreadsheetml.worksheet",
                                                 "xl/styles.xml": "spreadsheetml.styles"}),
                  "_rels/.rels": _rels([("officeDocument", "xl/workbook.xml")]),
                  "xl/_rels/workbook.xml.rels": _rels([("worksheet", "worksheets/sheet1.xml"), ("styles", "styles.xml")]),
                  "xl/workbook.xml": f'<workbook {ns} xmlns:r="{_REL}"><sheets><sheet name="{safe}" sheetId="1" r:id="rId1"/></sheets></workbook>',
                  "xl/worksheets/sheet1.xml": sheet, "xl/styles.xml": styles})


# ---------- web page ----------

def page(parts, title):
    """One self-contained web page of the blocks: its own styles, no script, nothing fetched, light and dark."""
    def inline(text):
        """Inline markdown as HTML."""
        tag = {"b": "strong", "i": "em", "code": "code"}
        return "".join(f"<{tag[s]}>{_html(t)}</{tag[s]}>" if s else _html(t) for t, s in runs(text))
    out, open_ = [], ""
    for kind, text in list(parts) + [("", "")]:
        want = {"li": "ul", "num": "ol"}.get(kind, "")
        if open_ != want:
            out.append((f"</{open_}>" if open_ else "") + (f"<{want}>" if want else ""))
            open_ = want
        if kind == "table":
            out.append("<table>" + "".join("<tr>" + "".join(f"<{'td' if i else 'th'}>{inline(c)}</{'td' if i else 'th'}>" for c in r) + "</tr>" for i, r in enumerate(text)) + "</table>")
        elif kind == "code":
            out.append(f"<pre>{_html(text)}</pre>")
        elif kind:
            tag = kind if kind[0] == "h" else "li" if want else "p"
            out.append(f"<{tag}>{inline(text)}</{tag}>")
    return ("<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">"
            f"<title>{_html(title)}</title><style>:root{{color-scheme:light dark}}body{{font:17px/1.6 -apple-system,system-ui,sans-serif;max-width:42rem;margin:3rem auto;padding:0 1.2rem}}"
            "h1,h2,h3{line-height:1.2}pre{overflow:auto;padding:1rem;background:#8882;border-radius:8px}table{border-collapse:collapse}td,th{border:1px solid #8886;padding:.35rem .7rem;text-align:left}"
            "</style></head><body>\n" + "\n".join(x for x in out if x) + "\n</body></html>\n").encode("utf-8")


# ---------- reading them back ----------

def _part(z, name):
    """One XML part of an open zip as a tree. A part with a DTD is refused: no Office file has one, an entity bomb does."""
    if z.getinfo(name).file_size > MAX_UNZIPPED:
        raise ValueError("too big")
    raw = z.read(name)
    if b"<!DOCTYPE" in raw[:2000] or b"<!ENTITY" in raw:
        raise ValueError("not an Office file")
    return ElementTree.fromstring(raw)


def _local(tag):
    """An element's name without its namespace."""
    return tag.rsplit("}", 1)[-1]


def rows_of(path):
    """The first sheet of an .xlsx as rows of text."""
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        shared = []
        if "xl/sharedStrings.xml" in names:
            shared = ["".join(t.text or "" for t in si.iter() if _local(t.tag) == "t") for si in _part(z, "xl/sharedStrings.xml")]
        sheets = sorted((n for n in names if re.fullmatch(r"xl/worksheets/sheet\d+\.xml", n)), key=lambda n: int(re.sub(r"\D", "", n)))
        rows = []
        for row in (e for e in _part(z, sheets[0]).iter() if _local(e.tag) == "row"):
            cells = {}
            for at, c in enumerate(e for e in row if _local(e.tag) == "c"):
                letters = re.match(r"[A-Z]+", c.get("r") or "")
                spot = at
                if letters:
                    spot = 0
                    for ch in letters.group(0):
                        spot = spot * 26 + ord(ch) - 64
                    spot -= 1
                value = "".join(e.text or "" for e in c.iter() if _local(e.tag) in ("v", "t"))
                if spot < 1000:
                    cells[spot] = shared[int(value)] if c.get("t") == "s" and value.isdigit() and int(value) < len(shared) else value
            rows.append([cells.get(i, "") for i in range(max(cells, default=-1) + 1)])
    return rows


def text_of(path):
    """The words of a .docx, .pptx or .xlsx file, a line to a paragraph, a tab between cells."""
    if path.lower().endswith(".xlsx"):
        return "\n".join("\t".join(r) for r in rows_of(path)).strip()
    with zipfile.ZipFile(path) as z:
        if path.lower().endswith(".docx"):
            parts, sep = ["word/document.xml"], "\n"
        else:
            parts, sep = sorted((n for n in z.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), key=lambda n: int(re.sub(r"\D", "", n))), "\n\n"
        pages = []
        for name in parts:
            lines = []
            for p in (e for e in _part(z, name).iter() if _local(e.tag) == "p"):
                line = "".join(e.text or "" if _local(e.tag) == "t" else "\t" if _local(e.tag) == "tab" else "\n" if _local(e.tag) == "br" else "" for e in p.iter())
                if line.strip():
                    lines.append(line)
            pages.append("\n".join(lines))
    return sep.join(pages).strip()


def western(text):
    """Text in the letters a plain PDF font has, or None and the first character it does not."""
    text = unicodedata.normalize("NFC", text).replace("\u2610", "[ ]").replace("\u2611", "[x]").replace("\u2192", "->").replace("\u00a0", " ")
    try:
        text.encode("cp1252")
    except UnicodeEncodeError as e:
        return None, text[e.start]
    return text, None
