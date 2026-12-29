"""Room door case, opening 6 x 8.2, the same on both sides."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Doorway")
W, H = 6, 8.2
for f in (0, 180):
    p.m = turn("Z", f)
    for s in (-1, 1):
        x = s * (W / 2 + .5)
        p.box("Wood", (1, .3, H - 1.1), (x, -.78, (H + 1.1) / 2))
        p.box("Wood", (1.1, .4, 1.1), (x, -.78, .55))
        p.box("Wood", (.55, .1, H - 2.2), (x, -.95, (H + 1.2) / 2))
        for k in (-.12, .12):
            p.box("Wood", (.07, .06, H - 2.8), (x + k, -1.0, (H + 1.2) / 2))
        p.box("Wood", (1.1, .4, .2), (x, -.78, 1.15))
        p.box("Wood", (1.06, .38, .96), (x, -.78, H + .45))
        p.m = turn("Z", f) @ move(x, -.96, H + .45) @ turn("X", 90)
        p.lathe("Wood", [(.36, 0), (.36, .05), (.27, .06), (.22, .02), (.14, .05), (.08, .1)], (0, 0, 0), 14, (False, True))
        p.m = turn("Z", f)
    p.box("Wood", (W, .3, .8), (0, -.78, H + .42))
    p.box("Wood", (W - .6, .1, .44), (0, -.96, H + .42))
    for s in (-1, 1):
        p.tube("Wood", [(x, -1.0, z) for x, z in spiral(s * .56, H + .4, .17, 90, s * 1.3)][::-1] + [(s * 1.0, -1.0, H + .54), (s * 1.6, -1.0, H + .38), (s * 2.1, -1.0, H + .46)], .05, 6)
    p.ball("Brass", (.44, .2, .5), (0, -1.0, H + .42))
p.m = None
for s in (-1, 1):
    p.box("Wood", (.5, 1.3, H), (s * (W / 2 - .25), 0, H / 2))
p.box("Wood", (W, 1.3, .5), (0, 0, H - .25))
p.box("Wood", (W + 2.3, 2.0, .16), (0, 0, H + .98))
n = 20
for i in range(n):
    for y in (-.96, .96):
        p.box("Wood", (.2, .14, .14), ((i - (n - 1) / 2) * (W + 1.9) / (n - 1), y, H + 1.12), chamfer=False)
p.box("Wood", (W + 2.8, 2.3, .2), (0, 0, H + 1.28))
p.save(size=(W + 2.8, H + 1.38, 2.3))
