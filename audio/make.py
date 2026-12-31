"""The hunter's own sounds and the two chase tracks, made from nothing but noise and waves (no samples: they are ours).
The way of the newer survival horror games (Capcom's talks on Resident Evil 7): sounds of things instead of tunes, much silence, steps that follow the movement.

python audio/make.py [NAME ...]      writes audio/NAME.ogg and prints length, loudness, peak and how well a loop closes
"""
import os
import re
import subprocess
import sys

import numpy as np
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

SR = 44100
HERE = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(13)
PI = np.pi


def t_(s):
    return np.arange(int(s * SR)) / SR


def noise(s):
    return rng.standard_normal(int(s * SR))


def band(x, lo=None, hi=None, order=2):
    kind, f = ("band", [lo, hi]) if lo and hi else ("high", lo) if lo else ("low", hi)
    return sosfilt(butter(order, f, kind, fs=SR, output="sos"), x)


def wander(s, rate, seed=0):
    """A smooth random line, about -1 to 1, that changes `rate` times a second."""
    n = max(4, int(s * rate) + 3)
    k = np.random.default_rng(seed).uniform(-1, 1, n)
    x = np.linspace(0, n - 1.001, int(s * SR))
    i, f = x.astype(int), x % 1
    f = f * f * (3 - 2 * f)
    return k[i] * (1 - f) + k[np.minimum(i + 1, n - 1)] * f


def env(s, *points):
    """Straight lines through (second, level)."""
    return np.interp(t_(s), *zip(*points))


def saw(f):
    """Bandlimited enough: a sum of partials below 9 kHz. f: Hz at every sample."""
    ph, out = 2 * PI * np.cumsum(f) / SR, 0
    for k in range(1, int(min(60, 9000 / f.max())) + 1):
        out = out + np.sin(k * ph) / k
    return out


def drive(x, k):
    return np.tanh(k * x / (np.abs(x).max() + 1e-9))


def put(track, x, at, gain=1.0, wrap=True):
    """Adds x to the track from second `at`; past the end it runs on from the start, so that a loop closes."""
    i = int(at * SR)
    n = len(track)
    if not wrap:
        x = x[:n - i]
    np.add.at(track, (i + np.arange(len(x))) % n, x * gain)


def room(x, s=1.2, wet=.3, dark=3500, seed=1):
    r = np.random.default_rng(seed)
    ir = r.standard_normal(int(s * SR)) * np.exp(-6 * t_(s) / s)
    ir = band(ir, 120, dark)
    ir /= np.sqrt((ir ** 2).sum())
    return x * (1 - wet) + fftconvolve(x, ir)[:len(x)] * wet


def loop_room(x, s, wet, dark, seed):
    """The same, for a loop: its tail runs on into the start."""
    return room(np.concatenate([x, x]), s, wet, dark, seed)[len(x):]


def thud(low=42, s=.9, snap=1.0):
    """Something heavy meets old floorboards."""
    t = t_(s)
    f = low + 95 * np.exp(-t / .022)
    body = np.sin(2 * PI * np.cumsum(f) / SR) * np.exp(-t / .16)
    boom = band(noise(s), 30, 110) * np.exp(-t / .22) * 2.2
    slap = band(noise(s), 180, 1400) * np.exp(-t / .028) * .9 * snap
    wood = sum(np.sin(2 * PI * q * t + i) * np.exp(-t / d) for i, (q, d) in enumerate(((173, .07), (291, .05), (467, .035), (742, .02)))) * .3 * snap
    return drive(body * 1.3 + boom + slap + wood, 2.2)


def crack(s=.12):
    t = t_(s)
    return band(noise(s), 1500, 7000) * np.exp(-t / .006) + band(noise(s), 500, 2500) * np.exp(-t / .018) * .6


def throat(f0, open_, breath, rough, s, seed=3):
    """A voice: buzz and breath through the mouth's own tones. open_ 0..1 moves them; rough: how torn it is."""
    f = f0 * (1 + .035 * wander(s, 28, seed) + .02 * wander(s, 7, seed + 1))
    src = saw(f)
    src = src * (1 - rough * .75 * (.5 + .5 * np.sin(2 * PI * np.cumsum(f / 2 + 4 * wander(s, 9, seed + 2)) / SR)))      # every other beat weaker: it tears
    src = src + breath * band(noise(s), 400, 8000) * 1.6
    out = 0
    for lo, hi, w, g in ((430, 900, .22, 1), (1050, 1650, .16, .8), (2500, 3000, .12, .55), (3600, 4100, .1, .35)):
        a, b = (band(src, q * (1 - w), q * (1 + w)) for q in (lo, hi))
        out = out + g * (a * (1 - open_) + b * open_)
    return drive(out, 1 + 5 * rough)


# --- one-shots, mono: they hang on the hunter in the house ---

def hunter_slam():
    """One hand comes down: the blow, knuckles, a board that gives."""
    s = 1.1
    x = np.zeros(int(s * SR))
    put(x, thud(40, .95), 0, 1, False)
    put(x, crack(), .001, .5, False)
    for i in range(4):
        put(x, crack(.05), .012 + .017 * i + .006 * rng.random(), .22, False)       # the fingers, one after another
    t = t_(.5)
    board = saw(82 + 30 * wander(.5, 9, 5)) * np.exp(-t / .13) * (1 + np.sin(2 * PI * 31 * t))
    put(x, band(board, 250, 1500), .06, .2, False)
    return room(x, .8, .16, 1800)


def hunter_breath():
    """In and out through a dry throat, for a loop (asleep, listening)."""
    s = 4.8
    x = np.zeros(int(s * SR))
    for at, d, lo, hi, g in ((.15, 1.7, 700, 2600, .75), (2.25, 2.1, 300, 1500, 1)):
        t = t_(d)
        e = np.sin(PI * (t / d) ** .7) ** 1.6
        rattle = .45 + .55 * np.clip(np.sin(2 * PI * np.cumsum(19 + 7 * wander(d, 3, int(lo))) / SR) + .4 * wander(d, 40, 8), 0, 1)
        put(x, band(noise(d), lo, hi) * e * rattle, at, g)
        f = 58 + 9 * wander(d, 4, 9)
        put(x, throat(f, np.full(len(t), .1), .1, .9, d, 11) * e, at, .5 if lo > 500 else .85)
    return x


def hunter_scream():
    """It has heard you. A torn shriek over a growl."""
    s = 2.4
    f = env(s, (0, 170), (.1, 430), (.35, 690), (.9, 640), (1.5, 470), (2.0, 240), (s, 120)) * (1 + .05 * np.sin(2 * PI * 7.5 * t_(s)))
    e = env(s, (0, 0), (.05, .8), (.3, 1), (1.3, .9), (1.9, .4), (s, 0))
    o = env(s, (0, .1), (.3, 1), (1.4, .8), (s, 0))
    a = throat(f, o, .55, .85, s, 21) + .7 * throat(f * 1.063, o, .4, .9, s, 31) + .55 * throat(f * .497, o, .3, 1, s, 41)
    g = throat(env(s, (0, 74), (.4, 92), (s, 52)), o * .3, .35, 1, s, 51) * env(s, (0, .6), (.4, 1), (1.6, .9), (s, 0))
    return room(drive(a * e + 1.7 * g + .5 * band(noise(s), 900, 4500) * e * o, 2.0), 1.6, .24, 3400)


def hunter_growl():
    """Low, near, before it moves: for listening and tearing at a door."""
    s = 1.8
    o = env(s, (0, 0), (.7, .45), (s, .05))
    x = throat(env(s, (0, 48), (.5, 71), (1.2, 63), (s, 44)), o, .3, 1, s, 61) + .6 * throat(env(s, (0, 97), (.6, 128), (s, 88)), o, .4, 1, s, 71)
    return room(x * env(s, (0, 0), (.18, .8), (.8, 1), (s, 0)), .9, .14, 2500)


def hunter_catch():
    """It has you: a blow, a shriek in your face, metal strings, and then nothing."""
    s = 2.8
    t = t_(s)
    x = np.zeros(len(t))
    put(x, thud(34, 1.2, 1.4), 0, 1.3, False)
    put(x, crack(), 0, .9, False)
    put(x, thud(38, 1.0), .19, .8, False)
    put(x, hunter_scream()[int(.12 * SR):], .02, .75, False)
    cluster = sum(saw(np.full(len(t), q) * (1 - .06 * t / s) * (1 + .004 * np.sin(2 * PI * (5 + i) * t))) for i, q in enumerate((622, 659, 698, 740, 1397)))
    put(x, band(cluster, 500, 7000) * env(s, (0, 0), (.02, 1), (.9, .6), (1.5, .0), (s, 0)), 0, .13, False)
    return room(drive(x, 1.6), 1.8, .2, 3000) * env(s, (0, 1), (2.2, .8), (s, 0))


# --- music, stereo loops ---

# No tune and no synthesizer lead: the music is made of things of the house, struck, bowed and dragged, and then put
# through a worn tape. What it is made of tells you who is there, not a melody.

def seam(x, s, tail):
    """x is s + tail seconds long: its tail is laid over its start, so that it goes round without a step."""
    n, k = int(s * SR), int(tail * SR)
    f = np.sqrt(np.linspace(0, 1, k))
    out = x[..., :n].copy()
    out[..., :k] = out[..., :k] * f + x[..., n:n + k] * f[::-1]
    return out


def wire(f0, s, hard=1.0, seed=0, stiff=.0009):
    """A thick piano string hit with something that is not a hammer: stiff, so its tones do not fit each other."""
    r, t, out = np.random.default_rng(seed), t_(s), 0
    for two in (1, 1.004 + .004 * r.random()):
        for k in range(1, 40):
            f = f0 * two * k * np.sqrt(1 + stiff * k * k)
            if f > 7000:
                break
            out = out + np.sin(2 * PI * f * t + r.uniform(0, 6)) * abs(np.sin(PI * k * .13)) / k ** (1.15 - .35 * hard) * np.exp(-t * (.9 + .11 * k))
    out = out * np.minimum(1, t / .0015)
    return drive(out + band(noise(s), 300, 3500) * np.exp(-t / .012) * 1.5 * hard, 1.6 + hard)


def iron(f0, s, seed=0, bowed=True):
    """A gate, a pipe, a bed frame: bowed or dragged it groans, struck it rings."""
    r, t, out = np.random.default_rng(seed), t_(s), 0
    grip = band(np.abs(noise(s)), None, 22) if bowed else 0
    if bowed:
        grip = np.clip(grip / np.abs(grip).max(), 0, 1) ** 2
    for i, q in enumerate((1, 1.483, 2.09, 2.756, 3.61, 4.87, 6.23, 8.1)):
        f = f0 * q * (1 + r.uniform(-.02, .02))
        if bowed:                                          # stick and slip: the pitch hangs, then gives
            bend = 1 + .03 * wander(s, 1.3, seed * 5 + i) + .008 * wander(s, 17, seed * 9 + i)
            out = out + np.sin(2 * PI * np.cumsum(f * bend) / SR + 2 * wander(s, 45, seed + i)) * (.25 + grip) * (.5 + .5 * wander(s, 2.2, seed * 3 + i)) / (1 + .35 * i)
        else:
            out = out + np.sin(2 * PI * f * t + i) * np.exp(-t * (1.6 + 1.3 * i)) / (1 + .2 * i)
    return drive(out, 2.6 if bowed else 1.8)


def voices(s, seed):
    """People behind a wall who do not sing: breath through many mouths."""
    out = 0
    for i in range(6):
        m = 420 + 260 * wander(s, .7, seed + i)
        x = band(noise(s), 200, 3000) * (.5 + .5 * wander(s, 3.1, seed * 7 + i))
        c = np.cos(2 * PI * np.cumsum(m) / SR)
        out = out + band(x * c, 180, 1500, 3)
    return out / np.abs(out).max()


def tape(x, hiss=.002, seed=77, soft=1.7):
    """Too many years on tape: it drags a little, its peaks are soft, the top is gone. The drag closes with the loop."""
    n = x.shape[1]
    t = np.arange(n) / n
    drag = 26 * np.sin(2 * PI * round(n / SR * .55) * t) + 7 * np.sin(2 * PI * round(n / SR * 6.3) * t + 1)
    at = np.arange(n) + drag
    i = np.floor(at).astype(int)
    f = at - i
    out = np.stack([c[i % n] * (1 - f) + c[(i + 1) % n] * f for c in x])
    out = np.tanh(soft * out / np.abs(out).max()) / 1.2
    lp = butter(2, 9000, "low", fs=SR, output="sos")
    k = SR // 2
    out = np.stack([sosfilt(lp, np.concatenate([c[-k:], c]))[k:] for c in out])
    r = np.random.default_rng(seed)
    return out + band(r.standard_normal((2, n)), 1500, 8000) * hiss


def pan(track, x, at, gain, side):
    """side: 0 left, 1 right. The far ear hears it a moment later."""
    put(track[0], x, at + .0006 * side, gain * np.cos(side * PI / 2))
    put(track[1], x, at + .0006 * (1 - side), gain * np.sin(side * PI / 2))


def music_stalk():
    """It is near and does not know. Nearly nothing: air, a wire touched far below, iron that gives, and gaps in which you listen."""
    s, tail = 36.0, 4.0
    L = s + tail
    air = np.stack([band(noise(L), 60, 260) * (.55 + .45 * wander(L, .3, 50 + c)) + .25 * band(noise(L), 500, 1300) * (.4 + .4 * wander(L, .45, 60 + c)) for c in (0, 1)])
    x = seam(air / np.abs(air).max(), s, tail) * .16
    for at, f, g, side in ((0, 32.7, .95, .5), (6.2, 34.6, .5, .3), (13.1, 32.7, .85, .6), (20.6, 30.9, .6, .7), (21.1, 32.7, .45, .4), (29.3, 34.6, .9, .5)):
        pan(x, wire(f, 6.0, .25, int(at)), at, g * .8, side)
    for at, f, d, g, side in ((3.4, 141, 4.5, .34, .15), (16.0, 97, 5.5, .42, .85), (25.4, 188, 3.4, .26, .3), (31.5, 118, 4.0, .36, .7)):
        pan(x, iron(f, d, int(f)) * np.sin(PI * t_(d) / d) ** 1.5, at, g, side)
    for at, d, side in ((9.4, 3.2, .1), (23.0, 2.6, .92)):  # was that behind you?
        pan(x, voices(d, int(at)) * np.sin(PI * t_(d) / d) ** 2, at, .5, side)
    for at, q, d, side in ((1.5, ("A5", "Bb5"), 6, .2), (17.5, ("G#5", "A5", "Eb6"), 7, .8), (29.8, ("B5", "C6"), 5, .15)):
        for i, n in enumerate(q):
            v = bows([(n, d)], 1, 3, 300 + int(at) + i, 2, .3, 12)
            pan(x, v * np.sin(PI * np.minimum(1, t_(len(v) / SR + .01)[:len(v)] / d)) ** 2, at, .5, side)
    for at, side in ((11.8, .8), (12.05, .82), (34.2, .1)):
        pan(x, crack(.2), at, .22, side)
    return tape(np.stack([loop_room(c, 3.2, .42, 2400, 5 + i) for i, c in enumerate(x)]), .0012)


def music_chase():
    """Run. The house beaten like a drum in sevens, so that your feet never fit; wires torn, iron dragged, the thing's own throat under it."""
    e = 60 / 150 / 2                                       # an eighth: 7 of them to a bar
    bars = 20
    s = bars * 7 * e
    x = np.zeros((2, int(s * SR)))
    doors = [thud(36 + 3 * i, .9, 1.6 + .3 * i) for i in range(3)]
    low = [wire(f, .7, 1, 90 + i, .0016) * np.exp(-t_(.7) / .11) for i, f in enumerate((32.7, 34.6, 30.9, 36.7))]
    r = np.random.default_rng(4)
    for bar in range(bars):
        part = bar % 10                                    # ten bars, twice: it grows, breaks off, comes back
        gap = part == 7
        for q in range(7):
            at = (bar * 7 + q + r.uniform(-.03, .03) * (q > 0)) * e
            heavy = q in (0, 3, 5)
            if gap and q > 0:
                continue                                   # one blow and then nothing for a whole bar
            pan(x, low[[0, 0, 1, 0, 2, 0, 0, 0, 1, 3][part]], at, (.7 if heavy else .3), .35 + .3 * (q % 2))
            if heavy:
                pan(x, doors[(q + bar) % 3], at, 1.9 if q == 0 else 1.25, .5 + .16 * np.sin(q * 3 + bar))
            elif part >= 4 and r.random() < .7:
                pan(x, crack(.15), at, .5, r.random())
        if part in (2, 5, 9):
            pan(x, iron(210 + 37 * part, 2.2, part, False), (bar * 7 + 5) * e, .42, .15 + .1 * part)
    saw_ = {q: bows([(q, 1)], e * .8, 5, 400 + i, .012, 0) for i, q in enumerate(("D2", "D3", "Eb3", "C#3", "F3", "Eb2", "C#2", "A2"))}
    for bar in range(bars):                                # basses and cellos dig into the string on every eighth
        part = bar % 10
        turn_ = ("D3", "D3", "Eb3", "D3", "D3", "C#3", "D3") if part % 4 < 2 else ("D3", "F3", "Eb3", "D3", "Eb3", "C#3", "A2")
        for q in range(7):
            if part == 7:
                continue
            g = 1.5 if q in (0, 3, 5) else .85
            pan(x, drive(saw_[turn_[q]], 1.6), (bar * 7 + q) * e, g * .42, .7)
            pan(x, drive(saw_["D2" if part < 5 else "C#2" if part < 6 else "Eb2"], 1.6), (bar * 7 + q) * e, g * .4, .4)
    for q, g, side in (("D2", .75, .4), ("A2", .4, .65), ("Eb3", .34, .3)):
        v = bows([(q, s + 1)], 1, 6, 440 + int(100 * side), .3, .5, 9.7)[:len(x[0]) + SR]
        for c, k in ((0, 1 - side), (1, side)):
            x[c] += seam(v[:len(x[0]) + SR], s, 1.0)[:len(x[0])] * g * k * 1.4
    for bar, notes in ((4, ("D5", "Eb5", "A5")), (14, ("E5", "F5", "B5"))):      # and the violins climb into the silence
        d = 3 * 7 * e
        for i, q in enumerate(notes):
            v = bows([(q, 1), (q[:-1] + str(int(q[-1]) + 1), .02)], d, 4, 420 + bar + i, d * .9, .6, 13)[:int(d * SR)]
            rise = np.interp(np.arange(len(v)) * 2 ** np.linspace(0, .12, len(v)), np.arange(len(v)), v)
            pan(x, rise * env(d, (0, 0), (d * .97, 1), (d, 0))[:len(rise)] ** 1.5, bar * 7 * e, 1.0, .2 + .3 * i)
    for at, f, d, g, side in ((1, 233, 5, .5, .1), (15, 311, 6, .55, .9), (30, 277, 5, .6, .2), (40, 415, 8.5, .75, .7),
                              (71, 262, 5, .55, .9), (86, 349, 6, .6, .15), (101, 294, 5, .65, .8), (111, 466, 8.5, .8, .3)):
        n = d * 7 * e / 4                                  # iron dragged over stone, each time higher
        pan(x, iron(f, n, int(f)) * env(n, (0, 0), (n * .7, 1), (n, 0)), at * e, g, side)
    for bar in (0, 5, 8, 10, 15, 18):                      # its throat, slowed until it is a part of the building
        g = hunter_growl()
        slow = np.interp(np.arange(0, len(g), .55), np.arange(len(g)), g)
        pan(x, slow / np.abs(slow).max(), bar * 7 * e, .5, .5)
    for bar in (7, 17):                                    # in the silence: one breath drawn in, close
        d = 6 * e
        pan(x, voices(d, bar) * env(d, (0, 0), (d * .92, 1), (d, 0)) ** 2, (bar * 7 + 1) * e, .8, .5)
    x = np.stack([loop_room(c, .9, .16, 3800, 9 + i) for i, c in enumerate(x)])
    for bar in (7, 17):                                    # nothing hangs over into the silence
        i, k = int((bar * 7 + 1.2) * e * SR), int(4.6 * e * SR)
        x[:, i:i + k] *= .12 + .88 * np.interp(np.arange(k), (0, .05 * k, .55 * k, k), (1, 0, 0, 1))
    return tape(x, .001, soft=1.15)


# --- the house's own music: a small string orchestra, a felt piano, and nobody else ---
# One theme (A, B flat, A, G, E ...) over a bass that sinks by half-tones from D to A. The lobby plays it whole, very
# slowly; the day remembers it; the night has no tune at all.

def hz(note):
    """D4, Bb3, C#5 ..."""
    name, octave = note[:-1], int(note[-1])
    return 440 * 2 ** (("C C# D Eb E F F# G G# A Bb B".split().index(name) + 12 * octave - 57) / 12)


def table(partials):
    k = np.arange(1, len(partials) + 1)[:, None]
    return (np.asarray(partials)[:, None] * np.sin(2 * PI * k * np.arange(4097) / 4096)).sum(0)


def tone(f, wave):
    ph = (np.cumsum(f) / SR % 1) * 4096
    i = ph.astype(int)
    return wave[i] * (1 - ph + i) + wave[i + 1] * (ph - i)


def body(x):
    """The wood of a violin or cello: a few tones of its own, and the top falls away."""
    out = band(x, None, 1500) * .55
    for f, w, g in ((275, .2, .8), (460, .2, .9), (700, .22, .5), (1150, .25, .4), (2300, .35, .22)):
        out = out + band(x, f * (1 - w), f * (1 + w)) * g
    return out


def bows(line, beat, players=5, seed=0, soft=.25, vib=1.0, tremolo=0):
    """One part of the strings. line: (note or None, beats). Nobody stops between two notes: the players turn their bows and
    slide to the next note one after another, so the part as a whole never falls."""
    notes = []
    for q, b in line:
        if notes and q and notes[-1][0] == q:              # held on, not played again
            notes[-1][1] += b
        else:
            notes.append([q, b])
    total = sum(b for _, b in notes) * beat + 1.2
    n = int(total * SR)
    t, out, r = np.arange(n) / SR, np.zeros(n), np.random.default_rng(seed + 5000)
    first = next(hz(q) for q, _ in notes if q)
    top = int(min(48, 8000 / max(hz(q) for q, _ in notes if q)))
    wave = table([1 / k ** 1.12 for k in range(1, top + 1)])
    smooth = butter(1, 1 / max(.12, soft), "low", fs=SR, output="sos")
    for i in range(players):
        pitch, level, at, last = np.zeros(n), np.zeros(n), 0.0, first
        for m, (q, b) in enumerate(notes):
            late = ((i + r.uniform(.2, .8)) / players - .5) * min(2.4, b * beat * .5) if players > 1 and m else 0
            i0 = max(0, int((at + late) * SR))
            if q:
                g = np.minimum(1, np.arange(n - i0) / SR / (.11 if players == 1 else .05))
                pitch[i0:] = last * (hz(q) / last) ** (g * g * (3 - 2 * g))
                level[i0:] = 1
                if players > 1 and m:
                    level[max(0, i0 - int(.12 * SR)):i0 + int(.12 * SR)] = 0
                last = hz(q)
            else:
                pitch[i0:], level[i0:] = last, 0
            at += b * beat
        pitch[pitch == 0] = first
        level[int(at * SR):] = 0
        level = np.clip(sosfiltfilt(smooth, level), 0, None) * (1 + .16 * wander(total, .5, seed * 13 + i)[:n])
        k = seed * 31 + i
        f = pitch * (1 + (.0022 if players > 1 else 0) * wander(total, .6, k)[:n] + .0008 * wander(total, 9, k + 7)[:n])
        f = f * (1 + .0045 * vib * np.sin(2 * PI * (5.1 + .25 * i) * t + i * 2) * (.5 + .5 * wander(total, .8, k + 3)[:n]))
        v = tone(f, wave) * (1 + .08 * wander(total, 5, k + 5)[:n])
        if tremolo:
            v = v * (.35 + .65 * np.abs(np.sin(PI * (tremolo + .4 * i) * t + i)))
        out += (v + band(np.random.default_rng(k + 900).standard_normal(n), 1800, 6000) * .05) * level
    return body(out) / players


def felt(note, s=4.5, hard=.3, seed=0):
    """An upright piano with felt before the strings; it was last tuned long ago."""
    f0, t, out = hz(note), t_(s), 0
    f0 = f0 * (1 + .0025 * np.sin(f0))
    for two in (1, 1.0011, .9993):
        for k in range(1, 18):
            f = f0 * two * k * np.sqrt(1 + .0004 * k * k)
            if f < 6000:
                out = out + np.sin(2 * PI * f * t) * np.exp(-(k - 1) * (.62 - .35 * hard)) * np.exp(-t * (.5 + f / 900))
    knock = band(np.random.default_rng(seed).standard_normal(len(t)), 90, 700) * np.exp(-t / .02) * .25
    return (out / 3 + knock) * np.minimum(1, t / .004) * np.minimum(1, (s - t) / .3)


def hall(x, wet=.4, s=3.6, dark=3200):
    return np.stack([loop_room(c, s, wet, dark, 21 + i) for i, c in enumerate(x)])


def music_lobby():
    """Where players wait for each other: a room with a fire in it. It may run for ten minutes, under people talking: no beat,
    nothing sharp, nothing that asks to be listened to. One piano, very slow, on strings that never stop."""
    x = np.zeros((2, 112 * SR))
    chords = [("D2", "A3", "E4", "F4"), ("Bb1", "F3", "A3", "D4"), ("F2", "A3", "C4", "E4"), ("C2", "G3", "A3", "E4"),
              ("G1", "Bb3", "D4", "F4"), ("D2", "A3", "D4", "F4"), ("Eb2", "G3", "Bb3", "D4"), ("A1", "G3", "A3", "D4")]
    for k in range(4):
        pan(x, bows([(c[k], 14) for c in chords + chords[:1]], 1, 6, 60 + k, 3, .45)[:115 * SR] * env(115, (0, 0), (3, 1), (112, 1), (115, 0)), 0, (.5, .36, .3, .22)[k], (.6, .35, .55, .3)[k])
    theme = ((2, "A4"), (4.6, "Bb4"), (6.3, "A4"), (8.1, "G4"), (10.4, "E4"), (16, "F4"), (18.8, "A4"), (21.4, "D5"),
             (30, "C5"), (32.4, "A4"), (34.7, "G4"), (37.6, "E4"), (45, "G4"), (47.5, "A4"),
             (58, "Bb4"), (60.5, "D5"), (62.4, "C5"), (65, "Bb4"), (72, "A4"), (74.8, "F4"), (77.5, "D4"),
             (86, "Eb4"), (88.4, "G4"), (91, "Bb4"), (100, "A4"), (103, "G4"), (106, "E4"))
    for i, (at, q) in enumerate(theme):
        pan(x, felt(q, 7, .13, i), at, .42, .42)
    for i, (at, q) in enumerate(((0.3, "D2"), (14.4, "Bb1"), (28.3, "F2"), (42.5, "C2"), (56.4, "G1"), (70.3, "D2"), (84.5, "Eb2"), (98.4, "A1"))):
        pan(x, felt(q, 9, .1, 40 + i), at, .4, .5)
    return tape(hall(x, .55, 4.5, 2400), .0007, soft=.7)


def music_day():
    """Daylight behind curtains: nobody hunts you, nobody says why. Slow chords, a piano that forgets the end of the theme."""
    beat = 1.0
    x = np.zeros((2, 64 * SR))
    chords = [("D2", "A3", "E4", "F4"), ("Bb1", "F3", "A3", "D4"), ("G1", "Bb3", "D4", "E4"), ("A1", "E3", "A3", "D4"),
              ("D2", "F3", "A3", "D4"), ("C2", "E3", "A3", "F4"), ("Eb2", "G3", "Bb3", "D4"), ("A1", "E3", "G3", "C#4")]
    for k in range(4):
        pan(x, bows([(c[k], 8) for c in chords], beat, 6, 100 + k, 2.4, .5), 0, (.42, .34, .3, .26)[k], (.7, .35, .55, .25)[k])
    keys = ((1, "A4"), (3, "Bb4"), (4, "A4"), (5.1, "G4"), (6.2, "E4"), (10, "F4"), (12.1, "A4"), (13.2, "D5"), (19, "D5"), (20.1, "C5"), (21.3, "Bb4"), (26, "A4"),
            (33, "A4"), (35, "Bb4"), (36, "A4"), (37.2, "G4"), (38.5, "F4"), (43, "C5"), (45.1, "A4"), (50, "Eb5"), (51.2, "D5"), (52.6, "Bb4"), (58.2, "E4"), (59.6, "G4"))
    for i, (at, q) in enumerate(keys):
        pan(x, felt(q, 5, .22, i), at, .5, .42)
        if i % 3 == 0:
            pan(x, felt(q[:-1] + str(int(q[-1]) - 2), 5, .2, i), at + .02, .4, .5)
    return tape(hall(x, .58, 5.5, 2600), .0009, soft=.7)


def music_night():
    """You walk the house in the dark. Hardly music: basses that do not end, a few violins so high and thin that you are not
    sure of them, long gaps for your own steps. No tune; twice a string of the piano, far below."""
    s = 96
    x = np.zeros((2, s * SR))
    for (notes, g, side, k) in (((("D2", 30), ("C#2", 18), ("D2", 28), ("Eb2", 20)), .8, .5, 200), ((("A2", 38), ("G#2", 22), ("A2", 36)), .3, .65, 201)):
        v = bows(notes + notes[:1], 1, 6, k, 5, .25)[:(s + 5) * SR]
        pan(x, v * env(s + 5, (0, 0), (5, 1), (s, 1), (s + 5, 0)) * (.72 + .28 * wander(s + 5, .12, k)), 0, g, side)
    for at, notes, d, g, side in ((9, ("A5", "Bb5"), 15, .17, .15), (36, ("E5", "F5", "B5"), 17, .19, .85), (66, ("Eb5", "D5", "A5"), 18, .2, .25)):
        for i, q in enumerate(notes):                      # they swell for ten seconds and are gone in two
            v = bows([(q, d)], 1, 4, 210 + at + i, 3, .35)
            pan(x, v * np.interp(np.arange(len(v)) / SR, (0, d * .78, d * .94, d + 1.2), (0, 1, .1, 0)) ** 1.5, at + 1.5 * i, g, side)
    for at, q, g in ((0, "D1", .5), (57, "Eb1", .55)):
        pan(x, felt(q, 10, .2, at), at, g, .45)
    for at, f, d, g, side in ((28, 131, 6, .1, .1), (86, 97, 7, .11, .9)):
        pan(x, iron(f, d, f) * np.sin(PI * t_(d) / d) ** 1.5, at, g, side)
    return tape(hall(x, .58, 5, 2200), .0008, soft=.8)


# --- the house and who walks in it: many short sounds in one file each (every upload counts), cut out again by the game ---

def grain(s, lo, hi, fall, rise=.001):
    t = t_(s)
    return band(noise(s), lo, hi) * np.minimum(1, t / rise) * np.exp(-t / fall)


def creak(s, a, b, seed, woods=((310, .1), (690, .12), (1240, .15), (2100, .18))):
    """Wood that sticks and slips: single knocks, `a` to `b` a second, through the board's own tones."""
    r, n = np.random.default_rng(seed), int(s * SR)
    x, at = np.zeros(n), 0.0
    while at < s:
        x[int(at * SR)] = r.uniform(.4, 1)
        rate = a + (b - a) * at / s
        at += (1 + r.normal(0, .16)) / max(12, rate * (1 + .35 * np.sin(9 * at + seed)))
    out = sum(band(x, f * (1 - w), f * (1 + w)) * (1.2 - .2 * i) for i, (f, w) in enumerate(woods))
    return out / np.abs(out).max()


def foot(kind, seed):
    """A shoe: the heel, a moment later the ball of the foot."""
    r, s = np.random.default_rng(seed), .48
    x, t = np.zeros(int(s * SR)), t_(.3)
    for at, g in ((.0, 1), (.085 + .02 * r.random(), .45 + .15 * r.random())):
        tune = r.uniform(.92, 1.08)
        if kind == "rug":
            put(x, grain(.3, 50, 330, .045, .004) * 1.6 + .12 * grain(.3, 900, 3000, .03, .01), at, g, False)
        elif kind == "stone":
            put(x, .9 * grain(.3, 1200, 5200, .007) + grain(.3, 280, 900, .022) + .5 * np.sin(2 * PI * 118 * tune * t) * np.exp(-t / .03), at, g, False)
        else:
            knock = sum(np.sin(2 * PI * f * tune * t + i) * np.exp(-t / d) for i, (f, d) in enumerate(((96, .05), (212, .035), (347, .022))))
            put(x, .8 * knock + .9 * grain(.3, 150, 900, .016) + .2 * grain(.3, 1500, 4500, .005), at, g, False)
    if kind == "stair":
        put(x, creak(.34, r.uniform(38, 60), r.uniform(60, 95), seed) * env(.34, (0, 0), (.05, 1), (.34, 0)), .06, .3, False)
    return room(x, .7 if kind == "stone" else .4, .22 if kind == "stone" else .1, 2600, seed) * env(s, (0, 1), (.4, 1), (s, 0))


def air(s, lo, hi, peak=.5, voice=0.0, seed=1):
    """One breath of a person: through the mouth, near."""
    t = t_(s)
    e = np.where(t < peak * s, (t / (peak * s)) ** 1.4, np.clip(1 - (t - peak * s) / ((1 - peak) * s), 0, 1) ** 1.7)
    x = band(noise(s), lo, hi) + .5 * band(noise(s), lo * 2.2, hi * 1.8) * (.6 + .4 * wander(s, 9, seed))
    return (x + voice * throat(210 + 40 * wander(s, 5, seed), np.full(len(t), .3), .5, .2, s, seed)) * e


def struck(f, s, seed=0, parts=((1, 1, 1), (2.76, .5, .5), (5.4, .25, .22), (8.9, .12, .1))):
    """Something small and hard that rings: brass, glass, a bell. parts: (times f, how loud, how long)."""
    t = t_(s)
    return sum(np.sin(2 * PI * f * q * t + seed + i) * g * np.exp(-t / (s * .28 * d)) for i, (q, g, d) in enumerate(parts)) * np.minimum(1, t / .0008)


def mix(s, *layers):
    x = np.zeros(int(s * SR))
    for at, y, g in layers:
        put(x, y, at, g, False)
    return x * np.interp(t_(s), (0, s - min(.08, s / 5), s), (1, 1, 0))


STEPS = {f"{kind}{i}": (lambda kind=kind, i=i: foot(kind, 300 + 10 * k + i)) for k, kind in enumerate(("wood", "rug", "stone", "stair")) for i in range(1, 5)}
HOUSE = {
    "doorOpen": lambda: room(mix(1.3, (0, grain(.1, 900, 4000, .006), .8), (.05, grain(.12, 200, 1400, .02), .8), (.1, creak(1.0, 34, 88, 5) * env(1.0, (0, 0), (.1, 1), (.5, .7), (1.0, 0)), .55)), .9, .2, 2600),
    "doorShut": lambda: room(mix(1.2, (0, creak(.34, 80, 46, 6) * env(.34, (0, 0), (.08, 1), (.34, .4)), .4), (.3, thud(70, .6, 1.3), 1), (.36, grain(.1, 900, 4200, .006), .7)), .9, .2, 2400),
    "wardrobeOpen": lambda: room(mix(1.0, (0, grain(.1, 500, 2600, .012), .5), (.03, creak(.75, 52, 120, 8, ((420, .1), (930, .12), (1720, .15))) * env(.75, (0, 0), (.08, 1), (.75, 0)), .6)), .4, .12, 3000),
    "wardrobeShut": lambda: room(mix(.8, (0, creak(.24, 110, 70, 9, ((420, .1), (930, .12), (1720, .15))), .3), (.2, thud(105, .4, .8), .8), (.25, grain(.08, 700, 3000, .01), .5)), .4, .12, 2400),
    "cloth": lambda: mix(.7, (0, band(noise(.6), 300, 2600) * env(.6, (0, 0), (.12, 1), (.25, .4), (.38, .8), (.6, 0)), 1)),
    "settle1": lambda: room(mix(2.6, (0, creak(1.6, 14, 30, 11, ((190, .1), (420, .1), (800, .12))) * env(1.6, (0, 0), (.3, 1), (1.6, 0)), .8), (1.5, thud(60, .5, .5), .25)), 1.6, .45, 1500),
    "settle2": lambda: room(mix(2.4, (0, thud(55, .7, .4), .5), (.5, thud(62, .7, .4), .3), (.8, creak(1.1, 26, 13, 12, ((230, .1), (510, .1))) * env(1.1, (0, 1), (1.1, 0)), .5)), 1.6, .45, 1400),
    "knock": lambda: room(mix(2.6, (0, thud(88, .4, 1.2), .8), (.42, thud(85, .4, 1.2), .7), (.95, thud(90, .4, 1.2), 1)), 1.7, .4, 1700),
    "pipe": lambda: room(mix(3.2, (0, iron(146, 2.4, 14, False), .5), (.33, iron(151, 2.2, 15, False), .3), (1.4, iron(139, 1.6, 16, False), .16)), 1.8, .5, 1500),
    "overhead": lambda: room(mix(3.4, *((.1 + .62 * i + .05 * (i % 2), band(foot("wood", 400 + i), 50, 420), 1 - .12 * i) for i in range(5))), 1.4, .5, 900),
}
BODY = {
    "pant1": lambda: mix(1.05, (0, air(.42, 900, 3600, .6, .02, 1), .8), (.46, air(.55, 500, 2200, .3, .03, 2), 1)),
    "pant2": lambda: mix(1.05, (0, air(.4, 1000, 3900, .65, .03, 3), .85), (.44, air(.57, 480, 2000, .3, .04, 4), 1)),
    "holdIn": lambda: mix(.8, (0, air(.6, 1100, 4200, .75, .02, 5), 1), (.6, grain(.12, 300, 1200, .02), .25)),
    "letGo": lambda: mix(1.3, (0, air(1.2, 420, 1900, .16, .02, 6), 1)),
    "gasp": lambda: mix(1.9, (0, air(.55, 1100, 5200, .7, .28, 7), 1.3), (.62, air(.42, 500, 2400, .3, .1, 8), .8), (1.08, air(.36, 1000, 4000, .6, .05, 9), .7), (1.45, air(.42, 480, 2100, .3, .05, 10), .6)),
}
BRASS = ((1, 1, 1), (2.32, .7, .8), (4.25, .5, .5), (6.6, .3, .3))
THINGS = {
    "crate": lambda: room(mix(1.2, (0, creak(.3, 60, 130, 21), .4), (.22, thud(120, .4, 1.4), .8), (.3, grain(.3, 400, 3000, .05), .5), (.45, struck(1870, .4, 1, BRASS), .1), (.52, struck(2410, .4, 2, BRASS), .08)), .5, .15, 3000),
    "key": lambda: room(mix(1.4, *((at, struck(f, .8, i, BRASS), g) for i, (at, f, g) in enumerate(((0, 2310, .5), (.07, 2790, .4), (.16, 2050, .35), (.27, 3120, .25), (.4, 2480, .15))))), .9, .2, 5000),
    "relicTake": lambda: room(mix(2.6, (0, grain(.15, 300, 1500, .03), .3), (.03, struck(587, 2.4, 1), .4), (.1, struck(622, 2.2, 2), .22)), 1.8, .35, 3500),
    "relicPlace": lambda: room(mix(3.0, (0, grain(.2, 180, 1300, .03), 1), (.02, thud(66, .8, .8), .6), (.05, struck(294, 2.8, 3, BRASS), .3), (.05, struck(147, 2.8, 4, BRASS), .3)), 2.0, .35, 2500),
    "coin": lambda: mix(.7, (0, struck(2960, .5, 1, BRASS), .4), (.06, struck(3420, .6, 2, BRASS), .35)),
    "press": lambda: mix(.16, (0, grain(.1, 600, 2800, .009), .8), (.0, struck(410, .12, 1), .25)),
    "bell": lambda: room(mix(9.0, *((at, struck(98, 6.5, i, ((1, .7, 1.2), (2.0, 1, 1), (2.41, .7, .8), (3.0, .5, .6), (4.05, .4, .4), (5.5, .25, .25))), 1) for i, at in enumerate((0, 2.4)))), 2.4, .3, 2600),
    "win": lambda: hall(mix(6.5, *((at, felt(q, 5, .2, i), g) for i, (at, q, g) in enumerate(((0, "D2", .9), (0, "A3", .5), (.5, "D4", .5), (1.0, "F#4", .5), (1.6, "A4", .55), (2.5, "D5", .4)))))[None].repeat(2, 0), .4, 3.5, 3500).mean(0),
    "fail": lambda: hall(mix(6.5, (0, thud(32, 1.5, .5), .9), *((at, felt(q, 6, .35, i), g) for i, (at, q, g) in enumerate(((0, "D1", 1.1), (0, "Eb2", .6), (.02, "A2", .4), (1.5, "Bb4", .25), (2.3, "A4", .25), (3.2, "Eb4", .2)))))[None].repeat(2, 0), .45, 4, 1800).mean(0),
}
PASS = .84                                                 # (how far into its shot: see `go` in Story.luau, camera at z 178)
# --- the first and the last scene: one long stereo track each, laid over the shots of src/shared/Story.luau ---

def recorded(name, ch=1):
    """audio/_src: real recordings. car_*: OpenGameArt, CC0 (cardoorsfx, car-engine-start-01, car-1-1).
    gravel_*: not in git, their licences do not let us pass them on (gravel_car: NULL SFX on YouTube; gravel_steps: Dragon Studio on Pixabay)."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", os.path.join(HERE, "_src", name + ".ogg"), "-f", "f32le", "-ac", str(ch), "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(r, "<f4").astype(float)
    x = x.reshape(-1, ch).T if ch > 1 else x
    return x / np.abs(x).max()


def frozen(x, s, seed):
    """An endless moment of a recording: its spectrum with new phases, grain after grain. Two seeds make left and right."""
    r, n = np.random.default_rng(seed), 8192
    w = np.hanning(n)
    out = np.zeros(int(s * SR) + 2 * n)
    for i in range(0, int(s * SR) + n, n // 4):
        k = r.integers(0, len(x) - n)
        out[i:i + n] += np.fft.irfft(np.abs(np.fft.rfft(x[k:k + n] * w)) * np.exp(2j * PI * r.random(n // 2 + 1)), n) * w
    out = out[n:n + int(s * SR)]
    return out / np.sqrt((out ** 2).mean())


def motor(s, f, seed=0):
    """An old four-cylinder: a pulse at every firing, no two alike, through the exhaust pipe. f: firings a second, at every sample."""
    n, r = int(s * SR), np.random.default_rng(seed)
    ph = np.cumsum(f[:n] * (1 + .01 * wander(s, 11, seed)[:n])) / SR
    k, u = ph.astype(int), ph % 1
    strong = np.tile([1, .82, .93, .74], k.max() // 4 + 2)[:k.max() + 1] * r.uniform(.85, 1.1, k.max() + 1)
    x = strong[k] * (np.exp(-u * 9) - .11) + .35 * strong[k] * np.exp(-u * 5) * noise(s) * .5
    pipe = band(x, 38, 160) + .7 * band(x, 180, 330) + .35 * band(x, 420, 760) + .12 * band(x, 1100, 2400)
    return drive(pipe, 1.4)


def wide(s, make, *curves):
    """The same kind of noise on both sides, not the same noise."""
    y = np.stack([make(0), make(1)])[:, :int(s * SR)]
    for c in curves:
        y = y * c[:y.shape[1]]
    return y


def loud(y):
    """How loud its loud moments are to an ear, in dB: what is very low counts little, what is high counts more."""
    e, n = 0, int(.4 * SR)
    for c in np.atleast_2d(y):
        c = band(c, 75, None)
        e = e + (c + .6 * band(c, 1500, None)) ** 2
    e = np.convolve(np.pad(e, n)[::20], np.ones(n // 20) / (n // 20), "same") / len(np.atleast_2d(y))
    return 10 * np.log10(np.percentile(e[e > e.max() * .05], 90))


def lay(x, y, at, level, side=.5):
    """y (one or two channels) onto the track from second `at`, brought to `level` dB (see loud)."""
    y = np.atleast_2d(y)
    gain = 10 ** ((level - loud(y)) / 20)
    for c, g in ((0, np.cos(side * PI / 2)), (1, np.sin(side * PI / 2))):
        put(x[c], y[c % len(y)], at, gain * g * 1.414, False)


def wind(s, seed, lo=140, hi=900):
    gusts = .45 + .55 * np.clip(wander(s, .35, seed) * .7 + .4, 0, 1)
    return wide(s, lambda c: band(noise(s), lo, hi) * (.75 + .25 * wander(s, 1.3, seed + 5 + c)) + .25 * band(noise(s), 1800, 5200) * gusts ** 2, gusts)


def owl(seed=0):
    x = np.zeros(int(3.4 * SR))
    for at, d, f in ((0, .22, 372), (.55, .18, 380), (.85, .8, 366)):
        t = t_(d)
        e = np.sin(PI * t / d) ** .7
        put(x, (np.sin(2 * PI * np.cumsum(f * (1 - .05 * t / d + .006 * np.sin(2 * PI * 6 * t))) / SR) + .08 * band(noise(d), 300, 900)) * e, at, .7, False)
    return room(x, 2.6, .75, 1100, 9 + seed)


def shots(scene):
    """Seconds at which each shot of a scene begins, and the end."""
    s = open(os.path.join(HERE, "..", "src", "shared", "Story.luau"), encoding="utf8").read()
    s = s[s.index("\t" + scene + " = {"):]
    return np.concatenate([[0], np.cumsum([float(q) for q in re.findall(r"seconds = ([\d.]+)", s[:s.index("\n\t},")])])])


def strings(x, at, notes, s, rise, fall, level, seed, high=False):
    """A chord that swells and goes."""
    for i, q in enumerate(notes):
        v = bows([(q, s)], 1, 4 if high else 7, seed + i, min(rise, 3), .4)
        t = np.arange(len(v)) / SR
        lay(x, v * np.interp(t, (0, rise, max(rise + .01, s - fall), s), (0, 1, 1, 0)) ** 1.3, at, level, .5 + (.3 if i % 2 else -.3) * (i + 1) / len(notes))


def scene_intro():
    a = shots("intro")
    s = a[-1]
    dry, music = np.zeros((2, int(s * SR))), np.zeros((2, int(s * SR)))
    road = recorded("car_pass")
    road = road[int(6.8 * SR):int(9.6 * SR)]
    fog, seen, stop = a[1] + 1.4, a[2] + .9, a[3] - .35    # it closes in, the house appears, they stand still
    # outside, behind the car; then in it, with the same car heard through its floor
    pull = np.interp(t_(s), (0, 3.4, 3.6, 3.9, a[1], a[2], a[2] + 2.5, stop - .7, stop, s), (52, 66, 60, 47, 56, 50, 40, 25, 22, 22))
    m = motor(s, pull, 30)
    out = np.interp(t_(s), (0, .8, a[1] - .02, a[1] + .02, a[2] - .02, a[2] + .6, stop, stop + .02, s), (0, 1, 1, 0, 0, .8, .45, 0, 0))
    inn = np.interp(t_(s), (0, a[1] - .02, a[1] + .02, fog, a[2] - .3, a[2] + .3, s), (0, 0, 1, 1, .55, 0, 0))
    lay(dry, m * out, 0, -24)
    lay(dry, band(m, None, 230) * inn, 0, -25)
    lay(dry, wide(s, lambda c: frozen(road, s, 40 + c), out ** 1.4), 0, -25)
    lay(dry, wide(s, lambda c: band(frozen(road, s, 50 + c), 60, 420) * .8 + band(noise(s), 40, 130) * .9, inn), 0, -26)
    for at in (1.7, 4.4, a[1] + 1.1, a[1] + 2.9):      # seams in the road, front wheels and back
        for d in (0, .13):
            lay(dry, thud(62, .3, .25), at + d, -31)
    # the radio plays an old tune; the fog takes it
    tune = band(room(music_box(), .5, .15, 4000), 420, 2900)
    tune = drive(tune[:int((fog + 1.5) * SR)], 2.0) * .8
    t = t_(len(tune) / SR)[:len(tune)]
    gone = np.clip((t - fog + .5) / 1.6, 0, 1)
    broken = (wander(len(tune) / SR, 13, 8)[:len(tune)] > gone * 2.4 - 1.2)
    broken = np.convolve(broken, np.ones(200) / 200, "same")
    lay(dry, tune * broken * (1 - gone ** 3) * np.interp(t, (0, a[1] - .05, a[1] + .05, 99), (.2, .2, 1, 1)), 0, -23, .56)
    hiss = env(3.4, (0, 0), (1.1, 1), (2.3, .9), (2.5, .15), (3.4, 0))
    lay(dry, band(noise(3.4), 700, 5200) * (.5 + .5 * np.abs(wander(3.4, 21, 3))) * hiss, fog - .4, -27, .56)
    # the fog: a breath drawn in, then nothing
    d = a[2] - fog
    lay(dry, wide(d + .5, lambda c: band(noise(d + .5), 160, 1000), np.interp(t_(d + .5), (0, d, d + .5), (0, 1, 0)) ** 2.4), fog, -19)
    strings(music, fog - .6, ("D5", "Eb5", "A5", "Bb5"), d + 1.0, d + .2, .4, -27, 400, True)
    strings(music, 1.5, ("D2", "A2"), a[2] - 1.5, 4, .6, -30, 410)
    # the house
    lay(music, thud(38, 2.4, .5), seen, -23)
    lay(music, felt("D1", 9, .35, 1), seen, -21)
    lay(music, felt("D2", 9, .3, 2), seen + .02, -21)
    lay(music, iron(73, 7, 5) * np.sin(PI * t_(7) / 7) ** 1.2, seen, -27, .35)
    strings(music, seen - .2, ("D2", "A2", "F3", "D4", "E4"), a[4] - seen + .6, 2.6, 2.4, -25, 420)
    lay(music, felt("A4", 6, .2, 3), seen + 1.7, -23, .4)
    lay(music, felt("Bb4", 7, .2, 4), seen + 2.6, -23, .4)
    # it stops, the motor shudders out
    # its tyres on wet gravel once it is through the gate, slower and slower: the recording up to its loudest moment
    d = stop - a[2] - 1.6
    y = recorded("gravel_car", 2)[:, int((12.6 - d) * SR):][:, :int(d * SR)]
    y = np.stack([band(c, 110, None) for c in y])
    lay(dry, y * np.interp(np.arange(y.shape[1]) / SR, (0, 1.4, d - 1.1, d), (0, 1, .85, 0)), stop - d, -23)
    lay(dry, thud(55, .5, .5), stop, -26)
    lay(dry, motor(.7, np.linspace(17, 5, int(.7 * SR)), 5) * env(.7, (0, 1), (.7, 0)), stop, -26)
    # out of the car, up to the house
    lay(dry, recorded("car_door_open"), a[3] + .1, -25, .35)
    lay(dry, recorded("car_door_shut"), a[3] + 1.0, -20, .35)
    lay(dry, recorded("car_door_shut") * .9, a[3] + 1.45, -22, .7)
    y = band(recorded("gravel_steps"), 90, None)[:int(2.6 * SR)]     # up to the door
    lay(dry, y * np.interp(np.arange(len(y)) / SR, (0, 1.4, 2.6), (1, .8, 0)), a[3] + 1.75, -29, .5)
    lay(dry, wind(a[4] - stop + 1.4, 70) * env(a[4] - stop + 1.4, (0, 0), (1.2, 1), (a[4] - stop, 1), (a[4] - stop + 1.4, 0)), stop, -28)
    lay(dry, wind(a[1] + .1, 75) * env(a[1] + .1, (0, .6), (a[1], .6), (a[1] + .1, 0)), 0, -34)
    lay(dry, owl(), a[3] - .1, -29, .85)
    out_ = a[3] + 4 * .55                                  # the lit window goes dark
    lay(music, felt("Eb2", 6, .3, 6), out_, -22)
    lay(dry, room(creak(1.5, 16, 34, 7) * env(1.5, (0, 0), (.4, 1), (1.5, 0)), 1.8, .5, 1700), a[4] - 1.5, -28, .5)
    # inside (the door itself is heard from the game): it shakes the hall, then the house listens
    slam = a[4] + 4.5 * .47
    lay(music, hall(np.stack([np.pad(thud(33, 1.6, .5), (0, 4 * SR))] * 2), .6, 3.8, 900), slam, -23)
    z = s - a[4]
    lay(dry, wide(z, lambda c: band(noise(z), 35, 170), .7 + .3 * wander(z, .3, 9), np.interp(t_(z), (0, 1, z - 1, z), (0, 1, 1, 0))), a[4], -38)
    strings(music, slam + .5, ("D2", "Eb2"), s - slam - .6, 5, 2.5, -29, 430)
    strings(music, a[6] - 1.0, ("A5", "Bb5"), 5.2, 4.6, .3, -31, 440, True)
    breath = hunter_breath()
    lay(dry, room(np.concatenate([breath, breath])[:int(5 * SR)] * env(5, (0, 0), (1, 1), (4.4, 1), (5, 0)), 1.4, .4, 2200), a[6], -24)
    for i, (at, q) in enumerate(((.2, "D4"), (1.2, "A4"), (2.2, "Bb4"), (3.1, "A4"))):
        lay(music, felt(q, 5, .2, 10 + i), a[7] + at, -23, .45)
    lay(music, felt("D1", 5, .3, 20), a[7] + .2, -24)
    x = dry + hall(np.pad(music, ((0, 0), (0, 5 * SR))), .5, 4.2, 2600)[:, :dry.shape[1]]
    return x * env(s, (0, 0), (.6, 1), (s - 1.0, 1), (s, 0))


def scene_escaped():
    a = shots("escaped")
    s = a[-1]
    dry, music = np.zeros((2, int(s * SR))), np.zeros((2, int(s * SR)))
    box = music_box()
    box = np.concatenate([box, box])[:int((a[2] + 3) * SR)]
    lay(music, box * np.interp(np.arange(len(box)) / SR, (0, .4, a[2], a[2] + 3), (0, 1, .8, 0)), 0, -20, .55)
    strings(music, a[1], ("D2", "A2", "F3"), a[2] - a[1] + 2, 3, 2, -27, 500)
    # the key, the door, the air of the night
    lay(dry, THINGS["key"](), a[2] + .3, -24)
    lay(dry, HOUSE["doorOpen"](), a[2] + 1.6, -21)
    z = s - a[2] - 1.8
    lay(dry, wind(z, 80) * env(z, (0, 0), (2.4, 1), (z - 3, 1), (z, 0)), a[2] + 1.8, -28)
    y = band(recorded("gravel_steps"), 90, None)[:int(3.75 * SR)]    # back to the car, from the left to the right
    t = np.arange(len(y)) / SR
    y, side = y * np.interp(t, (0, .05, 3.5, 3.75), (0, 1, 1, 0)), np.interp(t, (0, 3.75), (.4, .65)) * PI / 2
    lay(dry, np.stack([y * np.cos(side), y * np.sin(side)]), a[3] + .1, -25)
    lay(dry, recorded("car_door_open"), a[3] + 3.9, -25, .65)
    lay(dry, recorded("car_door_shut"), a[4] - .75, -20, .6)
    # it starts at the first try
    turn = recorded("car_start")
    lay(dry, turn[:int(1.0 * SR)], a[4] - .3, -20, .55)
    go, n = a[4] + .6, s - a[4] - .6
    past = a[4] + PASS * (a[5] - a[4])                     # when it goes by the camera
    rev = np.interp(t_(n), (0, .25, .6, 1.0, past - go, past - go + 1.5, past - go + 1.7, n), (18, 58, 26, 30, 66, 70, 50, 58))
    far = np.interp(t_(n), (0, .3, 1, past - go - .6, past - go, past - go + .8, a[5] - go - .05, a[5] - go + .05, n), (0, .5, .3, .7, 1, .5, .25, .35, 0))
    seen = t_(n) + go < past
    y = motor(n, rev * np.where(seen, 1.03, .96), 35)
    lay(dry, (y * .5 + band(y, None, 500) * .5) * far, go, -22)
    by = recorded("car_pass")
    lay(dry, by[int(3.05 * SR):], past - 5, -17, .4)
    y = recorded("gravel_car", 2)[:, int((12.1 - past + go) * SR):]  # its loudest moment as it goes by
    y = np.stack([band(c, 110, None) for c in y])
    t = np.arange(y.shape[1]) / SR
    lay(dry, y * np.interp(t, (0, .5, 1.6, 99), (0, 0, 1, 1)), go, -21)
    # the house can rest: the theme at last finds its end
    for at, notes, d in ((a[4] + .5, ("Bb1", "F3", "D4", "A4"), 3.6), (a[4] + 3.6, ("F2", "C4", "E4", "A4"), 3.4), (a[5] + .3, ("D2", "A3", "D4", "F#4"), s - a[5] - .3)):
        strings(music, at, notes, d + .5, 1.2, 1.4, -28, int(510 + at * 7))
    for i, (at, q, g) in enumerate(((.6, "A4", .5), (1.7, "Bb4", .5), (2.6, "A4", .5), (3.7, "G4", .5), (4.6, "E4", .45), (6.7, "F#4", .5), (8.0, "A4", .5), (9.3, "D5", .45))):
        lay(music, felt(q, 6, .22, 30 + i), a[4] + at, -21 + 20 * np.log10(g * 2), .42)
    for i, (at, q) in enumerate(((.5, "Bb1"), (3.6, "F2"), (6.8, "D2"))):
        lay(music, felt(q, 8, .22, 40 + i), a[4] + at, -24, .5)
    for i, (at, side) in enumerate(((2.2, .8), (3.4, .2), (4.3, .75))):     # the first birds
        for k in range(3 + i % 2):
            t = t_(.11)
            f = 3300 + 500 * np.sin(k * 2.1 + i) + 900 * np.sin(PI * t / .11)
            lay(dry, room(np.pad(np.sin(2 * PI * np.cumsum(f) / SR) * np.sin(PI * t / .11) ** 2, (0, SR // 2)), .5, .5, 6000), a[5] + at + .17 * k, -33, side)
    x = dry + hall(np.pad(music, ((0, 0), (0, 5 * SR))), .5, 4.2, 2800)[:, :dry.shape[1]]
    return x * env(s, (0, 0), (.3, 1), (s - 1.6, 1), (s, 0))


SHEETS = {"steps": STEPS, "house": HOUSE, "body": BODY, "things": THINGS}
GAP = .12                                                  # seconds of nothing between two of them


def sheet(name):
    """All sounds of one kind in a row, each as loud as the next; where they lie goes to src/shared/ClipTimes.luau."""
    parts, times, at = [], [], 0
    for clip, make in SHEETS[name].items():
        x = make()
        x = x * .8 / np.abs(x).max()
        parts += [x, np.zeros(int(GAP * SR))]
        times.append((clip, at / SR, (at + len(x)) / SR))
        at += len(x) + int(GAP * SR)
    path = os.path.join(HERE, "..", "src", "shared", "ClipTimes.luau")
    old = open(path, encoding="utf8").read().splitlines() if os.path.exists(path) else []
    keep = [q for q in old if q.startswith("\t") and f'"{name}"' not in q]
    lines = sorted(keep + [f'\t{c} = {{ "{name}", {a:.3f}, {b:.3f} }},' for c, a, b in times])
    open(path, "w", encoding="utf8", newline="\n").write("--!strict\n-- Written by audio/make.py: where each short sound lies in its file (seconds).\nreturn {\n" + "\n".join(lines) + "\n} :: { [string]: { any } }\n")
    return np.concatenate(parts)


def music_box():
    """The relic: a comb of steel teeth plays the theme, one of them is missing, the drum ticks. In the house you follow it by ear."""
    beat, s = .62, 32 * .62
    x = np.zeros(int(s * SR))
    tooth = ((1, 1, 1), (2.0, .25, .5), (6.27, .22, .12), (11.6, .1, .05))
    tune = "A5 - Bb5 A5 G5 - E5 - F5 - A5 D6 - - . - C6 - A5 G5 - E5 - - Bb5 - A5 F5 D5 - - -".split()
    for i, q in enumerate(tune):
        if q not in "-.":
            put(x, struck(hz(q) * (1 + .004 * np.sin(5 * i)), 2.6, i, tooth), i * beat + .012 * np.sin(3 * i), .5)
        if i % 4 == 0:
            put(x, struck(hz(("D4", "A4", "F4", "C4", "D4", "G4", "Bb4", "A4")[i // 4]), 2.6, i, tooth), i * beat, .32)
    for i in range(128):
        put(x, grain(.03, 2500, 7000, .002), i * beat / 4, .035)
    return loop_room(x, .5, .12, 5000, 3)


ALL = {"scene_intro": -19, "scene_escaped": -20, "hunter_slam": -14, "hunter_breath": -23, "hunter_scream": -13, "hunter_growl": -17, "hunter_catch": -11, "music_lobby": -24, "music_day": -25, "music_night": -26, "music_stalk": -25, "music_chase": -15.5,
       "music_box": -20, "steps": None, "house": None, "body": None, "things": None}  # (None: every sound in it is already as loud as it should be)
for name in sys.argv[1:] or ALL:
    x = np.atleast_2d(sheet(name) if name in SHEETS else globals()[name]())
    x = np.stack([sosfiltfilt(butter(2, 28, "high", fs=SR, output="sos"), c) if "music" not in name and "breath" not in name else c - c.mean() for c in x])
    x *= 10 ** (ALL[name] / 20) / np.sqrt((x ** 2).mean()) if ALL[name] else 1
    top = np.abs(x).max()
    if top > .97:                                          # rounds the peaks off instead of cutting them
        x = np.where(np.abs(x) > .6, np.sign(x) * (.6 + .37 * np.tanh((np.abs(x) - .6) / .37)), x)
    if name.startswith("hunter") and name != "hunter_breath":
        k = int(.02 * SR)
        x[:, -k:] *= np.linspace(1, 0, k)
    step = np.abs(x[:, 0] - x[:, -1]).max()
    print(f"{name}: {x.shape[1] / SR:.3f} s, {x.shape[0]} ch, rms {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB, peak {np.abs(x).max():.2f} (was {top:.2f}), step from end to start {step:.3f}")
    assert np.isfinite(x).all() and np.abs(x).max() < 1
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[0]), "-i", "-", "-c:a", "libvorbis", "-q:a", "6" if name.startswith(("music", "scene")) else "5", os.path.join(HERE, name + ".ogg")],
                       input=x.T.astype("<f4").tobytes())
    assert p.returncode == 0
