"""app/code_pipes.py: a line of pipes, redirects and chains gives what sh gives, and a line sh would fill in by itself
(a $(...), a variable, a loop) is refused before any of it runs. Real programs in a scratch folder, no shell but to compare."""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "app"))
import code_pipes  # noqa: E402

FILES = {"a.txt": "b 2\na 1\nb 2\n", "b.txt": "kept\n", "my file.txt": "spaced\n", "logs/x.log": "ERROR one\nfine\n", "logs/y.log": "ERROR two\n"}
SAME = ("sort a.txt | uniq -c | sort -rn", "grep ERROR logs/x.log > out.txt", "cat a.txt >> b.txt", "sort < a.txt > s.txt", "cat *.txt | wc -l", "rm *.txt",
        "mkdir d && mv a.txt d/", "false && rm a.txt", "false || echo no", "true || rm a.txt; ls", "ls nope 2>/dev/null; echo done", "ls nope > out.txt 2>&1 || true",
        "cat 'my file.txt' | tr a-z A-Z", 'echo "a|b > c" > q.txt', "echo 'it is $5' > p.txt", r"echo a\ b \> c", "cd logs && cat x.log y.log > ../all.txt", "cd nope && rm ../a.txt",
        "yes | head -2", "grep zzz a.txt | wc -l", "echo '*' | cat", "ls 'a*' 2>/dev/null; echo x", "echo file2>f.txt", "echo hi # rm a.txt", "find . -name '*.log' | sort", "echo x &> both.txt",
        "false; echo after", "echo one >&2 | cat", "grep zzz a.txt; ls | head -1", "awk '{print $1}' a.txt | sort -u", "ls | false", "false | true && echo ok")
REFUSED = ("echo $(rm a.txt)", "rm `ls`", "echo $HOME | cat", 'echo "$HOME" > x', "rm a.txt && echo ${X}", "sleep 9 & rm a.txt", "cat << END", "for f in *; do rm $f; done", "(rm a.txt) | cat",
           "rm a.txt |", "rm a.txt &&", "| cat", "X=1 rm a.txt | cat", "rm a.txt; echo 'open", "rm a.txt | bash -c 'rm b.txt'", "mkdir -p x/{a,b} && rm a.txt", "rm a.txt > ", "rm a.txt\nrm b.txt | cat")


def folder(argv, at):
    """Run argv in a fresh copy of FILES: (exit code is zero, what it printed, the folder afterwards)."""
    with tempfile.TemporaryDirectory(dir=at) as d:
        for name, text in FILES.items():
            os.makedirs(os.path.dirname(os.path.join(d, name)), exist_ok=True)
            with open(os.path.join(d, name), "w") as f:
                f.write(text)
        p = subprocess.run(argv, cwd=d, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=30, env={**os.environ, "LC_ALL": "C"})
        after = {}
        for where, _, names in os.walk(d):
            for n in names:
                with open(os.path.join(where, n)) as f:
                    after[os.path.relpath(os.path.join(where, n), d)] = f.read()
        return p, after


def joined(line, at, seconds=20):
    """The line through code_pipes.py."""
    return folder([sys.executable, code_pipes.__file__, str(seconds), line], at)


class Pipes(unittest.TestCase):
    """What she proposes, joined without a shell."""

    def setUp(self):
        """A place for the scratch folders, with a file outside them."""
        place = tempfile.TemporaryDirectory()
        self.addCleanup(place.cleanup)
        self.at = place.name

    def test_same_as_a_shell(self):
        """The same files, the same words and the same pass or fail as bash."""
        for line in SAME:
            (mine, my_files), (sh, sh_files) = joined(line, self.at), folder(["bash", "-c", line], self.at)
            self.assertEqual((mine.returncode == 0, mine.stdout), (sh.returncode == 0, sh.stdout), line)
            self.assertEqual({k: v for k, v in my_files.items() if "nope" not in v}, {k: v for k, v in sh_files.items() if "nope" not in v}, line)

    def test_refused_whole(self):
        """Nothing runs when any part of the line is something a shell would fill in, and she is told why."""
        for line in REFUSED:
            p, after = joined(line, self.at)
            self.assertEqual((p.returncode, after), (2, FILES), line)
            self.assertIn("nothing was changed", p.stderr, line)

    def test_stays_inside(self):
        """> and cd never leave the folder, a link included."""
        for line in ("echo x > ../out.txt", f"echo x > {self.at}/out.txt", "ln -s .. up && echo x > up/out.txt", "cd .. && echo x > out.txt", "echo x | cat > ../out.txt"):
            p, _ = joined(line, self.at)
            self.assertNotEqual(p.returncode, 0, line)
            self.assertIn("outside this folder", p.stderr, line)
        self.assertEqual(os.listdir(self.at), [])

    def test_time_and_missing(self):
        """A stuck line is stopped, and a program that is not there is named."""
        p, _ = joined("sleep 20 | cat", self.at, seconds=1)
        self.assertEqual((p.returncode, p.stderr), (124, "stopped after 1 seconds\n"))
        p, _ = joined("nosuchthing a.txt | cat && nosuchthing", self.at)
        self.assertEqual((p.returncode, p.stderr), (127, "nosuchthing: no such program\n" * 2))

    def test_line_of(self):
        """One plain program needs no joining; a line inside sh -c is taken out of it."""
        for plain in ("python3 -m unittest", "grep 'a|b' x.txt", "find . -name '*.py'", "sh go.sh", "git commit -m 'a & b'"):
            self.assertIsNone(code_pipes.line_of(plain), plain)
        self.assertEqual(code_pipes.line_of("bash -lc 'ls | wc -l'"), "ls | wc -l")
        self.assertEqual(code_pipes.line_of("ls | wc -l"), "ls | wc -l")


if __name__ == "__main__":
    unittest.main()
