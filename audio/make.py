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
    f = env(s, (0, 240), (.1, 620), (.35, 940), (.9, 860), (1.5, 640), (2.0, 330), (s, 170)) * (1 + .05 * np.sin(2 * PI * 7.5 * t_(s)))
    e = env(s, (0, 0), (.05, .8), (.3, 1), (1.3, .9), (1.9, .4), (s, 0))
    o = env(s, (0, .1), (.3, 1), (1.4, .8), (s, 0))
    a = throat(f, o, .55, .85, s, 21) + .7 * throat(f * 1.063, o, .4, .9, s, 31) + .55 * throat(f * .497, o, .3, 1, s, 41)
    g = throat(env(s, (0, 74), (.4, 92), (s, 52)), o * .3, .35, 1, s, 51) * env(s, (0, .6), (.4, 1), (1.6, .9), (s, 0))
    return room(drive(a * e + 1.1 * g, 1.8), 1.6, .24, 3800)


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


ALL = {"hunter_slam": -14, "hunter_breath": -23, "hunter_scream": -13, "hunter_growl": -17, "hunter_catch": -11, "music_stalk": -25, "music_chase": -15.5}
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
