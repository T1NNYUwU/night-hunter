"""Wrought-iron railing panel: paired scrolls round a lyre, collars of brass."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Asset_IronPanel", tile=2, fine=.8)
W, H = 5, 4.5
for z in (.07, H - .07):
    p.box("Iron", (W, .22, .14), (0, 0, z))
    p.box("Iron", (W, .14, .08), (0, 0, z + (.24 if z < 1 else -.24)))
for s in (-1, 1):
    p.box("Iron", (.14, .22, H - .1), (s * (W / 2 - .07), 0, H / 2))
    for z, d in ((1.18, 1), (H - 1.18, -1)):
        p.tube("Iron", [(x, 0, q) for x, q in spiral(s * 1.55, z, .68, 90 if d > 0 else -90, -s * d * 1.6, 26)], .06, 6, .04)
        p.ball("Brass", (.2, .16, .2), (s * 1.55, 0, z))
        p.tube("Iron", [(x, 0, q) for x, q in spiral(s * .52, z - d * .3, .4, 0 if s < 0 else 180, s * d * 1.4, 22)], .05, 6, .035)
    p.tube("Iron", [(s * .92, 0, 1.05), (s * .55, 0, 1.75), (s * .2, 0, H / 2), (s * .55, 0, H - 1.75), (s * .92, 0, H - 1.05)], .06, 6)
    p.tube("Iron", [(s * 2.25, 0, 1.1), (s * 1.75, 0, 1.95), (s * 1.35, 0, H / 2), (s * 1.75, 0, H - 1.95), (s * 2.25, 0, H - 1.1)], .055, 6)
    p.tube("Iron", [(s * .2, 0, H / 2), (s * 1.35, 0, H / 2)], .045, 6)
    p.ball("Brass", (.22, .2, .3), (s * 1.35, 0, H / 2))
    p.ball("Brass", (.2, .2, .3), (s * .2, 0, H / 2))
p.tube("Iron", [(0, 0, .3), (0, 0, H - .3)], .05, 6)
for i in range(8):
    p.m = move(0, -.05, H / 2) @ turn("Y", i * 45)
    p.ball("Brass", (.13, .09, .3), (0, 0, .2), 6, 4)
p.m = None
p.save(size=(W, H, .22))
