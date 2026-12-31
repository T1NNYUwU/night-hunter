"""Where the pedlar sits: a dais with two steps, a panelled back with two shelves of wares, and a carved front with
parted red curtains, a swagged valance, strings of beads and glass drops. 15 wide, 11.6 high, 7 deep, front -y."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("PedlarDrapes", tile=4, fine=.5)
W, D, H = 15.0, 7.0, 11.6
F, B, TOP = -D / 2, D / 2, .7                                  # front, back, height of the dais
p.box("Planks", (W, D - .5, TOP), (0, .25, TOP / 2), grain=0)
p.box("Wood", (W, .16, .14), (0, F + .5, TOP - .05))
p.box("Planks", (W - 3, .6, .36), (0, F + .3, .18), grain=0)
p.part("Back")
# back: panelling, with a dark cloth hung behind him
p.box("Wood", (W, .2, H - TOP), (0, B - .1, (H + TOP) / 2), grain=2)
for i in range(-3, 4):
    if abs(i) > 1:
        x = i * 2.05
        p.rings("Wood", [[(x + a * (.9 - k), B - .2 - e, 3.1 + b * (2.1 - k)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, e in ((0, 0), (.02, .1), (.14, .1), (.2, .03), (.32, .03), (.6, .12))], 2, (False, True))
def fold(z, x0, x1, y, deep, n, k=0.):
    a = [(x0 + (x1 - x0) * i / (n - 1), y + deep * math.cos(i * math.pi / 3 + k) + deep * .3 * math.sin(i * 1.7 + k), z) for i in range(n)]
    return a + [(x, q + .1, z) for x, q, z in a[::-1]]
p.rings("Cloth", [fold(z, -3.0, 3.0, B - .55, .11, 31, z * .05) for z in (TOP, 4.5, H - 1.4)], 2, chamfer=False)
# sides: short returns of panelling, so nothing shows behind the curtains
for s in (-1, 1):
    p.box("Wood", (.2, D - .95, H - TOP), (s * (W / 2 - .1), .47, (H + TOP) / 2), grain=2)
# shelves of wares either side of him, over the panels
wares = p.rng
def jar(x, y, z, k, mat):
    p.lathe(mat, [(.2 * k, z), (.24 * k, z + .08 * k), (.24 * k, z + .5 * k), (.13 * k, z + .66 * k), (.15 * k, z + .72 * k), (.15 * k, z + .84 * k)], (x, y, 0), 9, (False, True))
for s in (-1, 1):
    for z in (5.5, 7.1):
        p.box("Planks", (3.6, 1.0, .14), (s * 5.35, B - .7, z), grain=0)
        for q in (-1, 1):
            p.tube("Iron", [(s * 5.35 + q * 1.5, B - .25, z - .6), (s * 5.35 + q * 1.5, B - .6, z - .35), (s * 5.35 + q * 1.5, B - 1.05, z - .08)], .045, 5)
        for i in range(6):
            x, y = s * 5.35 + (i - 2.5) * .56, B - .75 + wares.uniform(-.12, .12)
            what = (i + (3 if z > 6 else 0) + (1 if s > 0 else 0)) % 4
            if what == 0:
                p.box(("Leather", "Card")[i % 2], (.5, .6, .55 + .3 * wares.random()), (x, y, z + .4), (0, 0, wares.uniform(-9, 9)))
            elif what == 3:
                for j in range(3):
                    p.box(("Leather", "Cloth", "Books")[j], (.5, .62, .17), (x, y, z + .16 + j * .175), (0, 0, wares.uniform(-14, 14)))
            else:
                jar(x, y, z + .07, wares.uniform(.85, 1.35), ("Copper", "Iron", "Brass")[i % 3])
p.part("Front")
# the front: posts, a beam with a cornice, a carved crest
for s in (-1, 1):
    x = s * (W / 2 - .55)
    p.box("Wood", (1.0, .9, 1.5), (x, F + .55, .75))
    p.box("Wood", (1.12, 1.02, .16), (x, F + .55, 1.5))
    p.lathe("Wood", [(.4, 1.58), (.43, 1.72), (.32, 1.84), (.4, 2.0), (.3, 2.15), (.34, 5.5), (.3, 8.2), (.38, 8.3), (.3, 8.45), (.42, 8.8), (.46, 8.95)], (x, F + .55, 0), 16)
    for z in (2.8, 5.3, 7.7):
        p.lathe("Brass", [(.33, z), (.37, z + .05), (.37, z + .1), (.33, z + .15)], (x, F + .55, 0), 16)
    p.box("Wood", (1.0, .9, .2), (x, F + .55, 9.05))
p.box("Wood", (W, .8, 1.15), (0, F + .55, 9.72), grain=0)
p.box("Wood", (W + .1, .95, .16), (0, F + .52, 9.2))
for y, z, h, d in ((.5, 10.38, .18, 1.0), (.46, 10.55, .16, 1.15), (.42, 10.7, .14, 1.3)):
    p.box("Wood", (W + (d - 1) * .6, d, h), (0, F + y, z))
for i in range(35):
    p.box("Wood", (.2, .12, .17), ((i - 17) * .42, F + .08, 10.2), chamfer=False)
for s in (-1, 1):                                              # scrolls that meet in a shell
    p.tube("Wood", [(s * x, F + .4, z) for x, z in spiral(1.7, 11.12, .34, 260, 1.4)], .075, 6)
    p.tube("Wood", [(s * 1.7, F + .4, 10.8), (s * 2.7, F + .4, 10.98), (s * 3.8, F + .4, 10.82), (s * 4.6, F + .4, 10.8)], .08, 6)
    p.lathe("Wood", [(.2, 10.77), (.22, 10.85), (.1, 10.95), (.18, 11.15), (.08, 11.35), (.02, 11.5)], (s * (W / 2 - .55), F + .45, 0), 10, (False, True))
for i in range(-3, 4):
    a = math.radians(i * 24)
    p.leaf("Wood", [(0, F + .32, 10.75), (.5 * math.sin(a), F + .22, 10.75 + .5 * math.cos(a)), (.85 * math.sin(a), F + .3, 10.75 + .85 * math.cos(a))], [.08, .3, .12], .1, (math.cos(a), 0, -math.sin(a)))
# curtains, tied back low; the valance hangs in three swags with tails
for s in (-1, 1):
    n = 34
    out = s * (W / 2 - 1.0)
    rows = []
    for z, inn, deep in ((9.3, 2.7, .2), (7.6, 3.3, .21), (5.9, 4.35, .19), (4.4, 5.3, .13), (3.9, 5.45, .11), (3.2, 5.2, .17), (1.8, 4.9, .23), (TOP + .02, 4.75, .26)):
        rows.append(fold(z, s * inn, out if z > 6 or z < 3 else out - s * .15, F + 1.25, deep, n))
    p.rings("Cloth", rows, 2, chamfer=False)
    p.tube("Brass", [(s * 5.2, F + 1.05, 4.0), (s * 5.7, F + .85, 3.95), (s * 6.4, F + .9, 4.15), (s * 6.75, F + .95, 4.45)], .09, 6)
    p.lathe("Brass", [(.06, 3.95), (.16, 3.82), (.08, 3.68), (.17, 3.55), (.2, 2.75)], (s * 5.75, F + .75, 0), 10, (True, True))
def swag(x0, x1, drop):
    n, rows = 17, []
    for j in range(7):
        t = j / 6
        rows.append([(x0 + (x1 - x0) * i / (n - 1), F + .12 - .16 * math.sin(math.pi * i / (n - 1)) * (.4 + t) - .07 * (j % 2), 9.75 - (.1 + drop * t) * math.sin(math.pi * i / (n - 1)) ** .8 - .28 * t) for i in range(n)])
    p.rings("Cloth", [r + [(x, y + .06, z) for x, y, z in r[::-1]] for r in rows], 2, chamfer=False)
    low = rows[-1]
    p.tube("Brass", low, .045, 4)
    for x, y, z in low[1:-1]:
        p.box("Brass", (.07, .05, .22), (x, y, z - .12), chamfer=False)
for x0, x1, drop in ((-6.6, -2.2, 1.0), (-2.35, 2.35, 1.2), (2.2, 6.6, 1.0)):
    swag(x0, x1, drop)
for x in (-2.28, 2.28, -6.4, 6.4):
    for k, h in ((-.22, 1.5), (0, 1.9), (.22, 1.5)):
        p.rings("Cloth", [[(x + k + a * w, F - .02 + b * .09 - .03 * (k == 0), z) for a, b in ring(1, 4)] for z, w in ((9.75, .1), (9.75 - h * .5, .15), (9.75 - h, .2))], 2, chamfer=False)
    p.lathe("Brass", [(.02, 9.98), (.2, 9.9), (.26, 9.75), (.2, 9.6), (.02, 9.52)], (x, F - .02, 0), 10)
# strings of beads across the opening, with drops
for x0, x1, z, drop, y in ((-4.6, 1.2, 8.6, 1.0, F + 1.7), (-1.4, 4.6, 8.65, .85, F + 1.9), (-3.4, 3.4, 8.7, .6, F + 2.2)):
    n = 26
    for i in range(n + 1):
        t = i / n
        q = (x0 + (x1 - x0) * t, y, z - drop * (1 - (2 * t - 1) ** 2))
        k = .07 if i % 3 else .1
        p.rings("Brass" if i % 3 else "Copper", [[(q[0] + r * a, q[1] + r * b, q[2] + z) for a, b in ((1, 0), (0, 1), (-1, 0), (0, -1))] for r, z in ((.01, -k), (k, 0), (.01, k))], 2, chamfer=False)
for x, long, y in ((3.1, 1.7, F + 1.6), (-3.2, 1.4, F + 1.7), (2.3, 1.0, F + 2.1), (-2.2, .9, F + 2.1)):
    p.tube("Brass", [(x, y, 9.2), (x, y, 8.6)], .015, 3)
    k = int(long / .16)
    for i in range(k):
        r = .2 * math.sin(math.pi * (i + 1) / (k + 1)) + .05
        for j in range(5):
            a = 2 * math.pi * (j + .5 * (i % 2)) / 5
            u, w = x + r * math.cos(a), y + r * math.sin(a)
            p.rings("Enamel", [[(u + e * f, w + e * g, 8.55 - i * .16 + z) for f, g in ((1, 0), (0, 1), (-1, 0), (0, -1))] for e, z in ((.006, .1), (.05, .02), (.006, -.11))], 2, chamfer=False)
p.save(pixels=2048)
