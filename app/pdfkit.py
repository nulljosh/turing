"""PDFs through macOS PDFKit, run by osascript, so nothing has to be compiled: text(), join(), cut(), pages(). Mac only; the file
paths go in as arguments, never inside the script."""
import json
import subprocess

_JS = r"""ObjC.import("PDFKit"); ObjC.import("AppKit");
function open(p) { var d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(p)); if (d.isNil()) throw new Error("not a PDF: " + p); if (d.isLocked) throw new Error("locked: " + p); return d; }
function add(to, page) { to.insertPageAtIndex(page, to.pageCount); }
function save(d, p) { if (!d.writeToFile(p)) throw new Error("could not save " + p); return String(d.pageCount); }
function run(a) {
  var job = JSON.parse(a[0]), out = $.PDFDocument.alloc.init, d, i;
  if (job.do === "text") { d = open(job.files[0]); var words = []; for (i = 0; i < d.pageCount; i++) words.push(ObjC.unwrap(d.pageAtIndex(i).string) || ""); return words.join("\n"); }
  if (job.do === "pages") return String(open(job.files[0]).pageCount);
  if (job.do === "cut") { d = open(job.files[0]); job.pages.forEach(function (n) { add(out, d.pageAtIndex(n - 1).copy); }); return save(out, job.out); }
  job.files.forEach(function (f) {
    if (/\.pdf$/i.test(f)) { d = open(f); for (i = 0; i < d.pageCount; i++) add(out, d.pageAtIndex(i).copy); return; }
    var pic = $.NSImage.alloc.initWithContentsOfFile(f); if (pic.isNil()) throw new Error("not a picture: " + f);
    var page = $.PDFPage.alloc.initWithImage(pic); if (page.isNil()) throw new Error("not a picture: " + f); add(out, page);
  });
  return save(out, job.out);
}"""


def _run(job, timeout=60):
    """What the script printed. Raises ValueError with PDFKit's own reason when it could not."""
    try:
        r = subprocess.run(["osascript", "-l", "JavaScript", "-e", _JS, json.dumps(job)], capture_output=True, text=True, timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise ValueError("PDFKit did not answer")
    if r.returncode:
        raise ValueError(r.stderr.strip().split("Error: ")[-1].rsplit(" (", 1)[0] or "PDFKit could not do that")
    return r.stdout.rstrip("\n")


def text(path):
    """The words in a PDF, page by page. Empty for a scan."""
    return _run({"do": "text", "files": [path]}, timeout=90)


def pages(path):
    """How many pages a PDF has."""
    return int(_run({"do": "pages", "files": [path]}))


def join(files, out):
    """One PDF from PDFs and pictures, in the order given. Returns its page count."""
    return int(_run({"do": "join", "files": files, "out": out}, timeout=120))


def cut(path, wanted, out):
    """A new PDF with just these pages (counted from 1). Returns its page count."""
    return int(_run({"do": "cut", "files": [path], "pages": wanted, "out": out}, timeout=120))
