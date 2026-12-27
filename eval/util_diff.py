"""Do tools_util.py and its JavaScript twin in web/samantha.js say the same thing?

Every phrasing below goes through tools.act() and through Samantha.route() plus
Samantha.util[tool](arg) under node. The two must return the exact same words, or
the landing page is showing a tool that does not behave like the real one. Only
tools with a fixed answer are diffed; dice, coins, passwords and uuids are checked
for shape.

Run: python3 eval/util_diff.py
"""
import json
import os
import re
import subprocess
import sys

os.environ["SAMANTHA_HEADLESS"] = "1"
os.environ["SAMANTHA_MEMORY"] = "/nonexistent/samantha-memory.json"  # the diff must not read anyone's real memory
REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import tools

FIXED = [
    "caesar hello by 3", "shift attack at dawn by 5", "unshift khoor by 3", "caesar back phhw ph by 3",
    "break the cipher: phhw ph dw qrrq lq wkh jdughq ehklqg wkh krxvh", "crack this code: wkh vhfuhw lv lq wkh gudzhu", "decode this caesar cipher: wkh txlfn eurzq ira", "decrypt the cipher: phhw ph dw qrrq lq wkh jdughq",
    "break the cipher: abc", "3^x = 13 mod 17", "discrete log of 5^x = 1213 mod 2063", "find 2^x = 70 mod 101",
    "is 4861 a good prime for diffie-hellman", "is 4547 a safe prime", "check the dh prime: 2063", "is 4859 a good prime",
    "what is itunes", "what happened to iPhoto?", "what does the console app do", "what is system preferences", "what is grapher", "what replaced aperture", "what happened to idvd", "tell me about audio midi setup",
    "which app do i use to combine pdfs", "which app combines pdfs", "how do i record my screen on my mac", "how do i sign a pdf in preview", "which app is best for making slides", "what do i use on a mac to scan a document",
    "calculate 17*23", "calc 2^10", "compute 15% of 80", "math sqrt(144) + 1", "calculate 1/0", "calculate 10 // 3", "calculate -7 % 3",
    "calculate 2 ** -1", "calculate -2**2", "calculate (1+2)*(3+4)", "calculate 0.1 + 0.2", "calculate pi", "calculate 9**9999", "calculate hello",
    "calculate __import__('os')", "calculate 1,000 * 3", "calculate 3 x 4", "calculate 7 / 2", "calculate 2 +", "calculate ((2)", "calculate abs(-5)",
    "convert 5 km to miles", "convert 212 f to c", "convert 0 c to k", "convert 1 lb to oz", "convert 1 mile to feet", "convert 2 hours to minutes",
    "convert 3 cups to ml", "convert 5 km to kg", "convert nonsense", "convert 100 celsius to fahrenheit", "convert -40 f to c", "convert 1 gallon to liters",
    "5 feet in cm", "what's 0 kelvin in celsius", "how many ounces in a pound", "how many seconds in a day", "how many km is 26.2 miles", "how many kg is 1,000 lbs", "convert 1,000 lbs to kg", "how many bananas in a crate",
    "square root of 2", "what's the square root of 16", "calculate 3 squared", "calculate 2 to the power of 10", "calculate 20 percent of 50",
    "uppercase this: hello", "morse ... --- ...", "what does .... .. / - .... . .-. . mean in morse", "decode morse ..-.", "... --- ...", ".... .. / - .... . .-. .", "how many km in a light year", "2 light years in miles", "1 lightyear to km",
    "how many letters in mississippi", "what is MCMXCIX in numbers", "what's iiii as a number", "roman numeral for 1999", "tip on $82.50 at 18%", "tip on 45", "what's the tip on 100 at 20",
    "sha256 of hello", "hash hello world", "hash: turing",
    "base64 encode hi there", "base64 decode aGkgdGhlcmU=", "base64 decode %%%", "base64 encode café", "base64 decode Y2Fmw6k=",
    "count words in one two three", "word count of hi", "word count: a  b   c",
    "reverse abc", "reverse: hello world", "shout hey there", "uppercase quiet please", "morse sos", "morse code for hello 42",
    "pretty print json {\"a\":[1,2]}", "format json {bad", "prettify json [1, 2, 3]",
    "is 17 prime", "is 91 a prime", "factor 84", "prime factors of 600851475143", "is 1 prime", "factorize 97",
    "roman numerals for 2026", "roman numeral 4", "1999 in roman numerals", "roman numerals for 4000",
    "tip on 45", "what's the tip on 100", "tip for 12.5", "tip on 0", "tip on -10", "is -7 prime", "factor -12", "roman numerals for -5",
    "what time is 3pm pst in tokyo", "convert 3pm pst to tokyo", "15:30 london to new york", "noon utc in vancouver", "midnight est to london", "3:30 p.m. PST in Tokyo", "10pm eastern time in pacific", "9am Asia/Tokyo to Europe/London", "11:59 pm hst to auckland", "12am jst in honolulu", "whats 9am utc in narnia", "13pm pst in tokyo", "3pm est to japan", "noon in kenya to rome", "3pm here in atlantis", "time in narnia", "time difference between london and narnia", "days until 2000-01-01", "100 days from now", "3 weeks ago", "2 months after 2026-01-31", "1 month after january 31 2024", "13 months after 2026-01-31", "a week before christmas", "what day of the week was july 4 1976", "what day was 4 july 1976", "day of the week for 29th february 2024", "what day is 2026-02-30", "what day of the week is 2023-02-29", "days between 2026-01-01 and 2026-12-25", "days between 9999-12-31 and 0001-01-01", "days between yesterday and tomorrow", "how many days between july 4 1776 and 2026-07-04", "1 day before 0001-01-01", "999999 years from now", "5 days from tomorrow", "0 days from today", "ten years after 2016-02-29", "days until 2999-12-31", "days until soon", "days until 2026-02-31", "days until dec 25 2999", "days until 4th of july 2999", "days until july 4", "days until feb 30 2999", "days until tomorrow",
    "recall my dog", "forget zebra", "can you please calculate 6*7 for me", "hey calculate 8 + 8", "please convert 10 km to miles",
]
NOT_COMMANDS = ["convert this to javascript", "convert it to go", "what is music", "how do i fix my bike", "how do i cook rice on my mac", "what is motion", "which app should i build next", "what is turing", "calculating machines are cool", "roll call", "hash browns are good", "reverse psychology"]
SHAPES = {"flip a coin": r"(Heads|Tails)\.", "roll 2d6": r"\d+ \+ \d+ = \d+", "roll a die": r"[1-6]", "roll a d20": r"\d+", "roll d20": r"\d+",
          "random number between 5 and 9": r"[5-9]", "random number from 5-9": r"[5-9]", "make me a password": r".{16}", "generate a strong password of 24 characters": r".{24}",
          "make a uuid": r"[0-9a-f-]{36}", "time in tokyo": r"It is \d+:\d\d [AP]M on \w+ in Tokyo\.", "what time is it in rome": r"It is \d+:\d\d [AP]M on \w+ in Rome\.", "time in est": r"It is \d+:\d\d [AP]M on \w+ in EST\.",
          "what's the time difference between tokyo and mumbai": r"Mumbai is 3 hours 30 minutes behind Tokyo\. It is \d+:\d\d [AP]M in Tokyo and \d+:\d\d [AP]M(?: on \w+)? in Mumbai\.",
          "how many hours ahead is tokyo": r"(?:Tokyo is \d+ hours ahead of here|No difference)\. It is \d+:\d\d [AP]M here and \d+:\d\d [AP]M(?: on \w+)? in Tokyo\.", "what day is it": r"It is \w+, \w+ \d+, \d{4}\.",
          "days until christmas": r"\d+ days? until December 25, \d{4}\.|That is today\.", "roll 500d6": r"Up to 100 dice.*"}
MAC_ONLY = ["disk space", "uptime", "how much memory do i have", "cpu load", "what is my ip", "what wifi am i on", "system info",
            "copy hello to my clipboard", "lock the screen", "reveal ~/Documents in finder", "list my shortcuts", "run shortcut morning routine", "list my mcp tools", "call mcp samantha calculate {}", "read my screen", "what does document ~/a.pdf say about milk", "in document ~/a.pdf what is the total", "on my screen, what is the total", "read document ~/notes.pdf", "find milk in document ~/notes.pdf", "find milk on my screen", "list my tabs", "switch to the github tab", "close the github tab", "read tab 2", "read this tab", "transcribe the video ~/Desktop/clip.mp4", "what does the audio ~/Desktop/memo.m4a say", "unread mail", "anything from the bank in my mail today", "find report.pdf", "what's in my downloads", "how big is ~/Documents", "move ~/Desktop/a.txt to ~/Documents", "zip ~/Desktop/photos", "trash ~/Desktop/a.txt",
            "stats on sales.csv", "chart sales.csv", "average of the price column in sales.csv", "plot column price of sales.csv",
            "what are my reminders", "complete the reminder to buy milk", "add lunch with sam to my calendar tomorrow at noon",
            "what's on my calendar tomorrow", "search notes for eggs", "add eggs to my shopping note",
            "turn on dark mode", "dark mode off", "what apps are running", "quit spotify", "close the app slack",
            "turn on do not disturb", "turn on bluetooth", "bluetooth status",
            "git status", "git status of nimble", "recent commits", "run the tests", "open prs", "open turing in the editor",
            "undo that", "what can you undo", "convert ~/notes.md to pdf", "convert ~/sales.csv to json", "turn ~/people.json into a spreadsheet", "turn ~/sales.csv into an excel spreadsheet", "make slides from ~/notes.md", "make a presentation about whales",
            "combine ~/a.pdf and ~/b.pdf", "turn ~/Desktop/receipt.jpg into a pdf", "extract pages 2 to 5 of ~/report.pdf", "how many pages in ~/report.pdf",
            "chart amount by month in ~/bank.csv", "bar chart of tea 3, coffee 5, water 9", "total amount by category in ~/bank.csv", "how many rows in ~/bank.csv where status is paid",
            "compare ~/a.txt and ~/b.txt", "what changed between old.docx and new.docx", "find duplicates in my downloads",
            "list my routines", "what's scheduled", "what do you remember about me", "what are my instructions", "check my watched pages", "search my chats for bread",
            "when i say wrap up, flip a coin; roll a die", "from now on, answer in one sentence", "watch example.com for sold out", "quiz me on ~/bio.md"]

JS = """
require(process.argv[1].replace("samantha.js", "macapps.js")); require(process.argv[1]);
const S = globalThis.Samantha, cases = JSON.parse(process.argv[2]);
(async () => {
  const out = [];
  for (const q of cases) {
    const r = S.route(q);
    out.push(r && r.tool && S.util[r.tool] ? {tool: r.tool, text: await S.util[r.tool](r.arg)} : {tool: r && r.tool || null, text: null});
  }
  console.log(JSON.stringify(out));
})();
"""


def js(queries):
    """Run every query through the JS router and its util tool, under node."""
    p = subprocess.run(["node", "-e", JS, os.path.join(REPO, "web", "samantha.js"), json.dumps(queries)], capture_output=True, text=True)
    if p.returncode:
        sys.exit("node failed:\n" + p.stderr[-600:])
    return json.loads(p.stdout)


def main():
    """Diff every phrasing between Python and JavaScript and exit non-zero on any difference."""
    fails = 0
    queries = FIXED + NOT_COMMANDS + list(SHAPES) + MAC_ONLY
    theirs = dict(zip(queries, js(queries)))
    for q in FIXED:
        py, web = tools.act(q), theirs[q]["text"]
        if py != web:
            fails += 1
            print(f"DIFF  {q!r}\n      python: {py!r}\n      js:     {web!r}")
    for q in NOT_COMMANDS:
        if tools.act(q) is not None or theirs[q]["tool"] is not None:
            fails += 1
            print(f"STOLE {q!r}: python {tools.act(q)!r}, js tool {theirs[q]['tool']!r}")
    for q, shape in SHAPES.items():
        for side, text in (("python", tools.act(q)), ("js", theirs[q]["text"])):
            if not re.fullmatch(shape, text or ""):
                fails += 1
                print(f"SHAPE {side} {q!r}: {text!r}")
    # only the route is checked here. "run the tests" really ran the whole suite again, one file at a time, on any Mac
    # whose projects folder holds this repo; test.yml and gate.sh already run every one of those files themselves
    tools.run_tests = lambda *a: "routed"
    # "how big is ~/Documents" counted every file of the real folder: 210,000 of them, most of the gate's time
    tools.folder_size = lambda *a: "routed"
    for q in MAC_ONLY:
        if not theirs[q]["tool"] or "real Mac" not in (theirs[q]["text"] or ""):
            fails += 1
            print(f"ROUTE js {q!r} -> {theirs[q]}")
        if tools.act(q) is None:
            fails += 1
            print(f"ROUTE python {q!r} -> None")
    total = len(FIXED) + len(NOT_COMMANDS) + len(SHAPES) * 2 + len(MAC_ONLY) * 2
    print(f"{total - fails}/{total} agree")
    sys.exit(1 if fails else 0)


if __name__ == "__main__":
    main()
