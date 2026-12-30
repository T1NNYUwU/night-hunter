"""The hunter's own sounds and the two chase tracks, made from nothing but noise and waves (no samples: they are ours).
The way of the newer survival horror games (Capcom's talks on Resident Evil 7): sounds of things instead of tunes, much silence, steps that follow the movement.

python audio/make.py [NAME ...]      writes audio/NAME.ogg and prints length, loudness, peak and how well a loop closes
"""
import os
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


# --- the house's own music: a small string orchestra, a felt piano, a harpsichord two rooms away, one voice ---
# One theme (A, B flat, A, G, E ...) over a bass that sinks by half-tones from D to A. The title plays it whole, the day
# remembers it, the night has only pieces of it.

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


def bows(line, beat, players=5, seed=0, soft=.25, vib=1.0, tremolo=0, lead=0):
    """One part of the strings. line: (note or None, beats). It slides from note to note and breathes at every change of bow."""
    total = sum(b for _, b in line) * beat + 1.2
    n = int(total * SR)
    pitch, level, at = np.zeros(n), np.zeros(n), 0.0
    last = next(hz(q) for q, _ in line if q)
    for q, b in line:
        i, j = int(at * SR), min(n, int((at + b * beat) * SR))
        if q:
            f, d = hz(q), (j - i) / SR
            slide = np.minimum(1, t_(d + .01)[:j - i] / .09)
            pitch[i:j] = last * (f / last) ** (slide * slide * (3 - 2 * slide))
            level[i:j] = np.interp(np.arange(j - i) / SR, (0, min(soft, d * .4), d * .75, d), (.3, 1, .85, .3))
            last = f
        else:
            pitch[i:j] = last
        at += b * beat
    pitch[pitch == 0] = last
    level = sosfiltfilt(butter(1, 5, "low", fs=SR, output="sos"), level)
    t, out = np.arange(n) / SR, np.zeros(n)
    top = int(min(48, 8000 / pitch.max()))
    wave = table([1 / k ** 1.12 for k in range(1, top + 1)])
    for i in range(players):
        k = seed * 31 + i
        f = pitch * (1 + (.0022 if players > 1 else 0) * wander(total, .6, k)[:n] + .0008 * wander(total, 9, k + 7)[:n])
        f = f * (1 + .0045 * vib * np.sin(2 * PI * (5.1 + .25 * i) * t + i * 2) * (.5 + .5 * wander(total, .8, k + 3)[:n]))
        late = int(SR * .02 * i / max(1, players - 1) if players > 1 else 0)
        v = tone(f, wave) * (1 + .12 * wander(total, 6, k + 5)[:n])
        if tremolo:
            v = v * (.35 + .65 * np.abs(np.sin(PI * (tremolo + .4 * i) * t + i)))
        out += np.roll(v, late)
    grit = band(np.random.default_rng(seed + 900).standard_normal(n), 1800, 6000) * .05 * np.sqrt(players)
    return body((out + grit) * np.clip(level, 0, None)) / players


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


def quill(note, s=1.8):
    """Harpsichord: plucked near the end of the string, two choirs an octave apart."""
    f0, t, out = hz(note), t_(s), 0
    for oct_, g in ((1, 1), (2, .45)):
        for k in range(1, 30):
            f = f0 * oct_ * k * (1 + .00005 * k * k)
            if f < 8000:
                out = out + g * abs(np.sin(PI * k * .11)) / k ** .55 * np.sin(2 * PI * f * t) * np.exp(-t * (1.6 + f / 1500))
    return out * np.minimum(1, t / .001) * np.minimum(1, (s - t) / .1) * .4


def singer(line, beat, seed=0):
    """A woman far away, no words."""
    total = sum(b for _, b in line) * beat + 1.2
    x = bows(line, beat, 1, seed, .45, 0)                  # only for its length
    n, t, at = len(x), np.arange(len(x)) / SR, 0.0
    pitch, level = np.zeros(n), np.zeros(n)
    last = next(hz(q) for q, _ in line if q)
    for q, b in line:
        i, j = int(at * SR), min(n, int((at + b * beat) * SR))
        if q:
            f = hz(q)
            g = np.minimum(1, np.arange(j - i) / SR / .16)
            pitch[i:j] = last * (f / last) ** (g * g * (3 - 2 * g))
            level[i:j] = 1
            last = f
        else:
            pitch[i:j] = last
        at += b * beat
    pitch[pitch == 0] = last
    level = np.clip(sosfiltfilt(butter(1, 1.6, "low", fs=SR, output="sos"), level), 0, None)
    f = pitch * (1 + .011 * np.sin(2 * PI * 5.4 * t + .8 * wander(total, 1, seed)[:n]) * level + .003 * wander(total, 8, seed + 1)[:n])
    v = tone(f, table([1 / k ** 1.5 for k in range(1, int(min(24, 8000 / f.max())) + 1)]))
    air = np.random.default_rng(seed).standard_normal(n) * .05
    out = band(v, None, 700) * .5
    for q, w, g in ((620, .16, 1), (1050, .14, .55), (2850, .1, .22), (3600, .1, .1)):
        out = out + band(v + air, q * (1 - w), q * (1 + w)) * g
    return out * level


def hall(x, wet=.4, s=3.6, dark=3200):
    return np.stack([loop_room(c, s, wet, dark, 21 + i) for i, c in enumerate(x)])


def music_menu():
    """The title: a slow waltz for an empty ballroom."""
    beat = 60 / 69
    bar = 3 * beat
    x = np.zeros((2, int(24 * bar * SR)))
    lament = [("D2", "A3", "D4", "F4"), ("C#2", "A3", "C#4", "E4"), ("C2", "A3", "C4", "F4"), ("B1", "G3", "B3", "D4"),
              ("Bb1", "G3", "Bb3", "D4"), ("A1", "G3", "A3", "C#4"), ("D2", "F3", "A3", "D4"), ("A1", "E3", "G3", "C#4")]
    middle = [("Bb1", "F3", "Bb3", "D4"), ("A1", "F3", "A3", "C4"), ("G1", "G3", "Bb3", "D4"), ("F1", "F3", "A3", "D4"),
              ("Eb2", "G3", "Bb3", "Eb4"), ("D2", "G3", "Bb3", "D4"), ("C#2", "E3", "A3", "C#4"), ("A1", "E3", "A3", "C#4")]
    end = lament[:5] + [("A1", "G3", "Bb3", "Eb4"), ("D2", "F3", "A3", "D4"), ("D2", "F3", "A3", "D4")]
    theme = [("A4", 2), ("Bb4", 1), ("A4", 1), ("G4", 1), ("E4", 1), ("F4", 2), ("A4", 1), ("D5", 3), ("D5", 1), ("C5", 1), ("Bb4", 1), ("A4", 2), ("C#5", 1), ("D5", 3), (None, 3)]
    answer = [("F5", 2), ("D5", 1), ("C5", 3), ("Bb4", 1), ("C5", 1), ("D5", 1), ("A4", 3), ("G4", 1), ("Bb4", 1), ("Eb5", 1), ("D5", 2), ("Bb4", 1), ("A4", 1), ("C#5", 1), ("E5", 1), ("E5", 2), (None, 1)]
    last = theme[:11] + [("Bb4", 1), ("A4", 1), ("G4", 1), ("A4", 3), (None, 3)]
    for i, (low, *up) in enumerate(lament + middle + end):
        at = i * bar
        pan(x, felt(low, 5, .3, i), at, .85, .4)
        for k, q in enumerate(up):
            late = .012 * k + .01 * np.sin(i * 7 + k)      # hands, not a machine
            pan(x, felt(q, 3, .16, i), at + beat + late + .01, .34, .45)
            pan(x, felt(q, 3, .1, i), at + 2 * beat + late + .015, .24, .45)
        if 8 <= i < 16:
            for k, q in enumerate((up[0], up[1], up[2], up[1], up[2], up[0])):
                pan(x, quill(q[:-1] + str(int(q[-1]) + 1)), at + k * beat / 2 + .01, .13, .85)
    for k, (part, side, g) in enumerate(((0, .75, .5), (1, .35, .36), (2, .55, .32), (3, .3, .3))):
        chords = lament + middle + end
        pan(x, bows([(c[part], 3) for c in chords], beat, 4, 60 + k, .7, .7), 0, g, side)
    pan(x, bows(theme, beat, 1, 5, .22, 1.5), 0, .8, .62)  # one cello player alone, high on the string
    pan(x, singer(answer, beat, 6), 8 * bar, .85, .4)
    pan(x, bows([(q and q[:-1] + str(int(q[-1]) - 1), b) for q, b in answer], beat, 5, 8, .3), 8 * bar, .4, .7)
    pan(x, bows(last, beat, 7, 9, .25, 1.3), 16 * bar, .75, .25)
    pan(x, singer(last, beat, 11), 16 * bar, .32, .5)
    return tape(hall(x, .42), .0007, soft=.8)


def music_day():
    """Daylight behind curtains: nobody hunts you, nobody says why. Slow chords, a piano that forgets the end of the theme."""
    beat = 1.0
    x = np.zeros((2, 64 * SR))
    chords = [("D2", "A3", "E4", "F4"), ("Bb1", "F3", "A3", "D4"), ("G1", "Bb3", "D4", "E4"), ("A1", "E3", "A3", "D4"),
              ("D2", "F3", "A3", "D4"), ("C2", "E3", "A3", "F4"), ("Eb2", "G3", "Bb3", "D4"), ("A1", "E3", "G3", "C#4")]
    for k in range(4):
        pan(x, bows([(c[k], 8) for c in chords], beat, 4, 100 + k, 2.4, .5), 0, (.42, .34, .3, .26)[k], (.7, .35, .55, .25)[k])
    keys = ((1, "A4"), (3, "Bb4"), (4, "A4"), (5.1, "G4"), (6.2, "E4"), (10, "F4"), (12.1, "A4"), (13.2, "D5"), (19, "D5"), (20.1, "C5"), (21.3, "Bb4"), (26, "A4"),
            (33, "A4"), (35, "Bb4"), (36, "A4"), (37.2, "G4"), (38.5, "F4"), (43, "C5"), (45.1, "A4"), (50, "Eb5"), (51.2, "D5"), (52.6, "Bb4"), (58.2, "E4"), (59.6, "G4"))
    for i, (at, q) in enumerate(keys):
        pan(x, felt(q, 5, .22, i), at, .5, .42)
        if i % 3 == 0:
            pan(x, felt(q[:-1] + str(int(q[-1]) - 2), 5, .2, i), at + .02, .4, .5)
    return tape(hall(x, .5, 4.2, 2600), .0009, soft=.7)


def music_night():
    """You walk the house in the dark. Basses that hardly move, violins at the very top of the string, pieces of the theme from other rooms."""
    s = 80
    x = np.zeros((2, s * SR))
    pan(x, bows([("D2", 20), ("C#2", 12), ("D2", 16), ("Eb2", 12), ("D2", 20)], 1, 5, 200, 4, .3), 0, .75, .5)
    pan(x, bows([("A2", 20), ("G2", 12), ("A2", 16), ("Bb2", 12), ("A2", 20)], 1, 4, 201, 4, .3), 0, .36, .65)
    for at, notes, d, g, side in ((6, ("A5", "Bb5"), 11, .2, .15), (27, ("E5", "F5", "B5"), 12, .2, .85), (50, ("Eb5", "D5", "A5"), 13, .22, .2), (69, ("C#6", "D6"), 9, .14, .8)):
        e = np.sin(PI * np.minimum(1, t_(d + 1.2) / d)) ** 1.6
        for i, q in enumerate(notes):                      # they rub against each other and swell, never land
            v = bows([(q, d)], 1, 3, 210 + int(at) + i, 3, .4, 0 if i else 11)
            pan(x, v * e[:len(v)], at, g, side)
    pan(x, bows([("A3", 2), ("Bb3", 1.4), ("A3", 1.2), ("G3", 1.2), ("E3", 4)], 1, 1, 220, .4, 1.6), 14, .62, .7)
    pan(x, bows([("D4", 2), ("C4", 1.3), ("Bb3", 1.3), ("A3", 2), ("C#4", 4.5)], 1, 1, 221, .4, 1.6), 41, .55, .35)
    pan(x, singer([("A4", 3), ("Bb4", 1.6), ("A4", 1.4), ("E4", 4)], 1, 222), 60, .42, .25)
    for i, (at, q, g) in enumerate(((0, "D1", .8), (.03, "A1", .4), (22.5, "C#2", .55), (33, "F4", .22), (34.4, "E4", .2), (48, "Eb1", .8), (55, "Bb4", .16), (56.1, "A4", .16), (66.5, "D2", .5), (74, "G#3", .2))):
        pan(x, felt(q, 7, .3, i), at, g, .3 + .05 * i)
    for at, f, d, g, side in ((24, 131, 5, .13, .1), (62, 97, 6, .14, .9)):
        pan(x, iron(f, d, int(f)) * np.sin(PI * t_(d) / d) ** 1.5, at, g, side)
    return tape(hall(x, .55, 4.6, 2400), .0008, soft=.8)


ALL = {"hunter_slam": -14, "hunter_breath": -23, "hunter_scream": -13, "hunter_growl": -17, "hunter_catch": -11, "music_menu": -20, "music_day": -25, "music_night": -24, "music_stalk": -25, "music_chase": -15.5}
for name in sys.argv[1:] or ALL:
    x = np.atleast_2d(globals()[name]())
    x = np.stack([sosfiltfilt(butter(2, 28, "high", fs=SR, output="sos"), c) if "music" not in name and "breath" not in name else c - c.mean() for c in x])
    x *= 10 ** (ALL[name] / 20) / np.sqrt((x ** 2).mean())
    top = np.abs(x).max()
    if top > .97:                                          # rounds the peaks off instead of cutting them
        x = np.where(np.abs(x) > .6, np.sign(x) * (.6 + .37 * np.tanh((np.abs(x) - .6) / .37)), x)
    if name.startswith("hunter") and name != "hunter_breath":
        k = int(.02 * SR)
        x[:, -k:] *= np.linspace(1, 0, k)
    step = np.abs(x[:, 0] - x[:, -1]).max()
    print(f"{name}: {x.shape[1] / SR:.3f} s, {x.shape[0]} ch, rms {20 * np.log10(np.sqrt((x ** 2).mean())):.1f} dB, peak {np.abs(x).max():.2f} (was {top:.2f}), step from end to start {step:.3f}")
    assert np.isfinite(x).all() and np.abs(x).max() < 1
    p = subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", str(x.shape[0]), "-i", "-", "-c:a", "libvorbis", "-q:a", "6" if "music" in name else "5", os.path.join(HERE, name + ".ogg")],
                       input=x.T.astype("<f4").tobytes())
    assert p.returncode == 0
