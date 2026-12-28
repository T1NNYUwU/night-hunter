"""Room door case, opening 8 x 11, the same on both sides."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Doorway")
for f in (0, 180):
    p.m = turn("Z", f)
    for s in (-1, 1):
        x = s * 4.5
        p.box("Wood", (1, .3, 9.9), (x, -.78, 6.0))
        p.box("Wood", (1.1, .4, 1.1), (x, -.78, .55))
        p.box("Wood", (.55, .1, 8.8), (x, -.95, 6.1))
        for k in (-.12, .12):
            p.box("Wood", (.07, .06, 8.2), (x + k, -1.0, 6.1))
        p.box("Wood", (1.1, .4, .2), (x, -.78, 1.15))
        p.box("Wood", (1.06, .38, 1.06), (x, -.78, 11.5))
        p.m = turn("Z", f) @ move(x, -.96, 11.5) @ turn("X", 90)
        p.lathe("Wood", [(.4, 0), (.4, .05), (.3, .06), (.24, .02), (.15, .05), (.08, .1)], (0, 0, 0), 14, (False, True))
        p.m = turn("Z", f)
    p.box("Wood", (8, .3, .9), (0, -.78, 11.45))
    p.box("Wood", (7.4, .1, .5), (0, -.96, 11.45))
    for s in (-1, 1):
        p.tube("Wood", [(x, -1.0, z) for x, z in spiral(s * .62, 11.42, .2, 90, s * 1.3)][::-1] + [(s * 1.2, -1.0, 11.6), (s * 2.0, -1.0, 11.4), (s * 2.7, -1.0, 11.5)], .055, 6)
    p.ball("Brass", (.5, .2, .56), (0, -1.0, 11.45))
p.m = None
for s in (-1, 1):
    p.box("Wood", (.5, 1.3, 11), (s * 4.25, 0, 5.5))
p.box("Wood", (9, 1.3, .5), (0, 0, 11.25))
p.box("Wood", (10.4, 2.0, .18), (0, 0, 12.1))
for i in range(27):
    for y in (-.96, .96):
        p.box("Wood", (.2, .14, .16), ((i - 13) * .375, y, 12.24), chamfer=False)
p.box("Wood", (11, 2.3, .22), (0, 0, 12.4))
p.save(size=(11, 12.5, 2.3))
