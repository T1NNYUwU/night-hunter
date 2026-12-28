"""Shapes that several pieces of the house itself share."""
from kit import *


def window(name, w, h):
    """Tall sash window with a round-headed tracery, seen from the room. Origin in the middle of the glass. Pane is a part of its own."""
    p = Piece(name)
    for s in (-1, 1):
        p.box("Wood", (.45, .7, h + .9), (s * (w / 2 + .225), .05, 0))
        p.box("Wood", (.75, .16, h + 1.3), (s * (w / 2 + .4), -.36, 0))           # casing, stepped
        p.box("Wood", (.3, .1, h + 1.1), (s * (w / 2 + .5), -.47, 0))
        p.box("Wood", (.09, .3, h), (s * w / 6, .05, 0))
        p.box("Wood", (w, .3, .09), (0, .05, s * h / 6))
        p.box("Wood", (.95, .3, .5), (s * (w / 2 + .4), -.4, -h / 2 - .3))        # brackets under the sill
        p.box("Wood", (.95, .24, .5), (s * (w / 2 + .4), -.4, h / 2 + .4))
        p.m = move(s * (w / 2 + .4), -.5, h / 2 + .4) @ turn("X", 90)
        p.lathe("Wood", [(.2, 0), (.2, .05), (.12, .08), (.08, .14)], (0, 0, 0), 12, (False, True))
        p.m = None
    p.box("Wood", (w + .9, .7, .45), (0, .05, h / 2 + .225))
    p.box("Wood", (w + .9, .7, .45), (0, .05, -h / 2 - .225))
    p.box("Wood", (w + 1.5, .2, .55), (0, -.36, h / 2 + .4))
    p.box("Wood", (w + 1.9, .5, .16), (0, -.4, h / 2 + .76))
    p.box("Wood", (w + 1.9, 1.2, .2), (0, -.35, -h / 2 - .12))
    p.box("Wood", (w + 1.6, .95, .15), (0, -.35, -h / 2 - .29))
    p.hoop("Wood", w / 2 - .1, w / 2 + .02, -.08, .18, (0, h / 2 - w / 2), 0, 180, 28)
    for a in (45, 90, 135):
        t = math.radians(a)
        p.tube("Wood", [(.5 * math.cos(t), .05, h / 2 - w / 2 + .5 * math.sin(t)), ((w / 2 - .05) * math.cos(t), .05, h / 2 - w / 2 + (w / 2 - .05) * math.sin(t))], .05, 5)
    p.hoop("Wood", .45, .55, -.06, .16, (0, h / 2 - w / 2), 0, 180, 18)
    p.part("Pane", (0, .1, 0))
    p.sheet("Moon", [(-w / 2, .1, -h / 2), (w / 2, .1, -h / 2), (w / 2, .1, h / 2), (-w / 2, .1, h / 2)], (0, -1, 0))
    p.save(floor=False)


def capital(p, mat, r, z0, z1, at=(0, 0), leaves=8):
    """Bell of a capital with two rows of leaves and corner scrolls."""
    h = z1 - z0
    p.lathe(mat, [(r, z0), (r * 1.12, z0 + h * .06), (r, z0 + h * .12), (r * 1.05, z0 + h * .5), (r * 1.5, z1)], (*at, 0), 14)
    for row, (z, tall, out) in enumerate(((.3, .42, 1.08), (.6, .46, 1.2))):
        for i in range(leaves):
            p.m = move(*at, z0 + h * z) @ turn("Z", (i + row / 2) * 360 / leaves) @ move(0, -r * out, 0) @ turn("X", 16)
            p.ball(mat, (r * .62, r * .26, h * tall), (0, 0, 0), 6, 4)
    for i in range(4):
        p.m = move(*at, 0) @ turn("Z", 45 + 90 * i)
        p.tube(mat, [(x, 0, z) for x, z in spiral(r * 1.35, z1 - h * .16, h * .17, 90, 1.25, 12)], h * .05, 5)
    p.m = None


def steps(p, at, n, half, carpet, low):
    """Marble flight. at(t, off) gives (x, y) on the line at step t (0 to n), off studs to the side; each step is 1 high.
    low(t) = the underside. half = half the width."""
    def slab(mat, t0, t1, a, b, z0, z1, m=2):
        ends = []
        for k in range(m + 1):
            t = t0 + (t1 - t0) * k / m
            (x0, y0), (x1, y1) = at(t, a), at(t, b)
            f = (lambda z: z(t)) if callable(z0) else (lambda z: z)
            ends.append([(x0, y0, f(z0)), (x1, y1, f(z0)), (x1, y1, z1), (x0, y0, z1)])
        p.rings(mat, ends)
    for i in range(n):
        slab("Marble", i, min(n, i + 1.12), -half + .3, half - .3, lambda t: max(0, low(t)), i + .86)
        slab("Marble", i - .11, min(n, i + 1.05), -half + .2, half - .2, i + .84, i + 1)
        slab("Marble", i - .05, i, -half + .25, half - .25, i + .72, i + .84, 1)         # moulding under the nosing
        slab("Cloth", i - .14, min(n, i + .99), -carpet, carpet, i + .99, i + 1.045)
        slab("Cloth", i - .14, i - .1, -carpet, carpet, i, i + 1.04, 1)
        for s in (-1, 1):
            slab("Brass", i - .15, min(n, i + .98), s * carpet - .07, s * carpet + .07, i + 1.03, i + 1.05)
        (x0, y0), (x1, y1) = at(i - .17, -carpet - .2), at(i - .17, carpet + .2)
        p.tube("Brass", [(x0, y0, i + .07), (x1, y1, i + .07)], .05, 5)
        for x, y in ((x0, y0), (x1, y1)):
            p.ball("Brass", (.17, .17, .17), (x, y, i + .07), 6, 4)


def soffit(p, at, T, half, low, top):
    """The finished underside of a flight: one smooth slope with a moulded border and sunk panels between cross ribs.
    T = the stops along the line (steps), low(t) = height of the slope, top = the highest step."""
    def band(mat, a, b, deep, stops):
        rows = []
        for t in stops:
            (x0, y0), (x1, y1) = at(t, a), at(t, b)
            z = max(.02, low(t) - deep)
            rows.append([(x0, y0, z), (x1, y1, z), (x1, y1, max(.05, low(t) + .25)), (x0, y0, max(.05, low(t) + .25))])
        p.rings(mat, rows)
    band("Stone", -half, half, 0, T)
    for s in (-1, 1):
        band("Marble", s * (half - .75), s * half, .16, T)
        band("Marble", s * (half - .95), s * (half - .75), .08, T)
    n = round((T[-1] - 1.5) / 3.6)
    for i in range(n + 1):
        t = 1.5 + (T[-1] - 1.85) * i / n
        band("Marble", -half + .7, half - .7, .13, [t, t + .35])


def post(name, w, h, base):
    """Dark gallery post: plinth, panelled shaft with a turned column on each corner, leaf capital, brackets front and back."""
    p = Piece(name, tile=3)
    k = w
    p.box("Wood", (k, k, base * .55), (0, 0, base * .275))
    p.box("Wood", (k * .94, k * .94, base * .15), (0, 0, base * .62))
    p.box("Wood", (k * .86, k * .86, base * .3), (0, 0, base * .85))
    a, b = base, h - k * .8
    p.box("Wood", (k * .56, k * .56, b - a), (0, 0, (a + b) / 2))
    for i in range(4):
        p.m = turn("Z", 90 * i)
        for z0, z1 in ((a + .4, a + (b - a) * .36), (a + (b - a) * .4, b - .5)):
            p.door(k * .5, z1 - z0, (0, -k * .27, (z0 + z1) / 2), thick=.04)
        p.flutes("Wood", k * .1, a + .2, b - .2, (k * .29, k * .29), 8)
        for z in (a + .1, (a + (b - a) * .38), b - .1):
            p.lathe("Wood", [(k * .1, z - .12), (k * .15, z - .06), (k * .15, z + .06), (k * .1, z + .12)], (k * .29, k * .29, 0), 8)
        p.box("Wood", (k * .3, k * .12, k * .3), (0, -k * .36, b + k * .32))
        p.ball("Brass", (k * .2, k * .12, k * .2), (0, -k * .42, b + k * .32))
    p.m = None
    p.box("Wood", (k * .7, k * .7, k * .3), (0, 0, b + k * .12))
    p.box("Wood", (k * .8, k * .8, k * .3), (0, 0, b + k * .38))
    p.box("Wood", (k * .9, k * .9, k * .14), (0, 0, b + k * .58))
    p.box("Wood", (k, k, k * .16), (0, 0, h - k * .08))
    for s in (-1, 1):   # scrolled brackets under the capital
        p.m = turn("Z", 0 if s < 0 else 180)
        p.tube("Wood", [(0, -y, z) for y, z in spiral(k * .35, b - k * .16, k * .1, 90, 1.3)], k * .035, 6)
        p.tube("Wood", [(0, -k * .28, b - k * .75), (0, -k * .33, b - k * .45), (0, -k * .43, b - k * .1)], k * .05, 7)
    p.m = None
    p.save(size=(w, h, w))
