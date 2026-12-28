"""Bronze lion's head on an iron ring with thorns. Origin on the wall, in the middle (head: Poly Haven lion_head, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("ring", tile=1.5)
p.m = turn("X", 90)
p.lathe("Iron", [(1.22, 0), (1.22, .12), (1.1, .18), (1.0, .1), (.98, .05), (.02, .05)], (0, 0, 0), 28, (False, False))
for i in range(16):
    p.m = turn("Y", i * 22.5) @ move(0, -.08, 1.14) @ turn("X", 14)
    p.lathe("Iron", [(.075, 0), (.05, .16), (.004, .36 if i % 2 else .24)], (0, 0, 0), 7, (False, True))
p.m = None
a = Adopt("LionHead")
a.take("lion_head", h=2.1, at=(0, -.5, -1.05), faces=9500, tone=(.9, .8), cut=.2)
a.kit(p)
a.save(floor=False)
