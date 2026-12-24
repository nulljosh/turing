#!/usr/bin/env -S uv run --quiet --script
# /// script
# dependencies = ["numpy"]
# ///
"""The trailer's music and her voice on top of it: our own piece in D, 120 to the minute, cut to film.js's shots. Every
sound is made here from sums of sines and noise, so nothing is borrowed. Her lines are voice/*.mp3, said by her own voice.

Run: trailer/film/score.py out.m4a"""
import os
import subprocess
import sys
import tempfile
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RATE, BEAT, BEATS, TAU = 48000, .5, 130, 2 * np.pi
N = int((BEATS * BEAT + 1.5) * RATE)
rng = np.random.default_rng(1936)
bus = {k: np.zeros((N, 2)) for k in ("drum", "bass", "pluck", "pad", "voice")}
CHORDS = (("D3", "F#3", "A3", "E4"), ("B2", "D3", "F#3", "A3"), ("G2", "B2", "D3", "F#3"), ("A2", "D3", "E3", "B3"))
NAMES = {"C": 0, "C#": 1, "D": 2, "D#": 3, "E": 4, "F": 5, "F#": 6, "G": 7, "G#": 8, "A": 9, "A#": 10, "B": 11}
VOICE = (("a", 12.4), ("b", 20.6), ("c", 60.4), ("d", 118.3))  # which line, and the beat it starts on


def hz(note, up=0):
    """The pitch of a note, up some octaves."""
    return 440 * 2 ** ((12 * (int(note[-1]) + 1 + up) + NAMES[note[:-1]] - 69) / 12)


def put(where, beat, s, vol=1.0, pan=0.0):
    """Lay a sound in, eased at both ends so nothing clicks."""
    edge = min(96, len(s) // 4)
    s = s.copy()
    s[:edge] *= np.linspace(0, 1, edge)
    s[-edge:] *= np.linspace(1, 0, edge)
    i = int(beat * BEAT * RATE)
    s = s[:N - i]
    a = (pan + 1) * np.pi / 4
    bus[where][i:i + len(s)] += np.stack([s * np.cos(a), s * np.sin(a)], 1) * 1.414 * vol


def secs(n):
    """A clock n seconds long."""
    return np.arange(int(n * RATE)) / RATE


def kick(beat, vol=.8):
    """A round, low thump."""
    t = secs(.32)
    put("drum", beat, np.sin(TAU * (48 * t + 9 * (1 - np.exp(-t * 28)))) * np.exp(-t * 11), vol)


def clap(beat, vol=.3):
    """Three quick bursts of noise, like hands."""
    t = secs(.2)
    n = np.diff(rng.standard_normal(len(t) + 1))
    put("drum", beat, n * (np.exp(-t * 32) + .6 * np.exp(-np.abs(t - .012) * 300) + .5 * np.exp(-np.abs(t - .024) * 300)), vol * .4, .1)


def hat(beat, vol=.1):
    """A tick."""
    t = secs(.05)
    put("drum", beat, np.diff(np.diff(rng.standard_normal(len(t) + 2))) * np.exp(-t * 90), vol * .5, -.25)


def pluck(beat, note, vol=.2, pan=0.0, up=0):
    """A struck bar: the note and two high partials that go at once."""
    f, t = hz(note, up), secs(.9)
    put("pluck", beat, np.sin(TAU * f * t) * np.exp(-t * 6) + .3 * np.sin(TAU * 3.93 * f * t) * np.exp(-t * 18) + .1 * np.sin(TAU * 9.2 * f * t) * np.exp(-t * 44), vol, pan)


def bass(beat, note, beats, vol=.34):
    """A warm low note."""
    f, t = hz(note), secs(beats * BEAT)
    f = f / 2 if f > 90 else f
    put("bass", beat, (np.sin(TAU * f * t) + .35 * np.sin(TAU * 2 * f * t) + .12 * np.sin(TAU * 3 * f * t)) * np.exp(-t * 1.6), vol)


def pad(beat, chord, beats, vol=.05):
    """A held chord that swells in and out."""
    t = secs(beats * BEAT + .6)
    e = np.minimum(1, t / .5) * np.minimum(1, (t[-1] - t) / .6)
    for k, note in enumerate(chord):
        f = hz(note, 1)
        for d in (-.8, .8):
            put("pad", beat, (np.sin(TAU * (f + d) * t) + .3 * np.sin(TAU * 2 * (f + d) * t)) * e, vol, (k - 1.5) * .35 + d * .2)


def rise(beat, beats, vol=.12):
    """Noise that opens up into the next part."""
    t = secs(beats * BEAT)
    n = rng.standard_normal(len(t))
    n = n - np.convolve(n, np.ones(24) / 24, "same")
    put("drum", beat, n * (t / t[-1]) ** 3, vol)


def compose():
    """The piece, part by part."""
    line = (0, 2, 3, 1, 2, 3, 0, 2)  # which chord note each half beat plucks
    for b in range(0, 8):  # the art flashes past
        kick(b, .5 + b * .04)
        for h in (0, .5):
            pluck(b + h, CHORDS[(b // 4) % 4][line[int(b * 2 + h * 2) % 8]], .22 + b * .012, (b % 3 - 1) * .4, 1)
    rise(4, 4)
    for bar in range(2, 30):
        b, chord, quiet = bar * 4, CHORDS[bar % 4], bar in (3, 4, 29)
        pad(b, chord, 4, .045 if quiet else .055)
        bass(b, chord[0], 1.5)
        if not quiet:
            bass(b + 1.5, chord[0], .5, .26)
            bass(b + 2.5, chord[1], 1.5, .28)
        for q in range(4):
            if not quiet or q == 0:
                kick(b + q, .72 if q % 2 == 0 else .5)
            if q % 2 and not quiet:
                clap(b + q)
            if not quiet:
                hat(b + q + .5, .12)
                hat(b + q + .75, .05)
        if bar not in (3, 29):
            for h in range(8):
                if not quiet or h % 2 == 0:
                    pluck(b + h / 2, chord[line[h]], .13 if quiet else .19, (-1) ** h * .45, 1 + (h == 5))
    rise(73, 3, .1)
    for h in range(6):  # one hit for each language
        pluck(76 + h * 2, ("D4", "F#4", "A4", "B4", "A4", "D5")[h], .34, 0, 1)
    rise(85, 3, .1)
    for h in range(7):  # and one for each program she built
        pluck(92 + h * 2, ("D4", "E4", "F#4", "A4", "B4", "D5", "F#5")[h], .34, 0, 1)
    rise(114, 4, .1)
    for b, note in ((120, "A3"), (121, "D4"), (122, "E4"), (123, "F#4")):
        pluck(b, note, .26, 0, 1)
    rise(122, 3, .13)
    kick(125, 1)
    clap(125, .4)
    pad(125, ("D3", "A3", "D4", "F#4"), 6, .075)
    bass(125, "D3", 5, .5)
    for k, note in enumerate(("D4", "F#4", "A4", "D5", "F#5", "A5")):
        pluck(125 + k * .25, note, .26, (k - 2.5) * .25, 1)


def voices():
    """Lay her lines in and return how much the music steps back for each moment."""
    duck = np.ones(N)
    for name, beat in VOICE:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "voice", name + ".mp3"), "-f", "f32le", "-ac", "1", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
        s = np.frombuffer(raw, np.float32).astype(float)
        s = s / np.sqrt(np.mean(s[np.abs(s) > .02] ** 2)) * .16
        put("voice", beat, s)
        a, b = int(beat * BEAT * RATE), int(beat * BEAT * RATE) + len(s)
        ramp = int(.18 * RATE)
        duck[max(0, a - ramp):a] = np.minimum(duck[max(0, a - ramp):a], np.linspace(1, .38, a - max(0, a - ramp)))
        duck[a:b] = .38
        duck[b:b + ramp * 2] = np.minimum(duck[b:b + ramp * 2], np.linspace(.38, 1, len(duck[b:b + ramp * 2])))
    return duck


def room(x, wet):
    """A small hall."""
    t = secs(1.3)
    out = x.copy()
    for c in (0, 1):
        ir = rng.standard_normal(len(t)) * np.exp(-t * 5)
        ir /= np.sqrt(np.sum(ir ** 2))
        size = 1 << int(np.ceil(np.log2(N + len(ir))))
        out[:, c] += np.fft.irfft(np.fft.rfft(x[:, c], size) * np.fft.rfft(ir, size), size)[:N] * wet
    return out


def main():
    """Write the mix."""
    compose()
    duck = voices()[:, None]
    music = bus["drum"] + bus["bass"] + room(bus["pluck"], .3) + room(bus["pad"], .4)
    mix = np.tanh((music * duck * .62 + room(bus["voice"], .05) * 1.9) * 1.05)
    tail = np.ones(N)
    tail[-int(2 * RATE):] = np.cos(np.linspace(0, np.pi / 2, int(2 * RATE))) ** 2
    mix = mix * tail[:, None] / np.abs(mix).max() * .9
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "mix.wav")
        with wave.open(path, "wb") as w:
            w.setnchannels(2)
            w.setsampwidth(2)
            w.setframerate(RATE)
            w.writeframes((mix * 32767).astype("<i2").tobytes())
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", "loudnorm=I=-15:TP=-1.5:LRA=9", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", sys.argv[1]], check=True)
    print("wrote", sys.argv[1], round(N / RATE, 1), "seconds")


if __name__ == "__main__":
    main()
