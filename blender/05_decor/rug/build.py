"""Worn carpet, 6 x 9, blood red with a tarnished border and a fringe. Stretch for other sizes."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("rug", tile=3)
W, D = 6, 9
p.box("Rag", (W, D - .5, .05), (0, 0, .025))
x, y = W / 2 - .01, D / 2 - .26
p.sheet("Rug", [(-x, -y, .052), (x, -y, .052), (x, y, .052), (-x, y, .052)], (0, 0, 1))
for s in (-1, 1):
    for i in range(48):
        a = -x + .06 + i * (2 * x - .12) / 47
        p.box("Linen", (.035, .27, .02), (a, s * (D / 2 - .13), .015), rot=(0, 0, p.rng.uniform(-9, 9)), chamfer=False)
p.save(size=None)
