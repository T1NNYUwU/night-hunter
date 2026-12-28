"""Room door, 7.04 x 10.5. Turns on the hinge at x = 0; mirror it for doors that hang on the other side."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Leaf")
W, H = 7.04, 10.5
p.box("Wood", (W, .4, H), (W / 2, 0, H / 2))
for f in (0, 180):
    p.m = move(W / 2, 0, 0) @ turn("Z", f)
    p.box("Wood", (W - .1, .1, .7), (0, -.22, .4))
    for s in (-1, 1):
        p.door(2.7, 2.5, (s * 1.65, -.2, 2.2), 0, "Wood", "Planks", .05)
        p.door(2.7, 1.0, (s * 1.65, -.2, 4.7), 0, "Wood", "Planks", .05)
        p.extrude("Wood", [(s * 1.65 + a, b) for a, b in arch(2.7, 5.6, 8.6, 10, 1.3)], "y", -.27, -.2)
        p.extrude("Planks", [(s * 1.65 + a, b) for a, b in arch(2.1, 5.9, 8.5, 10, 1.0)], "y", -.31, -.26)
        p.extrude("Wood", [(s * 1.65 + a, b) for a, b in arch(1.5, 6.2, 8.4, 10, .7)], "y", -.33, -.3)
    side = 1 if f == 0 else -1
    x = side * (W / 2 - .42)
    p.box("Brass", (.36, .06, 1.3), (x, -.24, 4.65))
    p.box("Void", (.07, .03, .2), (x, -.265, 4.3), chamfer=False)
    p.m = p.m @ move(x, -.26, 4.8) @ turn("X", 90)
    p.lathe("Brass", [(.14, 0), (.12, .03), (.06, .05), (.06, .13), (.13, .17), (.16, .23), (.12, .29), (.03, .31)], (0, 0, 0), 12, (False, True))
p.m = None
for z in (1.3, 5.3, 9.3):
    p.lathe("Brass", [(.03, z - .42), (.09, z - .36), (.09, z + .36), (.03, z + .42)], (.02, -.24, 0), 8, (True, True))
p.save(size=None)
