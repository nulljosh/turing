"""Slides and PDF pages, the two formats of app/office.py that need a layout: pptx() puts blocks on 16:9 slides, pdf() sets them
on letter pages with the fonts every PDF reader carries. Standard library only, no model.
"""
import unicodedata
import zlib

import office
from office import _pack, _rels, _types, esc, plain, runs

INK, ACCENT = "1B2130", "2446D8"  # near-black text and one flat cobalt
_EMU = 12700  # a point, in PowerPoint's own unit
LINES_A_SLIDE = 8


# ---------- slides ----------

def slides(parts, title):
    """Blocks as [(heading, [line])]. A heading starts a slide, the text under it becomes its points, and a long list runs on to
    the next slide under the same heading. The first slide is the title."""
    out, first = [], None
    for kind, text in parts:
        if kind == "h1" and first is None and not out:
            first = plain(text)
            continue
        if kind in ("h1", "h2", "h3"):
            out.append((plain(text), []))
            continue
        if not out:
            out.append(("", []))
        lines = ["   ".join(map(plain, r)) for r in text] if kind == "table" else text.split("\n") if kind == "code" else [plain(text)]
        out[-1][1].extend(l for l in lines if l.strip())
    deck = [(first or title, None)]
    sub = out[0][1] if out and not out[0][0] else []
    if out and not out[0][0]:  # words before the first heading: one short line is the subtitle, more is a slide of its own
        out = out[1:] if len(sub) == 1 and len(sub[0]) < 120 else [(first or title, sub)] + out[1:]
        deck = [(first or title, sub[0] if len(sub) == 1 and len(sub[0]) < 120 else None)]
    for head, lines in out:
        for i in range(0, max(1, len(lines)), LINES_A_SLIDE):
            deck.append((head, lines[i:i + LINES_A_SLIDE]))
    return deck


_NS = ('xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
       'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')
_GROUP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'


def _box(ident, name, role, spot, lines, size, color, bold=False, bullet=False):
    """One text box: a real title or body placeholder, so outlines and screen readers find it."""
    x, y, w, h = (int(v * _EMU) for v in spot)
    mark = f'<a:pPr marL="285750" indent="-285750"><a:spcAft><a:spcPts val="900"/></a:spcAft><a:buClr><a:srgbClr val="{ACCENT}"/></a:buClr><a:buChar char="&#8226;"/></a:pPr>' if bullet else '<a:pPr marL="0" indent="0"><a:buNone/></a:pPr>'
    text = "".join(f'<a:p>{mark}<a:r><a:rPr lang="en-US" sz="{size * 100}" b="{int(bold)}" dirty="0"><a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:rPr>'
                   f"<a:t>{esc(l)}</a:t></a:r></a:p>" for l in lines) or "<a:p/>"
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{ident}" name="{name}"/><p:cNvSpPr/><p:nvPr><p:ph type="{role}"{" idx=" + chr(34) + "1" + chr(34) if role != "title" else ""}/></p:nvPr></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="square" anchor="{"b" if role == "title" else "t"}"><a:normAutofit/></a:bodyPr><a:lstStyle/>{text}</p:txBody></p:sp>')


def _theme():
    """The smallest theme PowerPoint accepts: colours, fonts, and the three plain fills, lines and effects it insists on."""
    colors = {"dk1": INK, "lt1": "FFFFFF", "dk2": "3A4356", "lt2": "EEF1F6", "accent1": ACCENT, "accent2": "0E9AA7", "accent3": "D8245C",
              "accent4": "7A3FF2", "accent5": "1E9E5A", "accent6": "5B6B85", "hlink": ACCENT, "folHlink": "7A3FF2"}
    fill, line = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>', '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'
    font = '<a:latin typeface="Helvetica Neue"/><a:ea typeface=""/><a:cs typeface=""/>'
    return ('<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Plain"><a:themeElements><a:clrScheme name="Plain">'
            + "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in colors.items())
            + f'</a:clrScheme><a:fontScheme name="Plain"><a:majorFont>{font}</a:majorFont><a:minorFont>{font}</a:minorFont></a:fontScheme><a:fmtScheme name="Plain">'
            f"<a:fillStyleLst>{fill * 3}</a:fillStyleLst><a:lnStyleLst>{line * 3}</a:lnStyleLst>"
            f'<a:effectStyleLst>{"<a:effectStyle><a:effectLst/></a:effectStyle>" * 3}</a:effectStyleLst><a:bgFillStyleLst>{fill * 3}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')


def pptx(parts, title):
    """A PowerPoint deck of the blocks: a flat cobalt title slide, then a heading and its points on white."""
    deck = slides(parts, title)

    def slide(at, head, lines):
        """One slide's XML."""
        if at == 0:
            back, size = ACCENT, 48 if len(head) < 40 else 36
            shapes = _box(2, "Title", "title", (70, 150, 820, 150), [head], size, "FFFFFF", bold=True) + (_box(3, "Subtitle", "body", (70, 312, 820, 90), [lines], 22, "FFFFFF") if lines else "")
        else:
            back, long_ = "FFFFFF", sum(map(len, lines))
            shapes = _box(2, "Title", "title", (70, 34, 820, 76), [head], 32 if len(head) < 48 else 26, INK, bold=True) + _box(
                3, "Points", "body", (70, 130, 820, 360), lines, 22 if long_ < 420 else 18 if long_ < 800 else 14, INK, bullet=True)
        return (f'<p:sld {_NS}><p:cSld><p:bg><p:bgPr><a:solidFill><a:srgbClr val="{back}"/></a:solidFill><a:effectLst/></p:bgPr></p:bg><p:spTree>{_GROUP}{shapes}</p:spTree></p:cSld>'
                "<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>")
    n = len(deck)
    tree = f"<p:cSld><p:spTree>{_GROUP}</p:spTree></p:cSld>"
    cmap = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" ' + " ".join(f'accent{i}="accent{i}"' for i in range(1, 7)) + ' hlink="hlink" folHlink="folHlink"/>'
    doc = {"ppt/presentation.xml": "presentationml.presentation.main", "ppt/slideMasters/slideMaster1.xml": "presentationml.slideMaster",
           "ppt/slideLayouts/slideLayout1.xml": "presentationml.slideLayout", "ppt/theme/theme1.xml": "theme",
           **{f"ppt/slides/slide{i}.xml": "presentationml.slide" for i in range(1, n + 1)}}
    return _pack({
        "[Content_Types].xml": _types(doc), "_rels/.rels": _rels([("officeDocument", "ppt/presentation.xml")]),
        "ppt/_rels/presentation.xml.rels": _rels([("slideMaster", "slideMasters/slideMaster1.xml")] + [("slide", f"slides/slide{i}.xml") for i in range(1, n + 1)] + [("theme", "theme/theme1.xml")]),
        "ppt/presentation.xml": f'<p:presentation {_NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:sldIdLst>'
                                + "".join(f'<p:sldId id="{255 + i}" r:id="rId{i + 1}"/>' for i in range(1, n + 1)) + '</p:sldIdLst><p:sldSz cx="12192000" cy="6858000"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
        "ppt/slideMasters/slideMaster1.xml": f'<p:sldMaster {_NS}>{tree}{cmap}<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>',
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels([("slideLayout", "../slideLayouts/slideLayout1.xml"), ("theme", "../theme/theme1.xml")]),
        "ppt/slideLayouts/slideLayout1.xml": f'<p:sldLayout {_NS} type="blank">{tree}<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>',
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": _rels([("slideMaster", "../slideMasters/slideMaster1.xml")]),
        "ppt/theme/theme1.xml": _theme(),
        **{f"ppt/slides/slide{i + 1}.xml": slide(i, h, l) for i, (h, l) in enumerate(deck)},
        **{f"ppt/slides/_rels/slide{i}.xml.rels": _rels([("slideLayout", "../slideLayouts/slideLayout1.xml")]) for i in range(1, n + 1)}})


# ---------- PDF ----------

# the widths of Helvetica and Helvetica Bold, characters 32 to 126, from Adobe's own font metrics (thousandths of the size)
_PLAIN = [int(w) for w in ("278 278 355 556 556 889 667 191 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 278 278 584 584 584 556 1015 "
                           "667 667 722 722 667 611 778 722 278 500 667 556 833 722 778 667 778 722 667 611 722 667 944 667 667 611 278 278 278 469 556 333 "
                           "556 556 500 556 556 278 556 556 222 222 500 222 833 556 556 556 556 333 500 278 556 500 722 500 500 500 334 260 334 584").split()]
_BOLD = [int(w) for w in ("278 333 474 556 556 889 722 238 333 333 389 584 278 333 278 278 556 556 556 556 556 556 556 556 556 556 333 333 584 584 584 611 975 "
                          "722 722 722 722 667 611 778 722 278 556 722 611 833 722 778 667 778 722 667 611 722 667 944 667 667 611 333 278 333 584 556 333 "
                          "556 611 556 611 556 333 611 611 278 278 556 278 889 611 611 611 611 389 556 333 611 556 778 556 556 500 389 280 389 584").split()]
_ODD = {"\u2022": 350, "\u2013": 556, "\u2014": 1000, "\u2018": 222, "\u2019": 222, "\u201c": 333, "\u201d": 333, "\u2026": 1000, "\u20ac": 556, "\u2122": 1000}
WIDE, TALL, EDGE = 612, 792, 64


def width(text, size, font):
    """How wide text runs in points. An accented letter is as wide as the plain one."""
    if font == "F4":
        return len(text) * 0.6 * size
    table, total = _BOLD if font == "F2" else _PLAIN, 0
    for ch in text:
        base = ch if " " <= ch <= "~" else unicodedata.normalize("NFD", ch)[0]
        total += table[ord(base) - 32] if " " <= base <= "~" else _ODD.get(ch, 556)
    return total * size / 1000


def wrap(pieces, size, room):
    """[(text, font)] broken into lines of [(text, font)] no wider than room. A word too long for a line is cut."""
    lines, line, used = [], [], 0.0
    for text, font in pieces:
        for i, word in enumerate(text.split(" ")):
            gap = " " if i and line else ""
            while word and width(word, size, font) > room:
                cut = next((n for n in range(len(word), 1, -1) if width(word[:n], size, font) <= room), 1)
                if line:
                    lines.append(line)
                lines.append([(word[:cut], font)])
                line, used, word, gap = [], 0.0, word[cut:], ""
            w = width(gap + word, size, font)
            if line and used + w > room:
                lines.append(line)
                line, used, gap = [], 0.0, ""
                w = width(word, size, font)
            if gap + word:
                line.append((gap + word, font))
                used += w
    return lines + ([line] if line or not lines else [])


class _Sheet:
    """The pages being set: a pen that moves down and starts a new page when there is no room."""

    def __init__(self):
        """One empty page."""
        self.pages, self.y = [[]], TALL - EDGE

    def room(self, high):
        """Start a new page unless this much fits."""
        if self.y - high < EDGE:
            self.pages.append([])
            self.y = TALL - EDGE

    def line(self, pieces, x, size, drop):
        """One line of [(text, font)] at x, and the pen moves down."""
        self.room(drop)
        self.y -= drop
        for text, font in pieces:
            raw = text.encode("cp1252", "replace").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
            self.pages[-1].append(b"BT /%s %g Tf %.2f %.2f Td (%s) Tj ET" % (font.encode(), size, x, self.y, raw))
            x += width(text, size, font)

    def rule(self, x0, x1, y, gray=0.8):
        """A thin line across."""
        self.pages[-1].append(b"%g G 0.5 w %.2f %.2f m %.2f %.2f l S" % (gray, x0, y, x1, y))


def pdf(parts, title):
    """A PDF of the blocks on letter pages, numbered at the foot, its text real text you can select and search. Western
    letters only (office.western says which files fit)."""
    sheet, count = _Sheet(), 0
    fonts = {"": "F1", "b": "F2", "i": "F3", "code": "F4"}
    for at, (kind, text) in enumerate(parts):
        count = count + 1 if kind == "num" else 0
        if kind in ("h1", "h2", "h3"):
            size = {"h1": 22, "h2": 16, "h3": 13}[kind]
            sheet.y -= 0 if at == 0 else size * 0.7
            sheet.room(size * 3.4)  # a heading never sits alone at the foot of a page
            for l in wrap([(plain(text), "F2")], size, WIDE - 2 * EDGE):
                sheet.line(l, EDGE, size, size * 1.25)
            sheet.y -= size * 0.35
        elif kind == "code":
            for raw in text.replace("\t", "    ").split("\n"):
                for i in range(0, max(1, len(raw)), 87):  # 87 characters of 9 point Courier fill the line; its spaces are kept
                    sheet.line([(raw[i:i + 87], "F4")], EDGE + 12, 9, 12)
            sheet.y -= 8
        elif kind == "table":
            wide = max(map(len, text))
            each = (WIDE - 2 * EDGE) / wide
            for i, row in enumerate(text):
                cells = [wrap([(plain(c), "F1" if i else "F2")], 9.5, each - 8) for c in row]
                deep = max(map(len, cells), default=1)
                sheet.room(deep * 12.5 + 5)
                top = sheet.y
                for c, lines in enumerate(cells):
                    sheet.y = top
                    for l in lines[:50]:
                        sheet.line(l, EDGE + c * each, 9.5, 12.5)
                sheet.y = top - deep * 12.5 - 5
                sheet.rule(EDGE, WIDE - EDGE, sheet.y)
            sheet.y -= 10
        else:
            inset = 18 if kind in ("li", "num") else 0
            for i, l in enumerate(wrap([(t, fonts[s]) for t, s in runs(text)], 11, WIDE - 2 * EDGE - inset)):
                sheet.room(15.5)
                if inset and i == 0:
                    keep = sheet.y
                    sheet.line([("\u2022" if kind == "li" else f"{count}.", "F1")], EDGE, 11, 15.5)
                    sheet.y = keep
                sheet.line(l, EDGE + inset, 11, 15.5)
            sheet.y -= 3 if inset else 8
    total = len(sheet.pages)
    objects = [b"<< /Type /Catalog /Pages 2 0 R >>",
               b"<< /Type /Pages /Count %d /Kids [%s] >>" % (total, b" ".join(b"%d 0 R" % (8 + 2 * i) for i in range(total)))]
    objects += [b"<< /Type /Font /Subtype /Type1 /BaseFont /%s /Encoding /WinAnsiEncoding >>" % f for f in (b"Helvetica", b"Helvetica-Bold", b"Helvetica-Oblique", b"Courier")]
    safe = title.encode("cp1252", "replace").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
    objects.append(b"<< /Title (%s) /Producer (Samantha) >>" % safe)
    for i, marks in enumerate(sheet.pages, 1):
        if total > 1:
            foot = f"{i} of {total}"
            marks.append(b"BT /F1 9 Tf %.2f 36 Td (%s) Tj ET" % ((WIDE - width(foot, 9, "F1")) / 2, foot.encode()))
        stream = zlib.compress(b"\n".join(marks))
        objects.append(b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F1 3 0 R /F2 4 0 R /F3 5 0 R /F4 6 0 R >> >> /Contents %d 0 R >>" % (WIDE, TALL, 7 + 2 * i))
        objects.append(b"<< /Length %d /Filter /FlateDecode >>\nstream\n%s\nendstream" % (len(stream), stream))
    out, spots = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"), []
    for i, obj in enumerate(objects, 1):
        spots.append(len(out))
        out += b"%d 0 obj\n%s\nendobj\n" % (i, obj)
    start = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1) + b"".join(b"%010d 00000 n \n" % s for s in spots)
    return bytes(out + b"trailer\n<< /Size %d /Root 1 0 R /Info 7 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objects) + 1, start))


def demo():
    """Self-check: a deck splits a long list, a PDF has one page per page, and widths add up."""
    deck = slides(office.blocks("# Whales\nBig animals\n\n## Food\n" + "\n".join(f"- point {i}" for i in range(10))), "x")
    assert deck[0] == ("Whales", "Big animals") and [len(l) for _, l in deck[1:]] == [8, 2], deck
    assert abs(width("Hello", 10, "F1") - 22.78) < 0.01 and width("\u00e9", 10, "F1") == width("e", 10, "F1")
    assert pdf([("p", "hi")], "t").count(b"/Type /Page ") == 1
    print("office_pages ok")


if __name__ == "__main__":
    demo()
