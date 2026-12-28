"""Newel post with panelled sides and a carved pineapple."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Asset_Newel", tile=2, fine=.8)
p.box("Wood", (1.5, 1.5, .5), (0, 0, .25))
p.box("Wood", (1.36, 1.36, .16), (0, 0, .58))
p.box("Wood", (1.15, 1.15, 3.7), (0, 0, 2.5))
for i in range(4):
    p.m = turn("Z", 90 * i)
    p.door(.98, 1.3, (0, -.56, 1.45), thick=.05)
    p.door(.98, 1.9, (0, -.56, 3.2), thick=.05)
    p.flutes("Wood", .1, .7, 4.3, (.56, .56), 7)
p.m = None
p.box("Wood", (1.35, 1.35, .14), (0, 0, 4.42))
p.box("Wood", (1.5, 1.5, .2), (0, 0, 4.58))
p.lathe("Wood", [(.5, 4.68), (.54, 4.76), (.26, 4.86), (.24, 4.94), (.42, 5.1), (.48, 5.35), (.42, 5.7), (.25, 5.98), (.06, 6.12)], (0, 0, 0), 14, (False, True))
for row in range(5):
    z, k = 5.08 + row * .19, (.43, .48, .47, .4, .28)[row]
    for i in range(10):
        p.m = turn("Z", (i + row / 2) * 36) @ move(0, -k, z) @ turn("X", -8 + row * 14)
        p.ball("Wood", (.24, .12, .22), (0, 0, 0), 5, 3)
p.m = None
p.ball("Wood", (.16, .16, .2), (0, 0, 6.11))
p.save(size=(1.5, 6.2, 1.5))
