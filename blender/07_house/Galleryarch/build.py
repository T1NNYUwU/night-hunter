"""Carved half-round arch between two gallery posts, 7.6 wide. Origin at the springing line."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Galleryarch", fine=.5)
R = 3.8
p.hoop("Wood", R, R + .55, -.4, .4, (0, 0), 0, 180, 40)
for f in (0, 180):
    p.m = turn("Z", f)
    p.hoop("Wood", R + .02, R + .14, -.52, -.38, (0, 0), 0, 180, 40)
    p.hoop("Wood", R + .4, R + .6, -.55, -.38, (0, 0), 0, 180, 40)
    for i in range(29):
        a = math.radians(3 + i * 174 / 28)
        if abs(i - 14) > 1:
            p.m = turn("Z", f) @ move((R + .27) * math.cos(a), -.42, (R + .27) * math.sin(a)) @ turn("Y", 90 - math.degrees(a))
            p.ball("Wood", (.2, .12, .3), (0, 0, 0), 6, 4)
p.m = None
p.rings("Wood", [[(a * w, y, z) for a, z, w in ((-1, R - .15, .28), (1, R - .15, .28), (1, R + .85, .42), (-1, R + .85, .42))] for y in (-.6, .6)], 2)
for f in (-1, 1):
    p.ball("Brass", (.4, .14, .5), (0, f * .6, R + .38))
for s in (-1, 1):
    p.box("Wood", (.7, 1.1, .2), (s * (R + .27), 0, .1))
p.save(floor=False)
