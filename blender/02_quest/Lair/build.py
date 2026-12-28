"""The ghost's nest: rags, gnawed bones, a skull, a ring of candles."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from clay import Clay
from figures import bone, skull, spot
p = Piece("Lair", tile=2.5)
r = p.rng
for i in range(9):   # crumpled heaps
    a, d = i * 2.4, .3 + i * .24
    n, w, h = 7, r.uniform(1.0, 1.7), r.uniform(.35, .7)
    x, y = d * math.cos(a), d * math.sin(a)
    rows = [[(x + u * r.uniform(.8, 1.15), y + v * r.uniform(.8, 1.15), z * h + r.uniform(0, .07) * (z > 0)) for u, v in ring(w * k, n, a, w * k * .7)] for z, k in ((0, 1), (.55, .8), (1, .3))]
    p.rings("Rag" if i % 3 else "Linen", rows, 0, (False, True))
c = Clay((-3.8, -3.8, -.02), (3.8, 3.8, .3), .02)
for i in range(5):
    a = i * 1.35 + .3
    x, y = 3.0 * math.cos(a), 3.0 * math.sin(a)
    u, v = r.uniform(-.55, .55), r.choice((-1, 1)) * r.uniform(.3, .5)
    bone(c, (x - u, y - v, .09), (x + u, y + v, .09))
p.clay("Wax", c, 1500)
c = Clay((-.42, -.5, 0), (.42, .58, 1.02), .015, spot(1.5, -2.5, .02, .85, 0, 20) @ turn("Y", 8))
skull(c)
p.clay("Wax", c, 2200)
for i in range(8):
    a = i * math.pi / 4
    x, y, h = 4.5 * math.cos(a), 4.5 * math.sin(a), r.uniform(.45, .85)
    p.lathe("Wax", [(.36, 0), (.2, .07), (.15, .12), (.13, h)], (x, y, 0), 7, (False, True))
    p.box("Void", (.03, .03, .12), (x, y, h + .05))
p.save()
