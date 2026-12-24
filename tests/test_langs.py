"""app/langs.py: commands in five more languages become the right English command, English is never taken for another
language, and the landing page's copy (web/langs.js) agrees word for word."""
import json
import os
import subprocess
import sys
import unittest
from unittest import mock

os.environ["SAMANTHA_HEADLESS"] = "1"
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(REPO, "app"), os.path.join(REPO, "eval")]
import actions  # noqa: E402
import harness  # noqa: E402
import langs  # noqa: E402
import tools  # noqa: E402

CASES = [
    ("abre wikipedia.org y haz clic en Historia", "open wikipedia.org, then click Historia", "es"),
    ("¿Qué hora es en Tokio?", "time in tokyo", "es"),
    ("pon el volumen al 30, por favor", "set the volume to 30", "es"),
    ("busca sal y pimienta", "search for sal y pimienta", "es"),
    ("recuérdame llamar a mamá", "remind me to llamar a mamá", "es"),
    ("ouvre python.org, clique sur Downloads puis lis la page", "open python.org, then click Downloads, then read it", "fr"),
    ("quelle heure est-il à Londres", "time in london", "fr"),
    ("mets un minuteur de 5 minutes", "set a timer for 5 minutes", "fr"),
    ("Öffne wikipedia.org und suche nach Alan Turing", "open wikipedia.org, then search for Alan Turing", "de"),
    ("stelle die Lautstärke auf 40", "set the volume to 40", "de"),
    ("wie ist das Wetter in Berlin", "weather in Berlin", "de"),
    ("abra o site example.com e clique em Preços", "open example.com, then click Preços", "pt"),
    ("que horas são em Londres", "time in london", "pt"),
    ("apri la calcolatrice", "open calculator", "it"),
    ("che tempo fa a Roma", "weather in rome", "it"),
    ("apri example.com e poi torna indietro", "open example.com, then go back", "it"),
]


class Langs(unittest.TestCase):
    """The tables, both copies of them."""

    def test_cases(self):
        """Each sentence is its English command, in its language."""
        for said, want, lang in CASES:
            self.assertEqual(langs.english(said), (want, lang), said)

    def test_english_is_left_alone(self):
        """No English command her router knows is taken for another language on its way in."""
        for q, tool, _ in actions.CASES:
            if tool and langs.english(q):
                self.assertTrue(tools.plan(q), q)  # the harness only looks here when the router does not know it
        for q in ("what is turing", "die hard is a christmas movie", "va bene", "who is la la land's director", "note to self"):
            self.assertIsNone(langs.english(q), q)

    def test_harness(self):
        """Through the harness: the English tool runs, a write still asks, the reply is in your language."""
        asked = []
        s = harness.Session(confirm=lambda n, a: asked.append(n) or True, log=lambda l: None)
        self.assertEqual(s.ask("apunta comprar leche"), "Anotado: comprar leche")
        self.assertEqual(asked, ["new_note"])
        no = harness.Session(confirm=lambda n, a: False, log=lambda l: None)
        self.assertEqual(no.ask("recuérdame llamar a mamá"), "Vale, no lo hago.")

    def test_acts(self):
        """A button that buys or deletes is seen for what it is in every language."""
        for label, kind in (("Comprar ahora", "pay"), ("Supprimer le compte", "destroy"), ("Kostenpflichtig bestellen", "pay"), ("Enviar", "send"), ("Consenti", "grant")):
            self.assertEqual(langs.acts(label), {kind}, label)
        self.assertEqual(langs.acts("Next page"), set())

    def test_the_page_agrees(self):
        """web/langs.js is fresh, and says the same."""
        self.assertEqual(subprocess.run([sys.executable, "scripts/gen_langs_js.py", "--check"], cwd=REPO).returncode, 0)
        js = "require(process.argv[1]);const L=globalThis.SamanthaLangs;console.log(JSON.stringify([JSON.parse(process.argv[2]).map(L.english),L.reply('Volume at 30.','de')]))"
        out = subprocess.run(["node", "-e", js, os.path.join(REPO, "web", "langs.js"), json.dumps([c[0] for c in CASES] + ["open notes"])], capture_output=True, text=True, timeout=30)
        said, reply = json.loads(out.stdout or "null") or self.fail(out.stderr)
        self.assertEqual(said, [[c[1], c[2]] for c in CASES] + [None])
        self.assertEqual(reply, "Lautstärke auf 30.")


if __name__ == "__main__":
    unittest.main()
