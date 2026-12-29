"""Exact table answers, charts, PDF jobs and file comparing (tools_table.py, tools_chart.py, tools_pdf.py, tools_compare.py),
on made-up files in a throwaway home.

Run: python3 tests/test_table.py
"""
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock
from xml.etree import ElementTree

os.environ["SAMANTHA_HEADLESS"] = "1"
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import office  # noqa: E402
import office_pages  # noqa: E402
import pdfkit  # noqa: E402
import tools  # noqa: E402
import tools_chart  # noqa: E402
import tools_files  # noqa: E402
import tools_llm  # noqa: E402
import tools_make  # noqa: E402
import tools_pdf  # noqa: E402

BANK = 'Date,Category,Amount,Status\n2026-01-03,Food,$12.50,paid\n2026-01-20,Rent,"1,200.00",paid\n2026-02-02,Food,8,open\n2026-02-14,Fun,,open\n2026-03-01,Food,(3.00),paid\n'


class Home(unittest.TestCase):
    """A temp home with one table in it."""

    def setUp(self):
        """Point every module at the temp home, headless off."""
        self.tmp = os.path.realpath(tempfile.mkdtemp())
        self.patches = [mock.patch.object(tools_files, "HOME", self.tmp), mock.patch.object(tools_make, "HEADLESS", False), mock.patch.object(tools_pdf, "HEADLESS", False),
                        mock.patch.dict(os.environ, {"HOME": self.tmp, "SAMANTHA_UNDO": os.path.join(self.tmp, "undo.jsonl"), "SAMANTHA_OUT": self.tmp})]
        for p in self.patches:
            p.start()
        with open(os.path.join(self.tmp, "bank.csv"), "w") as f:
            f.write(BANK)

    def tearDown(self):
        """Put it all back."""
        for p in self.patches:
            p.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)


class Tables(Home):
    """The sums were done by hand from BANK."""

    def ask(self, q, want):
        """Ask through the router; the model must never be reached."""
        with mock.patch.object(tools_llm, "ask_llm", side_effect=AssertionError("no model needed")):
            self.assertEqual(tools.act(q), want, q)

    def test_one_number(self):
        """Money, commas and brackets all count, and an empty cell is said, not counted as nothing."""
        self.ask("sum the amount column in ~/bank.csv", "Total Amount in bank.csv: 1,217.50, from 4 rows. 1 cell had no number and was left out.")
        self.ask("average amount in ~/bank.csv where status is paid", "Average Amount in bank.csv, where status is paid: 403.17, from 3 rows.")
        self.ask("highest amount in ~/bank.csv where category is food", "Highest Amount in bank.csv, where category is food: 12.50, from 3 rows.")
        self.ask("median amount in ~/bank.csv where status is paid", "Median Amount in bank.csv, where status is paid: 12.50, from 3 rows.")

    def test_groups(self):
        """By name comes out biggest first, by month in time order."""
        self.ask("total amount by category in ~/bank.csv", "Total Amount by Category in bank.csv:\nRent: 1,200\nFood: 17.50\n1 cell had no number and was left out.")
        self.ask("total amount by month in ~/bank.csv where status is paid", "Total Amount by month in bank.csv:\n2026-01: 1,212.50\n2026-03: -3")

    def test_rows(self):
        """Counting, filtering and ranking."""
        self.ask("how many rows in ~/bank.csv", "5 rows in bank.csv, not counting the first line.")
        self.ask("how many rows in ~/bank.csv where amount is over 10", "2 of 5 rows in bank.csv, where amount is over 10.")
        self.ask("how many rows in ~/bank.csv where status is not paid", "2 of 5 rows in bank.csv, where status is not paid.")
        self.ask("top 1 by amount in ~/bank.csv", "1. Date: 2026-01-20, Category: Rent, Amount: 1,200.00, Status: paid")
        self.ask("what columns are in ~/bank.csv", "bank.csv has 5 rows and 4 columns: Date, Category, Amount, Status.")

    def test_excel_too(self):
        """The same answer from a spreadsheet."""
        with open(os.path.join(self.tmp, "b.xlsx"), "wb") as f:
            f.write(office.xlsx([["Item", "Price"], ["Tea", "4.50"], ["Coffee", "5"]]))
        self.ask("total price in ~/b.xlsx", "Total Price in b.xlsx: 9.50, from 2 rows.")

    def test_mistakes_are_sentences(self):
        """A wrong column, a missing file and a column of words are all said plainly."""
        self.assertIn("There is no price column. It has: Date, Category", tools.act("total price in ~/bank.csv"))
        self.assertIn("No table called", tools.act("total price in ~/nope.csv"))
        self.assertIn("no numbers", tools.act("total category in ~/bank.csv"))
        with open(os.path.join(self.tmp, "bad.xlsx"), "w") as f:
            f.write("not a zip")
        self.assertIn("could not read", tools.act("total price in ~/bad.xlsx"))


class Charts(Home):
    """The page is checked as XML, and the drawing against its own numbers."""

    def draw(self, q):
        """(the reply, the page) for a chart request."""
        said = tools_chart.make_chart(q)
        name = re.search(r"Made ~/(\S+\.html)", said)
        self.assertTrue(name, said)
        with open(os.path.join(self.tmp, name.group(1)), encoding="utf-8") as f:
            return said, f.read()

    def test_bars_are_to_scale(self):
        """Twice the number is twice the bar, and a name with < in it is written, not run."""
        _, html = self.draw("bar chart of a<b>c 10, two 20")
        self.assertIn("a&lt;b&gt;c", html)
        self.assertNotIn("<script", html)
        svg = ElementTree.fromstring(re.search(r"<svg.*</svg>", html, re.S).group(0))
        wide = {g.get("aria-label").split(":")[0]: float(re.search(r"h([\d.]+)q", g.find("path").get("d")).group(1)) + 4 for g in svg.iter("g") if g.get("aria-label")}
        self.assertAlmostEqual(wide["two"], 2 * wide["a<b>c"], delta=0.3)

    def test_line_over_time(self):
        """Months get a line with a point each, and the left-out cell is said in the reply."""
        said, html = self.draw("chart amount by month in ~/bank.csv")
        self.assertIn("1 cell had no number", said)
        self.assertEqual(html.count('class="dot"'), 3)
        ElementTree.fromstring(re.search(r"<svg.*</svg>", html, re.S).group(0))

    def test_ticks(self):
        """Round steps that cover the data, with zero among them."""
        self.assertEqual(tools_chart.ticks(0, 2081), [0, 1000, 2000, 3000])
        for low, high in ((0, 1), (-5, 3), (0, 0), (12, 13), (0, 1e9), (-0.4, -0.1), (0, 0.07)):
            got = tools_chart.ticks(low, high)
            self.assertIn(0, got)
            self.assertTrue(got[0] <= low and got[-1] >= high and 2 <= len(got) <= 9, (low, high, got))

    def test_long_tail_folds(self):
        """More than twenty groups: the rest become one bar, and nothing is lost from the total."""
        with open(os.path.join(self.tmp, "many.csv"), "w") as f:
            f.write("Name,N\n" + "".join(f"n{i},{i}\n" for i in range(1, 41)))
        pairs = tools_chart._read("chart n by name in ~/many.csv")[0]
        self.assertEqual((len(pairs), pairs[-1][0], sum(v for _, v in pairs)), (20, "21 others", 820))


@unittest.skipUnless(sys.platform == "darwin", "PDFKit is macOS only")
class Pdfs(Home):
    """Real PDFs through PDFKit."""

    def setUp(self):
        """Two PDFs: one page, and four pages that say which they are."""
        super().setUp()
        self.one, self.four = os.path.join(self.tmp, "one.pdf"), os.path.join(self.tmp, "four.pdf")
        with open(self.one, "wb") as f:
            f.write(office_pages.pdf([("p", "Only page")], "one"))
        page = [("p", f"line {i}") for i in range(200)]
        with open(self.four, "wb") as f:
            f.write(office_pages.pdf(page, "four"))
        self.most = pdfkit.pages(self.four)

    def test_join_cut_count(self):
        """Joined pages add up, cut pages are the ones asked for, and the originals do not change."""
        before = open(self.four, "rb").read()
        self.assertEqual(tools_pdf.join_pdfs("~/one.pdf and ~/four.pdf"), f"Made ~/one-joined.pdf, {self.most + 1} pages from 2 files.")
        self.assertTrue(pdfkit.text(os.path.join(self.tmp, "one-joined.pdf")).startswith("Only page"))
        self.assertIn("2 pages. The original is unchanged.", tools_pdf.pdf_pages("~/four.pdf\t2 to 3"))
        text = pdfkit.text(os.path.join(self.tmp, "four-pages-2-3.pdf"))
        self.assertNotIn("line 0\n", text)
        self.assertEqual(tools_pdf.count_pages("~/one.pdf"), "~/one.pdf has 1 page.")
        self.assertEqual(open(self.four, "rb").read(), before)

    def test_pictures(self):
        """A folder of scans becomes one PDF in counting order, 2 before 10."""
        os.mkdir(os.path.join(self.tmp, "Scans"))
        pixel = bytes.fromhex("89504e470d0a1a0a0000000d49484452000000010000000108060000001f15c4890000000d49444154789c63f8cfc0f01f0005000105bfe2d5c40000000049454e44ae426082")
        for n in (10, 2, 1):
            with open(os.path.join(self.tmp, "Scans", f"page {n}.png"), "wb") as f:
                f.write(pixel)
        self.assertEqual([os.path.basename(p) for p in tools_pdf._named("all the pictures in ~/Scans")[0]], ["page 1.png", "page 2.png", "page 10.png"])
        self.assertIn("3 pages from 3 files", tools_pdf.join_pdfs("all the pictures in ~/Scans"))

    def test_refusals(self):
        """Pages that are not there, a file that is not a PDF, and a path outside home."""
        self.assertIn("Which ones", tools_pdf.pdf_pages("~/one.pdf\t7"))
        with open(os.path.join(self.tmp, "fake.pdf"), "w") as f:
            f.write("words")
        self.assertIn("not a PDF", tools_pdf.join_pdfs("~/one.pdf and ~/fake.pdf"))
        self.assertFalse(os.path.exists(os.path.join(self.tmp, "one-joined.pdf")))
        self.assertIn("No file", tools_pdf.join_pdfs("~/one.pdf and /etc/x.pdf"))


class Comparing(Home):
    """Two files and a folder of copies, all made here."""

    def write(self, name, text):
        """A file in the temp home."""
        path = os.path.join(self.tmp, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def test_two_files(self):
        """Only the lines that differ are shown."""
        self.write("a.txt", "milk\neggs\nbread\n")
        self.write("b.txt", "milk\nham\nbread\n")
        self.assertEqual(tools.act("compare ~/a.txt and ~/b.txt"), "- is only in ~/a.txt, + is only in ~/b.txt.\n- eggs\n+ ham")
        self.assertIn("exactly the same", tools.act("compare a.txt with a.txt"))
        self.assertIn("No file", tools.act("compare a.txt and /etc/hosts.txt"))

    def test_duplicates(self):
        """Same contents count, same size alone does not, and hidden files are left out."""
        for name, text in (("d/one.txt", "same"), ("d/sub/two.txt", "same"), ("d/other.txt", "diff"), ("d/.hidden", "same")):
            self.write(name, text)
        got = tools.act("find duplicates in ~/d")
        self.assertIn("2 copies, 4 bytes each:\n  ~/d/one.txt\n  ~/d/sub/two.txt", got)
        self.assertNotIn("other.txt", got)
        self.assertNotIn(".hidden", got)

    def test_search_inside(self):
        """Files that mention the words are named with the line, and hidden files are left out."""
        for name, text in (("d/one.txt", "milk\nPassport number\n"), ("d/sub/two.md", "renew passport"), ("d/other.txt", "eggs"), ("d/.hidden.txt", "passport")):
            self.write(name, text)
        self.assertEqual(tools.act("search ~/d for passport"), "~/d/one.txt: Passport number\n~/d/sub/two.md: renew passport")
        self.assertIn("no mention", tools.act("which files in ~/d mention zebra"))
        self.assertIn("No folder", tools.TOOLS["search_files"]("passport\t/etc"))


if __name__ == "__main__":
    unittest.main()
