"""Room door, 5.04 x 7.68, 0.4 thick, the same on both faces. Turns on the hinge at x = 0: turn it half round for the other jamb."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Leaf")
W, H = 5.04, 7.68
p.box("Wood", (W, .26, H), (W / 2, 0, H / 2))
for f in (0, 180):
    p.m = move(W / 2, 0, 0) @ turn("Z", f)
    p.box("Wood", (W - .1, .06, .55), (0, -.15, .32))
    for s in (-1, 1):
        x = s * 1.16
        p.door(1.9, 1.75, (x, -.12, 1.62), 0, "Wood", "Planks", .04)
        p.door(1.9, .7, (x, -.12, 3.05), 0, "Wood", "Planks", .04)
        for mat, w, lo, hi, rise, y0, y1 in (("Wood", 1.9, 3.7, 6.2, .9, -.17, -.12), ("Planks", 1.5, 3.9, 6.15, .7, -.19, -.16), ("Wood", 1.05, 4.12, 6.1, .5, -.205, -.18)):
            p.extrude(mat, [(x + a, b) for a, b in arch(w, lo, hi, 10, rise)], "y", y0, y1)
    x = (1 if f == 0 else -1) * (W / 2 - .36)
    p.box("Brass", (.28, .05, 1.0), (x, -.2, 3.5))
    p.box("Void", (.06, .03, .16), (x, -.22, 3.22), chamfer=False)
    p.m = p.m @ move(x, -.21, 3.68) @ turn("X", 90)
    p.lathe("Brass", [(.12, 0), (.1, .03), (.05, .05), (.05, .12), (.11, .15), (.14, .2), (.1, .26), (.03, .28)], (0, 0, 0), 12, (False, True))
p.m = None
for z in (1.0, 3.9, 6.8):
    for y in (-.16, .16):
        p.lathe("Brass", [(.02, z - .3), (.06, z - .26), (.06, z + .26), (.02, z + .3)], (.05, y, 0), 8, (True, True))
p.save(size=None)
