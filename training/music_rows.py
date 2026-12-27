"""Training rows for her music theory head (SKILL_HEADS["music_theory"] in app/tools_learn.py): short lessons on intervals,
scales, chords and key signatures. Every note is spelled out here in code from semitone arithmetic, never by a model, and every
claim a lesson makes is parsed back and recomputed before the row is kept.

Spelling is the part a model gets wrong: D major is D E F# G A B C#, each letter once, not D E Gb G A B Db. So notes are built
from a letter and the accidental that letter needs, which is what `spell` does.

    python3 training/music_rows.py    # writes data/music-head/train.jsonl and valid.jsonl, for the head's training run
"""
import json
import os
import random
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import tools_learn  # noqa: E402

OUT = os.path.join(REPO, "data", "music-head")
TRAIN_EACH, VALID_EACH = 80, 8  # rows per topic
LETTERS = "CDEFGAB"
BASE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MAJOR = (0, 2, 4, 5, 7, 9, 11)
MINOR = (0, 2, 3, 5, 7, 8, 10)
CHORDS = {"major": (0, 4, 7), "minor": (0, 3, 7), "diminished": (0, 3, 6), "augmented": (0, 4, 8)}
SEVENTHS = {"major seventh": (0, 4, 7, 11), "dominant seventh": (0, 4, 7, 10), "minor seventh": (0, 3, 7, 10)}
# interval name -> (letters to count up, semitones)
INTERVALS = {"minor second": (1, 1), "major second": (1, 2), "minor third": (2, 3), "major third": (2, 4),
             "perfect fourth": (3, 5), "perfect fifth": (4, 7), "minor sixth": (5, 8), "major sixth": (5, 9),
             "minor seventh": (6, 10), "major seventh": (6, 11), "octave": (7, 12)}
SHARP_ORDER, FLAT_ORDER = "FCGDAEB", "BEADGCF"
# major key -> (how many, "sharps" or "flats"). The circle of fifths, both spellings of six.
SIGNATURES = {"C": (0, "sharps"), "G": (1, "sharps"), "D": (2, "sharps"), "A": (3, "sharps"), "E": (4, "sharps"),
              "B": (5, "sharps"), "F#": (6, "sharps"), "F": (1, "flats"), "Bb": (2, "flats"), "Eb": (3, "flats"),
              "Ab": (4, "flats"), "Db": (5, "flats"), "Gb": (6, "flats")}
PLAIN_KEYS = ("C", "G", "D", "A", "E", "F", "Bb", "Eb", "Ab")  # the keys whose scales stay inside one sharp or flat per letter


def article(note):
    """"an" before A, E and F, which are said with a vowel sound, and "a" before the rest."""
    return "an" if note.split()[0].lower() in ("octave", "augmented") or (len(note) <= 2 and note[0] in "AEF") else "a"


def semitone(note):
    """A note name's pitch class: F# is 6, Bb is 10."""
    return (BASE[note[0]] + note.count("#") - note.count("b")) % 12


def spell(letter, target):
    """The note on this letter whose pitch class is target: ("E", 3) is Eb, ("F", 6) is F#."""
    diff = (target - BASE[letter]) % 12
    if diff > 6:
        diff -= 12
    return letter + ("#" * diff if diff > 0 else "b" * -diff)


def scale(tonic, pattern=MAJOR):
    """The seven notes of a scale on this tonic, each letter used once."""
    start = LETTERS.index(tonic[0])
    return [spell(LETTERS[(start + i) % 7], (semitone(tonic) + step) % 12) for i, step in enumerate(pattern)]


def chord(root, steps):
    """A chord's notes: every other letter up from the root, spelled to the steps given."""
    start = LETTERS.index(root[0])
    return [spell(LETTERS[(start + 2 * i) % 7], (semitone(root) + step) % 12) for i, step in enumerate(steps)]


def above(note, name):
    """The note one named interval above this one."""
    letters, steps = INTERVALS[name]
    return spell(LETTERS[(LETTERS.index(note[0]) + letters) % 7], (semitone(note) + steps) % 12)


def relative_minor(key):
    """The minor key that shares a key signature with this major one: its sixth degree."""
    return scale(key)[5]


def wrong_notes(text):
    """Every claim in the text whose notes do not come out, recomputed here. The lessons are written in these exact shapes."""
    out = []
    for tonic, kind, notes in re.findall(r"The ([A-G][#b]?) (major|natural minor) scale is ([A-G][#b]?(?: [A-G][#b]?)+)\.", text):
        if notes.split() != scale(tonic, MAJOR if kind == "major" else MINOR):
            out.append(f"The {tonic} {kind} scale is {notes}.")
    for root, quality, notes in re.findall(r"An? ([A-G][#b]?) (major seventh|dominant seventh|minor seventh|major|minor|diminished|augmented) "
                                          r"chord is ([A-G][#b]?(?: [A-G][#b]?)+)\.", text):
        steps = CHORDS.get(quality) or SEVENTHS[quality]
        if notes.split() != chord(root, steps):
            out.append(f"A {root} {quality} chord is {notes}.")
    for name, note, got in re.findall(r"An? (" + "|".join(INTERVALS) + r") above ([A-G][#b]?) is ([A-G][#b]?)\.", text):
        if got != above(note, name):
            out.append(f"A {name} above {note} is {got}.")
    for key, count, kind in re.findall(r"([A-G][#b]?) major has (\d+|no) (sharps?|flats?)\.", text):
        want, wkind = SIGNATURES[key]
        if (0 if count == "no" else int(count)) != want or not wkind.startswith(kind.rstrip("s")):
            out.append(f"{key} major has {count} {kind}.")
    for key, rel in re.findall(r"The relative minor of ([A-G][#b]?) major is ([A-G][#b]?) minor\.", text):
        if rel != relative_minor(key):
            out.append(f"The relative minor of {key} major is {rel} minor.")
    return out


def intervals(rng):
    """One named interval above a note, counted in letters and semitones."""
    note, name = rng.choice(("C", "D", "E", "F", "G", "A", "Bb", "Eb", "F#")), rng.choice(list(INTERVALS))
    letters, steps = INTERVALS[name]
    got = above(note, name)
    return (f"What note is {article(name)} {name} above {note}?",
            f"{article(name).capitalize()} {name} is {letters} letter{'s' * (letters != 1)} up and {steps} semitones. {letters} letters up from {note[0]} is {got[0]}. "
            f"From {note} to {got} is {steps} semitones. {article(name).capitalize()} {name} above {note} is {got}.")


def major_scale(rng):
    """The notes of a major scale, from its pattern of tones and semitones."""
    tonic = rng.choice(PLAIN_KEYS)
    notes = scale(tonic)
    return (f"What are the notes of the {tonic} major scale?",
            f"A major scale goes tone, tone, semitone, tone, tone, tone, semitone. Start on {tonic} and use each letter once. "
            f"The {tonic} major scale is {' '.join(notes)}. The last step, {notes[6]} to {notes[0]}, is the closing semitone.")


def minor_scale(rng):
    """The notes of a natural minor scale."""
    tonic = rng.choice(("A", "E", "B", "D", "G", "C", "F"))
    notes, third = scale(tonic, MINOR), scale(tonic)[2]
    return (f"What are the notes of the {tonic} natural minor scale?",
            f"A natural minor scale goes tone, semitone, tone, tone, semitone, tone, tone. The {tonic} natural minor scale is "
            f"{' '.join(notes)}. The third is {notes[2]}, not the {third} a major scale would use, and that is what makes it sound minor.")


def triads(rng):
    """A three note chord, built on every other letter."""
    root, quality = rng.choice(("C", "D", "E", "F", "G", "A", "Bb", "Eb")), rng.choice(list(CHORDS))
    steps = CHORDS[quality]
    notes = chord(root, steps)
    return (f"What notes are in {article(root)} {root} {quality} chord?",
            f"Take every other letter up from {root}: {notes[0]}, {notes[1]}, {notes[2]}. A {quality} chord puts them "
            f"{steps[1]} and {steps[2]} semitones above the root. {article(root).capitalize()} {root} {quality} chord is {' '.join(notes)}.")


def sevenths(rng):
    """A four note chord, a triad with one more letter on top."""
    root, quality = rng.choice(("C", "D", "E", "F", "G", "A", "Bb")), rng.choice(list(SEVENTHS))
    steps = SEVENTHS[quality]
    notes = chord(root, steps)
    return (f"What notes are in {article(root)} {root} {quality} chord?",
            f"Start with the triad {' '.join(notes[:3])} and add one more letter on top, {notes[3]}, {steps[3]} semitones above "
            f"the root. {article(root).capitalize()} {root} {quality} chord is {' '.join(notes)}.")


def signatures(rng):
    """How many sharps or flats a major key carries."""
    key = rng.choice(list(SIGNATURES))
    count, kind = SIGNATURES[key]
    order = (SHARP_ORDER if kind == "sharps" else FLAT_ORDER)[:count]
    which = ", ".join(order) if count else "none"
    return (f"How many sharps or flats are in the key of {key} major?",
            f"Sharps arrive in the order {', '.join(SHARP_ORDER)} and flats in the order {', '.join(FLAT_ORDER)}. "
            f"{key} major has {count if count else 'no'} {kind if count != 1 else kind[:-1]}. They are: {which}.")


def relatives(rng):
    """The minor key that shares a major key's signature."""
    key = rng.choice(list(SIGNATURES))
    rel, count, kind = relative_minor(key), *SIGNATURES[key]
    return (f"What is the relative minor of {key} major?",
            f"The relative minor starts on the sixth degree of the major scale. The sixth note of {key} major is {rel}. "
            f"The relative minor of {key} major is {rel} minor. Both carry the same key signature, "
            f"{count if count else 'no'} {kind if count != 1 else kind[:-1]}.")


# (problem maker, the steps, topics trained on, a topic kept for valid)
LESSONS = (
    (intervals, ("An interval is a distance, counted two ways: how many letters, and how many semitones.",
                 "Count the letters up from the starting note.", "Then check the semitones to get the accidental right."),
     ("intervals", "about intervals", "how intervals work", "music intervals"), "naming an interval in music"),
    (major_scale, ("A major scale is a fixed pattern of tones and semitones.", "Start on the tonic and use each letter once.",
                   "Add the accidental each letter needs to fit the pattern."),
     ("major scales", "about major scales", "how a major scale is built", "the major scale"), "building a major scale"),
    (minor_scale, ("A natural minor scale has its own pattern of tones and semitones.", "Use each letter once, as in a major scale.",
                   "The flattened third is what you hear as minor."),
     ("minor scales", "about minor scales", "the natural minor scale", "how minor scales work"), "building a natural minor scale"),
    (triads, ("A triad is three notes, built on every other letter.", "The root, the third and the fifth.",
              "The quality comes from how many semitones each sits above the root."),
     ("triads", "about triads", "chords in music theory", "how chords are built"), "building a triad"),
    (sevenths, ("A seventh chord is a triad with one more letter stacked on top.",
                "Keep going up in letters: root, third, fifth, seventh.", "Which seventh it is depends on that top note's semitones."),
     ("seventh chords", "about seventh chords", "how seventh chords work", "chords with a seventh"), "building a seventh chord"),
    (signatures, ("A key signature is the sharps or flats a key always carries.", "Sharps and flats each arrive in a fixed order.",
                  "Count how many the key needs and take that many from the order."),
     ("key signatures", "about key signatures", "how key signatures work", "reading a key signature"), "working out a key signature"),
    (relatives, ("Two keys are relatives when they share a key signature.", "The relative minor starts on the major scale's sixth degree.",
                 "The notes are the same; where the music rests is what differs."),
     ("relative minors", "about relative keys", "relative major and minor", "how relative keys work"), "finding a relative minor"),
)


def lesson(problem, steps, rng):
    """One lesson: the steps, a worked example, and a different problem of the same kind to try."""
    question, worked = problem(rng)
    turn = question
    while turn == question:
        turn = problem(rng)[0]
    numbered = "\n".join(f"{i}. {step}" for i, step in enumerate(steps, 1))
    return f"{numbered}\n\nExample: {question} {worked}\n\nYour turn: {turn}"


def build(seed=7):
    """(train, valid) rows, the same for the same seed. Raises on a lesson with a note that does not come out."""
    rng, train, valid = random.Random(seed), [], []
    for problem, steps, topics, held in LESSONS:
        for i in range(TRAIN_EACH + VALID_EACH):
            text = lesson(problem, steps, rng)
            if wrong_notes(text):
                raise ValueError(f"{problem.__name__}: {wrong_notes(text)}")
            rows, topic = (train, topics[i % len(topics)]) if i < TRAIN_EACH else (valid, held)
            rows.append({"messages": tools_learn.skill_messages("music_theory", topic) + [{"role": "assistant", "content": text}]})
    rng.shuffle(train)
    return train, valid


def main():
    """Write both files."""
    os.makedirs(OUT, exist_ok=True)
    for name, rows in zip(("train", "valid"), build()):
        with open(os.path.join(OUT, f"{name}.jsonl"), "w", encoding="utf-8") as f:
            f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
        print(f"{len(rows)} {name} rows in {OUT}")


if __name__ == "__main__":
    main()
