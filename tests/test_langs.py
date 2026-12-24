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
    ("quanto fa 17 per 23", "calculate 17 times 23", "it"),
    ("was ist 15% von 240", "calculate 15% of 240", "de"),
    ("cuántos días faltan para Navidad", "days until christmas", "es"),
    ("apri example.com e poi torna indietro", "open example.com, then go back", "it"),
]

REPLIES = [
    ("Volume at 30.", "de", "Lautstärke auf 30."),
    ("It is 3:13 AM on Thursday in London.", "fr", "Il est 03:13 à Londres."),
    ("It is 12:05 AM on Thursday in Tokyo.", "es", "Son las 00:05 en Tokio."),
    ("It is 12:13 PM on Thursday in Tokyo.", "pt", "São 12:13 em Tóquio."),
    ("Berlin: Light rain, +5°C, feels -2°C", "de", "Berlin: leichter Regen, 5 °C, gefühlt -2 °C"),
    ("2 days until December 25.", "it", "Mancano 2 giorni al 25 dicembre."),
    ("2 days until December 25, 2026.", "es", "Faltan 2 días para el 25 de diciembre de 2026."),
    ("Opened Calculator.", "es", "Abrí Calculadora."),
    ("Something else.", "es", "Something else."),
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

    def test_replies(self):
        """Her replies are written the way that language writes them: its clock, its names, its dates."""
        for said, lang, want in REPLIES:
            self.assertEqual(langs.reply(said, lang), want)

    def test_acts(self):
        """A button that buys or deletes is seen for what it is in every language."""
        for label, kind in (("Comprar ahora", "pay"), ("Supprimer le compte", "destroy"), ("Kostenpflichtig bestellen", "pay"), ("Enviar", "send"), ("Consenti", "grant")):
            self.assertEqual(langs.acts(label), {kind}, label)
        self.assertEqual(langs.acts("Next page"), set())

    def test_the_page_agrees(self):
        """web/langs.js is fresh, and says the same."""
        self.assertEqual(subprocess.run([sys.executable, "scripts/gen_langs_js.py", "--check"], cwd=REPO).returncode, 0)
        js = "require(process.argv[1]);const L=globalThis.SamanthaLangs;console.log(JSON.stringify([JSON.parse(process.argv[2]).map(L.english),JSON.parse(process.argv[3]).map(r=>L.reply(r[0],r[1]))]))"
        out = subprocess.run(["node", "-e", js, os.path.join(REPO, "web", "langs.js"), json.dumps([c[0] for c in CASES] + ["open notes"]), json.dumps([r[:2] for r in REPLIES])], capture_output=True, text=True, timeout=30)
        said, replies = json.loads(out.stdout or "null") or self.fail(out.stderr)
        self.assertEqual(said, [[c[1], c[2]] for c in CASES] + [None])
        self.assertEqual(replies, [r[2] for r in REPLIES])


if __name__ == "__main__":
    unittest.main()
