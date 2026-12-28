"""Bench for the grand piano: a buttoned leather seat on four legs turned like the piano's."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("pianoBench")
W, D, SEAT = 3.6, 1.6, 1.5
p.box("Wood", (W, D, .3), (0, 0, SEAT - .2))
p.box("Wood", (W + .12, D + .12, .07), (0, 0, SEAT - .02))
cushion = [(-W / 2, -D / 2), (W / 2, -D / 2), (W / 2, D / 2), (-W / 2, D / 2)]
for z, k in ((SEAT, 1.0), (SEAT + .1, .985), (SEAT + .18, .94)):   # a padded edge that rounds off
    p.extrude("Leather", [(x * k, y * k) for x, y in cushion], "z", z, z + .12)
for i in range(5):
    for y in (-.38, .38):
        p.ball("Brass", (.09, .09, .05), (-1.3 + i * .65, y, SEAT + .3))
for sx in (-1, 1):
    for sy in (-1, 1):
        x, y = sx * (W / 2 - .2), sy * (D / 2 - .2)
        p.lathe("Wood", [(.07, .14), (.12, .22), (.08, .3), (.1, .42), (.15, .85), (.17, 1.0), (.12, 1.06), (.18, 1.16)], (x, y, 0), 12)
        p.lathe("Brass", [(.07, 0), (.09, .06), (.07, .15)], (x, y, 0), 8, (True, True))
for sx in (-1, 1):   # stretchers
    p.tube("Wood", [(sx * (W / 2 - .2), -(D / 2 - .2), .5), (sx * (W / 2 - .2), D / 2 - .2, .5)], .055, 8)
p.tube("Wood", [(-(W / 2 - .2), 0, .5), (W / 2 - .2, 0, .5)], .055, 8)
p.save(size=None)
