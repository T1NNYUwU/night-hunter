"""Claw-foot tub, enamel stained by water that ran rust-red."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("bathtub", tile=2.5)
W, H, D = 5.6, 2.1, 3.0
n = 16
def oval(rx, ry, z):
    return [(a, b, z) for a, b in ring(rx, n, 0, ry)]
a, b = W / 2, D / 2
p.rings("Iron", [oval(a * .66, b * .55, .4), oval(a * .86, b * .82, .8), oval(a * .95, b * .94, 1.8)], 2, (True, False))
p.rings("Enamel", [oval(a * .95, b * .94, 1.8), oval(a - .03, b - .03, 1.88), oval(a, b, 1.95), oval(a - .05, b - .05, 2.02), oval(a * .9, b * .86, 1.95), oval(a * .82, b * .76, 1.4)], 2, (False, False), inside=True)
p.rings("Rust", [oval(a * .82, b * .76, 1.4), oval(a * .1, b * .1, 1.36)], 2, (False, True))
for s in (-1, 1):
    for t in (-1, 1):
        x, y = s * a * .6, t * b * .5
        p.tube("Brass", [(x, y, .75), (x + s * .18, y + t * .18, .45), (x + s * .05, y + t * .05, .12)], .12, 5, .08)
        p.ball("Brass", (.34, .34, .26), (x + s * .06, y + t * .06, .13), 6, 4)
p.tube("Brass", [(a * .8, 0, 1.75), (a * .8, 0, 2.0), (a * .62, 0, 2.04), (a * .58, 0, 1.9)], .06, 5)
p.save(size=(W, H, D))
