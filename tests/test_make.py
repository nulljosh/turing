"""Files she makes (app/office.py, office_pages.py, tools_make.py) and undo (tools_undo.py), in a throwaway home folder.

Every Word, Excel and PowerPoint file is read back by her own reader, every XML part is parsed, and on a Mac Apple's textutil and
PDFKit read the results too, so the files are checked by something that did not write them.

Run: python3 tests/test_make.py
"""
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
import zipfile
from unittest import mock
from xml.etree import ElementTree

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import harness  # noqa: E402
import office  # noqa: E402
import office_pages  # noqa: E402
import tools  # noqa: E402
import tools_docs  # noqa: E402
import tools_files  # noqa: E402
import tools_make  # noqa: E402
import tools_undo  # noqa: E402

NOTES = """# Trip to Kyoto
A plan & a budget

## Before we go
Book the **ryokan** early, in *spring*. See [the guide](https://example.com).

- Passports <checked>
- [x] Phone plan

1. Fly to Osaka
2. Train to Kyoto

## Costs
| Item | Price |
|---|---|
| Flights | $1,200 |
| Café | 450.50 |

```
for day in range(4):
    print(day)
```
"""


class Blocks(unittest.TestCase):
    """Markdown in, blocks out."""

    def test_every_kind(self):
        """Headings, a joined paragraph, lists, a table and code each come out as their own block."""
        kinds = [k for k, _ in office.blocks(NOTES)]
        self.assertEqual(kinds, ["h1", "p", "h2", "p", "li", "li", "num", "num", "h2", "table", "code"])
        self.assertEqual(office.blocks("one\ntwo\n\nthree"), [("p", "one two"), ("p", "three")])
        self.assertEqual(office.runs("a **b** *c* `d`"), [("a ", ""), ("b", "b"), (" ", ""), ("c", "i"), (" ", ""), ("d", "code")])
        self.assertEqual(office.plain("2 * 3 * 4"), "2 * 3 * 4")  # sums are not italics

    def test_numbers(self):
        """Money, percent and brackets are numbers; codes, dates and phone numbers stay text."""
        for text, want in (("1,200", 1200), ("$4.50", 4.5), ("-3", -3), ("(30)", -30), ("12%", 0.12), ("0.5", 0.5), (".5", 0.5), ("0", 0)):
            self.assertEqual(office.number(text), want, text)
        for text in ("007", "2026-01-02", "555-1234", "1,20", "abc", "", "1.2.3", "$", "1234567890123456"):
            self.assertIsNone(office.number(text), text)

    def test_columns(self):
        """Excel's own letters."""
        self.assertEqual([office.column(n) for n in (0, 25, 26, 701, 702)], ["A", "Z", "AA", "ZZ", "AAA"])


class Files(unittest.TestCase):
    """Real files in a temp home, headless off."""

    def setUp(self):
        """A temp home with notes and a table in it, and an undo journal of its own."""
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.patches = [mock.patch.object(tools_files, "HOME", self.tmp), mock.patch.object(tools_files, "HEADLESS", False), mock.patch.object(tools_make, "HEADLESS", False),
                        mock.patch.dict(os.environ, {"HOME": self.tmp, "SAMANTHA_UNDO": os.path.join(self.tmp, "undo.jsonl")})]
        for p in self.patches:
            p.start()
        self.notes, self.table = os.path.join(self.tmp, "notes.md"), os.path.join(self.tmp, "sales.csv")
        with open(self.notes, "w", encoding="utf-8") as f:
            f.write(NOTES)
        with open(self.table, "w", encoding="utf-8") as f:
            f.write('Item,Price,Code\n"Tea, green",4.50,007\n=SUM(A1),12%,x\n')

    def tearDown(self):
        """Undo the patches and remove the temp home."""
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def parts(self, path):
        """Every XML part of an Office file, parsed: a part that does not parse fails the test."""
        with zipfile.ZipFile(path) as z:
            self.assertIsNone(z.testzip())
            return {n: ElementTree.fromstring(z.read(n)) for n in z.namelist()}

    def test_word(self):
        """Notes become a Word file with real headings, and the words read back."""
        self.assertEqual(tools_make.convert_file(f"{self.notes}\tword document"), "Made ~/notes.docx.")
        path = os.path.join(self.tmp, "notes.docx")
        body = zipfile.ZipFile(path).read("word/document.xml").decode()
        self.parts(path)
        self.assertEqual(re.findall(r'pStyle w:val="(\w+)"', body), ["Heading1", "Heading2", "Heading2", "Code", "Code"])
        text = tools_docs._doc_text(path)[0]
        for words in ("Trip to Kyoto", "Book the ryokan early", "Passports <checked>", "Café", "print(day)"):
            self.assertIn(words, text)
        if shutil.which("textutil"):  # Apple's own reader, which did not write it
            out = subprocess.run(["textutil", "-convert", "txt", "-stdout", path], capture_output=True, text=True).stdout
            self.assertIn("A plan & a budget", out)

    def test_slides(self):
        """A title slide, a slide to a heading, and every relationship points at a part that is there."""
        self.assertEqual(tools_make.convert_file(f"{self.notes}\tslides"), "Made ~/notes.pptx.")
        parts = self.parts(os.path.join(self.tmp, "notes.pptx"))
        self.assertEqual(sum(1 for n in parts if re.fullmatch(r"ppt/slides/slide\d+\.xml", n)), 3)
        for name, tree in parts.items():
            if name.endswith(".rels"):
                base = os.path.dirname(os.path.dirname(name))
                for r in tree:
                    self.assertIn(os.path.normpath(os.path.join(base, r.get("Target"))), parts, name)
        self.assertIn("Fly to Osaka", tools_docs._doc_text(os.path.join(self.tmp, "notes.pptx"))[0])

    def test_sheet_round_trip(self):
        """CSV to Excel and back: numbers are numbers, a code keeps its zeros, and a cell starting with = stays words."""
        self.assertEqual(tools_make.convert_file(f"{self.table}\tan excel file"), "Made ~/sales.xlsx.")
        path = os.path.join(self.tmp, "sales.xlsx")
        self.assertEqual(office.rows_of(path), [["Item", "Price", "Code"], ["Tea, green", "4.5", "007"], ["=SUM(A1)", "0.12", "x"]])
        sheet = zipfile.ZipFile(path).read("xl/worksheets/sheet1.xml").decode()
        self.assertNotIn("<f>", sheet)
        os.remove(self.table)
        self.assertEqual(tools_make.convert_file(f"{path}\tcsv"), "Made ~/sales.csv.")
        self.assertEqual(tools_make.read_rows(self.table)[1], ["Tea, green", "4.5", "007"])

    def test_json_round_trip(self):
        """CSV to JSON keeps every column and tells numbers from codes; JSON to CSV gives the rows back."""
        with open(os.path.join(self.tmp, "people.csv"), "w") as f:
            f.write("name,age,zip,name\nAda,36,007,Lovelace\nZoé,,123,Q,extra\n")
        self.assertEqual(tools_make.convert_file("~/people.csv\tjson"), "Made ~/people.json.")
        with open(os.path.join(self.tmp, "people.json"), encoding="utf-8") as f:
            made = json.load(f)
        self.assertEqual(made, [{"name": "Ada", "age": 36, "zip": "007", "name_": "Lovelace", "column 5": ""},
                                {"name": "Zoé", "age": None, "zip": "123", "name_": "Q", "column 5": "extra"}])
        with open(os.path.join(self.tmp, "orders.json"), "w") as f:
            json.dump({"total": 2, "orders": [{"id": 1, "tags": ["a", "b"]}, {"id": 2, "note": "hi, there"}]}, f)
        self.assertEqual(tools_make.convert_file("~/orders.json\tcsv"), "Made ~/orders.csv.")
        self.assertEqual(tools_make.read_rows(os.path.join(self.tmp, "orders.csv")), [["id", "tags", "note"], ["1", '["a", "b"]', ""], ["2", "", "hi, there"]])
        with open(os.path.join(self.tmp, "bad.json"), "w") as f:
            f.write("[1, 2, 3]")
        self.assertIn("not a list of records", tools_make.convert_file("~/bad.json\tcsv"))

    def test_pdf(self):
        """Real text in the PDF, more pages when there is more to say, and a letter it cannot draw is said, not dropped."""
        self.assertEqual(tools_make.convert_file(f"{self.notes}\tpdf"), "Made ~/notes.pdf.")
        path = os.path.join(self.tmp, "notes.pdf")
        if sys.platform == "darwin":
            js = ('ObjC.import("PDFKit"); function run(a) { var d = $.PDFDocument.alloc.initWithURL($.NSURL.fileURLWithPath(a[0])); return d.pageCount + "|" + d.string.js; }')
            out = subprocess.run(["osascript", "-l", "JavaScript", "-e", js, path], capture_output=True, text=True, timeout=60).stdout
            out = unicodedata.normalize("NFC", out)  # PDFKit hands an accent back as a letter and a mark
            self.assertTrue(out.startswith("1|"), out)
            for words in ("Trip to Kyoto", "Café", "    print(day)", "[x] Phone plan"):
                self.assertIn(words, out)
        many = office_pages.pdf([("p", "word " * 200)] * 20, "long")
        self.assertGreater(many.count(b"/Type /Page "), 3)
        with open(os.path.join(self.tmp, "tokyo.md"), "w", encoding="utf-8") as f:
            f.write("# 東京\n")
        self.assertIn("Western letters", tools_make.convert_file("~/tokyo.md\tpdf"))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "tokyo.pdf")))
        self.assertIn("Made", tools_make.convert_file("~/tokyo.md\tword"))

    def test_web_page_and_text(self):
        """The web page is one file that fetches nothing and runs nothing; plain text loses the marks."""
        self.assertIn("Made", tools_make.convert_file(f"{self.notes}\tweb page"))
        html = open(os.path.join(self.tmp, "notes.html"), encoding="utf-8").read()
        self.assertIn("&lt;checked&gt;", html)
        self.assertFalse(re.search(r"<script|src=|@import|url\(", html))
        self.assertEqual(html.count("<ul>"), html.count("</ul>"))
        self.assertIn("Made", tools_make.convert_file(f"{self.notes}\ttext"))
        self.assertIn("Book the ryokan early", open(os.path.join(self.tmp, "notes.txt"), encoding="utf-8").read())

    def test_refusals(self):
        """Nothing outside home, nothing over a file, no made-up table, and a broken file is a sentence."""
        self.assertIn("No file", tools_make.convert_file("/etc/passwd\tpdf"))
        self.assertIn("No file", tools_make.convert_file("~/nope.md\tpdf"))
        self.assertIn("I can make", tools_make.convert_file(f"{self.notes}\thologram"))
        self.assertIn("no table", tools_make.convert_file(f"{self.notes.replace('notes', 'plain')}\txlsx") if self._plain() else "")
        self.assertIn("already that kind", tools_make.convert_file(f"{self.table}\tcsv"))
        tools_make.convert_file(f"{self.notes}\tpdf")
        self.assertIn("already exists", tools_make.convert_file(f"{self.notes}\tpdf"))
        for name in ("bad.xlsx", "bad.pptx", "bad.docx"):
            with open(os.path.join(self.tmp, name), "w") as f:
                f.write("not a zip")
            self.assertRegex(tools_make.convert_file(f"~/{name}\tpdf"), "could not (?:read|open)")

    def _plain(self):
        """A markdown file with no table in it."""
        with open(os.path.join(self.tmp, "plain.md"), "w") as f:
            f.write("just words\n")
        return True

    def test_entity_bomb_is_refused(self):
        """A document that defines XML entities is not opened: that is how a small file fills the memory."""
        path = os.path.join(self.tmp, "bomb.docx")
        with zipfile.ZipFile(path, "w") as z:
            z.writestr("word/document.xml", '<?xml version="1.0"?><!DOCTYPE a [<!ENTITY b "boom">]><a><p><t>&b;</t></p></a>')
        self.assertIn("could not open", tools_docs.read_document(path))

    def test_slides_need_a_model(self):
        """With a model the outline becomes a deck; without one she says so and makes nothing."""
        out = os.path.join(self.tmp, "whales.pptx")
        with mock.patch("tools_llm.ask_llm", return_value="I could not reach a local model."):
            self.assertIn("could not write those slides", tools_make.make_slides("whales"))
        with mock.patch("tools_llm.ask_llm", return_value="# Whales\n## Food\n- Krill\n(Answered by m on this Mac, not by me.)"), \
                mock.patch("tools_image.output", return_value=out):
            self.assertIn("check the facts", tools_make.make_slides("whales"))
        self.assertIn("Krill", office.text_of(out))
        self.assertNotIn("Answered by", office.text_of(out))

    def test_undo_moves_and_new_files(self):
        """Undo walks back one step at a time: a new file goes to the Trash, then a rename, then a move."""
        os.mkdir(os.path.join(self.tmp, "box"))
        tools_files.move_file(f"{self.notes}\t{self.tmp}/box")
        tools_files.rename_file(f"{self.tmp}/box/notes.md\tkyoto.md")
        tools_make.convert_file("~/box/kyoto.md\ttext")
        self.assertIn("1. I made ~/box/kyoto.txt.", tools_undo.can_undo())
        with mock.patch.object(tools, "trash_file", side_effect=lambda p: os.remove(p) or "Moved it to the Trash.") as trash:
            self.assertIn("Trash", tools_undo.undo_last())
        trash.assert_called_once_with(os.path.join(self.tmp, "box", "kyoto.txt"))
        self.assertIn("Put back", tools_undo.undo_last())
        self.assertIn("~/notes.md again", tools_undo.undo_last())
        self.assertTrue(os.path.isfile(self.notes))
        self.assertIn("Nothing to undo", tools_undo.undo_last())

    def test_undo_edit_and_leaves_your_changes(self):
        """An edit gets its old words back. A file you changed since is left alone, and an occupied place is too."""
        import tools_write
        self.assertIn("Rewrote", tools_write._land(self.notes, "new words\n", "edit_file", confirm=lambda n, a: True))
        self.assertIn("Put back the old words", tools_undo.undo_last())
        self.assertEqual(open(self.notes, encoding="utf-8").read(), NOTES)
        tools_write._land(self.notes, "hers\n", "edit_file", confirm=lambda n, a: True)
        with open(self.notes, "w") as f:
            f.write("mine, longer than hers\n")
        self.assertIn("has changed since", tools_undo.undo_last())
        self.assertEqual(open(self.notes).read(), "mine, longer than hers\n")
        tools_files.move_file(f"{self.table}\t{self.tmp}/b.csv")
        with open(self.table, "w") as f:
            f.write("taken")
        self.assertIn("Something else is at", tools_undo.undo_last())
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "b.csv")))

    def test_undo_after_the_trash(self):
        """After a trip to the Trash, undo says where the file is, and never undoes an older step by surprise."""
        tools_files.rename_file(f"{self.table}\tb.csv")
        with mock.patch.object(tools_files.subprocess, "run"):
            tools_files.trash_file("~/b.csv")
        self.assertIn("Put Back", tools_undo.undo_last())
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "b.csv")))

    def test_undo_asks_and_says_what(self):
        """The question names the step, a no changes nothing, and the journal is private."""
        tools_files.rename_file(f"{self.table}\tb.csv")
        asked = []
        reply = harness.Session(confirm=lambda n, a: asked.append(harness.confirm_line(n, a)), log=lambda l: None).ask("undo that")
        self.assertEqual(reply, "Okay, I will not.")
        self.assertEqual(asked, ["Run undo_last()? It would undo this: I moved ~/sales.csv to ~/b.csv, just now."])
        self.assertEqual(os.stat(os.environ["SAMANTHA_UNDO"]).st_mode & 0o777, 0o600)
        self.assertTrue(os.path.isfile(os.path.join(self.tmp, "b.csv")))

    def test_headless_writes_nothing(self):
        """Tests and evals never leave a file behind."""
        with mock.patch.object(tools_make, "HEADLESS", True):
            self.assertEqual(tools_make.convert_file(f"{self.notes}\tpdf"), "Made ~/notes.pdf.")
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "notes.pdf")))


class Wiring(unittest.TestCase):
    """The phrases, and who may use the tools."""

    def test_routes(self):
        """Plain phrases reach the tool; an image, a unit and a logo still go where they went."""
        for said, name in (("turn ~/a.md into slides", "convert_file"), ('convert "~/my a.md" to pdf', "convert_file"), ("make slides about whales", "make_slides"),
                           ("undo", "undo_last"), ("convert cat.png to jpg", "convert_image"), ("convert 5 km to miles", "convert_units"),
                           ("make a logo for a deck company", "make_logo")):
            self.assertEqual([c[0] for c in tools.plan(said)], [name], said)

    def test_hidden_from_models(self):
        """No model and no MCP client is offered the newer tools."""
        import tools_more
        self.assertFalse(tools_more.HIDDEN & set(tools.model_tools()))
        self.assertLessEqual(tools_more.WRITES, tools.WRITES)

    def test_bytes_are_repeatable(self):
        """Nothing in a PDF depends on the clock, so the same words make the same file."""
        self.assertEqual(office_pages.pdf([("p", "hi")], "t"), office_pages.pdf([("p", "hi")], "t"))
        self.assertTrue(zipfile.is_zipfile(io.BytesIO(office.docx([("p", "hi")]))))


if __name__ == "__main__":
    unittest.main()
