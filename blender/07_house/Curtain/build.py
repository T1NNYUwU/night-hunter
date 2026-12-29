"""Curtains for a small window: CurtainLeft, CurtainRight and Rod with its pelmet. Origin on the floor under the window."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Curtain")
top, w = 12.45, 5
p.part("Rod", (0, 0, top))
p.tube("Brass", [(-(w + 5) / 2, 0, top), ((w + 5) / 2, 0, top)], .11, 8)
for s in (-1, 1):
    p.m = move(s * (w + 5) / 2, 0, top) @ turn("Y", s * 90)
    p.lathe("Brass", [(.11, 0), (.2, .04), (.12, .1), (.2, .2), (.13, .28), (.02, .3)], (0, 0, 0), 10, (False, True))
    p.m = None
    p.tube("Brass", [(s * (w / 2 + 1), 0, top), (s * (w / 2 + 1), .95, top - .1)], .07, 6)
n = 41
def fold(z, x0, x1, deep, k):
    a = [(x0 + (x1 - x0) * i / (n - 1), -.18 + deep * math.cos(i * math.pi / 4) + .05 * math.sin(i * 1.7 + k), z) for i in range(n)]
    return a + [(x, y + .07, q) for x, y, q in a[::-1]]
W = w / 2 + 2.4
drop = [[(x, y - .18, (top + .1 if j == 0 else top - .55 if j == 1 else top - .95 - .28 * abs(math.sin(i * math.pi / 10)) if i < n else z)) for i, (x, y, z) in enumerate(fold(0, -W, W, .06, 0))] for j in range(3)]
for r in drop[2:]:
    for i in range(n):
        r[2 * n - 1 - i] = (r[2 * n - 1 - i][0], r[2 * n - 1 - i][1], r[i][2])
for j, r in enumerate(drop[:2]):
    for i in range(n):
        r[2 * n - 1 - i] = (r[2 * n - 1 - i][0], r[2 * n - 1 - i][1], r[i][2])
p.rings("Cloth", drop, 2, chamfer=False)
for i in range(11):
    x = -W + W * 2 * i / 10
    p.lathe("Brass", [(.05, top - 1.02), (.07, top - 1.1), (.03, top - 1.16), (.07, top - 1.4)], (x, -.32, 0), 6, (True, True))
for s, name in ((1, "CurtainLeft"), (-1, "CurtainRight")):
    x = s * (w / 2 + 1.1)
    p.part(name, (x, 0, top))
    inn, out = x - s * 1.1, x + s * 1.1
    tie = 4.4
    rows = [fold(z, a, out, d, z) for z, a, d in ((top, inn, .16), (9.5, inn, .17), (6.6, inn + s * .5, .15), (tie, x + s * .3, .1), (3.0, inn + s * .75, .15), (.3, inn + s * .4, .2))]
    p.rings("Cloth", rows, 2, chamfer=False)
    p.tube("Brass", [(x + s * .2, -.42, tie - .1), (x + s * .75, -.44, tie - .18), (x + s * 1.15, -.1, tie + .1)], .06, 6)
    p.lathe("Brass", [(.05, tie - .2), (.11, tie - .3), (.06, tie - .42), (.12, tie - .95)], (x + s * .7, -.46, 0), 8, (True, True))
p.save(floor=False)
