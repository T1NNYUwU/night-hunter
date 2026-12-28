"""Cradle with barred sides, a hood of black lace colour, a flat little mattress."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("crib")
W, H, D = 4.1, 3.4, 2.7
for s in (-1, 1):
    for t in (-1, 1):
        p.leg(s * (W / 2 - .15), t * (D / 2 - .15), 1.2, .22)
        p.box("Wood", (.16, .16, 1.6), (s * (W / 2 - .15), t * (D / 2 - .15), 1.95))
        p.lathe("Wood", [(.1, 2.72), (.13, 2.84), (.02, 3.0)], (s * (W / 2 - .15), t * (D / 2 - .15), 0), 6, (False, True))
    for z in (1.25, 2.65):
        p.box("Wood", (W - .3, .12, .14), (0, s * (D / 2 - .15), z))
    for i in range(7):
        p.box("Wood", (.08, .08, 1.3), (-1.5 + i * .5, s * (D / 2 - .15), 1.95))
p.m = turn("Z", 90)
for t in (-1, 1):
    p.extrude("Wood", arch(D - .3, 1.15, 2.7, 8, .7 if t < 0 else .3), "y", t * (W / 2 - .15) - .05, t * (W / 2 - .15) + .05)
p.m = None
p.box("Wood", (W - .4, D - .4, .1), (0, 0, 1.3))
p.box("Linen", (W - .5, D - .5, .25), (0, 0, 1.47))
p.box("Cloth", (W * .55, D - .46, .12), (-.6, 0, 1.6))
p.ball("Linen", (.7, 1.2, .3), (1.3, 0, 1.7), 7, 4)
p.save(size=(W, H, D))
