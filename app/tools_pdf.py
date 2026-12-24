"""PDF jobs on a Mac: join several into one, turn pictures into pages, take some pages out, count them.

    combine ~/a.pdf and ~/b.pdf               turn ~/Desktop/receipt.jpg into a pdf
    combine all the pictures in ~/Scans into a pdf
    extract pages 2 to 5 of ~/report.pdf      how many pages in ~/report.pdf

join_pdfs and pdf_pages ask first and always make a new file beside the first one: the originals are never touched. Needs macOS
PDFKit (app/pdfkit.py); app/desktop.py says so on Windows and Linux.
"""
import os
import re

import pdfkit
import tools_undo
from tools_files import _home, _short

HEADLESS = os.environ.get("SAMANTHA_HEADLESS") == "1"
MOST = 200  # files in one PDF
_PICS = r"png|jpe?g|heic|tiff?|gif|bmp|webp"
_ONE = rf"(?:\"[^\"]+\.(?:pdf|{_PICS})\"|[^\s\"',]+\.(?:pdf|{_PICS}))"
_PDF = r"(\"[^\"]+\.pdf\"|[^\s\"']+\.pdf)"
_I = re.I


def _free(stem, ext=".pdf"):
    """A path nothing is at yet: name.pdf, name-2.pdf, name-3.pdf."""
    return next(p for p in (f"{stem}{'' if n == 1 else f'-{n}'}{ext}" for n in range(1, 10_000)) if not os.path.exists(p))


def _named(words):
    """The real files a sentence names, in order, or the pictures (or PDFs) of a folder it names. ([], why not) when one is missing."""
    if (m := re.search(r"(?:all )?(?:the |my )?(pictures|images|photos|scans|pdfs|pdf files) (?:in|from) (?:the )?(?:folder )?(\"[^\"]+\"|\S+)", words, _I)):
        folder = _home(m.group(2).strip('"')) or _home("~/" + m.group(2).strip('"'))
        if not folder or not os.path.isdir(folder):
            return [], f"No folder {m.group(2)} I am allowed to read."
        kind = re.compile(r"\.pdf$" if "pdf" in m.group(1).lower() else rf"\.(?:{_PICS})$", _I)
        order = sorted(os.listdir(folder), key=lambda n: [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", n)])
        found = [os.path.join(folder, n) for n in order if kind.search(n) and not n.startswith(".")]
        return found, f"There are no {m.group(1).lower()} in {_short(folder)}."
    found = []
    for name in re.findall(_ONE, words, _I):
        full = _home(name.strip('"'))
        if not full or not os.path.isfile(full):
            return [], f"No file {name} I am allowed to read."
        found.append(full)
    return found, "Name the files, like ~/a.pdf and ~/b.pdf."


def join_pdfs(files):
    """Make one new PDF from PDFs and pictures, in the order named, or from every picture in a folder. The originals stay as they are. Asks first."""
    found, why = _named(files)
    if not found:
        return why
    if len(found) == 1 and found[0].lower().endswith(".pdf"):
        return "That is one PDF already. Name two or more to join."
    if len(found) > MOST:
        return f"That is {len(found)} files. I join {MOST} at most."
    out = _free(os.path.splitext(found[0])[0] + ("-joined" if len(found) > 1 else ""))
    if HEADLESS:
        return f"Made {_short(out)}."
    try:
        n = pdfkit.join(found, out)
    except ValueError as e:
        return f"I could not make that PDF: {e}."
    tools_undo.note("made", out)
    return f"Made {_short(out)}, {n} page{'s' * (n != 1)} from {len(found)} file{'s' * (len(found) != 1)}."


def _wanted(words, most):
    """The page numbers in "2 to 5, 8", "the first 3", "the last page", in order."""
    if (m := re.search(r"(first|last)(?: (\d+))?", words, _I)):
        n = min(int(m.group(2) or 1), most)
        return list(range(1, n + 1)) if m.group(1).lower() == "first" else list(range(most - n + 1, most + 1))
    out = []
    for a, b in re.findall(r"(\d+)(?:\s*(?:-|to|through|\u2013)\s*(\d+))?", words):
        a, b = int(a), int(b or a)
        if not (1 <= a <= most and 1 <= b <= most):
            return []
        out += range(a, b + 1) if a <= b else range(a, b - 1, -1)
    return out


def pdf_pages(request):
    """Take pages out of a PDF into a new PDF beside it; the original stays whole. Takes 'path<TAB>pages', like '~/report.pdf<TAB>2 to 5'. Asks first."""
    path, _, words = request.partition("\t")
    full = _home(path.strip().strip('"'))
    if not full or not os.path.isfile(full) or not full.lower().endswith(".pdf"):
        return f"No PDF {path.strip()} I am allowed to read."
    try:
        most = pdfkit.pages(full)
        wanted = _wanted(words, most)
        if not wanted:
            return f"{_short(full)} has {most} page{'s' * (most != 1)}. Which ones do you want?"
        out = _free(f"{os.path.splitext(full)[0]}-pages-{wanted[0]}" + (f"-{wanted[-1]}" if len(wanted) > 1 else ""))
        if HEADLESS:
            return f"Made {_short(out)}."
        n = pdfkit.cut(full, wanted, out)
    except ValueError as e:
        return f"I could not do that with {_short(full)}: {e}."
    tools_undo.note("made", out)
    return f"Made {_short(out)}, {n} page{'s' * (n != 1)}. The original is unchanged."


def count_pages(path):
    """How many pages a PDF has. Only reads."""
    full = _home(path.strip().strip('"'))
    if not full or not os.path.isfile(full) or not full.lower().endswith(".pdf"):
        return f"No PDF {path.strip()} I am allowed to read."
    try:
        n = pdfkit.pages(full)
    except ValueError as e:
        return f"I could not open {_short(full)}: {e}."
    return f"{_short(full)} has {n} page{'s' * (n != 1)}."


TOOLS = (join_pdfs, pdf_pages, count_pages)
WRITES = {"join_pdfs", "pdf_pages"}
HIDDEN = {"join_pdfs", "pdf_pages", "count_pages"}
_FILES = rf"((?:{_ONE}(?:,? and |, ?| with | \+ | ))+{_ONE})"
_WHICH = r"((?:the )?(?:first|last)(?: \d+)?(?= pages?)|\d[\d ,\-\u2013toandhrug]*)"
ROUTES = (
    (re.compile(rf"^(?:combine|merge|join|put together) (?:the )?(?:pdfs? |files? |pictures? |images? )?{_FILES}(?: (?:in)?to (?:a|one)(?: single)? (?:pdf|file|document))?$", _I), "join_pdfs", lambda m: m.group(1)),
    (re.compile(rf"^(?:turn|convert|make|change|put) (?:the )?((?:{_ONE}(?:,? and |, ?))*(?:\"[^\"]+\.(?:{_PICS})\"|[^\s\"',]+\.(?:{_PICS}))) (?:in)?to (?:an? |one )(?:single )?pdf$", _I), "join_pdfs", lambda m: m.group(1)),
    (re.compile(r"^(?:combine|merge|join|turn|convert|put|make) ((?:all )?(?:the |my )?(?:pictures|images|photos|scans|pdfs|pdf files) (?:in|from) (?:the )?(?:folder )?(?:\"[^\"]+\"|\S+))(?: (?:in)?to (?:an? |one )(?:single )?pdf)?$", _I), "join_pdfs", lambda m: m.group(1)),
    (re.compile(rf"^(?:extract|take|get|save|pull|copy|split) (?:out )?(?:pages? )?{_WHICH}(?: pages?)?(?: out)? (?:of|from) (?:the )?{_PDF}$", _I), "pdf_pages", lambda m: f"{m.group(2).strip(chr(34))}\t{m.group(1)}"),
    (re.compile(rf"^how many pages (?:are |does |is )?(?:there )?(?:in |of |has )?(?:the )?{_PDF}(?: have| has)?$", _I), "count_pages", lambda m: m.group(1).strip(chr(34))),
)
