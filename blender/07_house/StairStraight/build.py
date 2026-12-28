"""Straight flight: 17 steps of 1, 20 long, 9 wide (scale X for the narrow one). Origin at the foot, going up to the back."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import soffit, steps
p = Piece("StairStraight", tile=4)
RUN = 20 / 17
at = lambda t, off: (off, t * RUN)
under = lambda t: t - .9
steps(p, at, 17, 4.5, 3.2, under)
for s in (-1, 1):
    x = s * 4.3
    side = [(-.15, 0), (1.0, 0), (20, 16.0), (20, 17.05), (18.9, 17.05), (-.15, 1.15)]
    p.extrude("Marble", side, "x", x - .2, x + .2)
    p.extrude("Stone", [(a, b - .05) for a, b in ((.4, .45), (1.0, .4), (19.7, 16.1), (19.7, 16.6), (18.8, 16.6), (.4, 1.1))], "x", x + s * .18, x + s * .24)
soffit(p, at, [i * 17 / 12 for i in range(13)], 4.15, lambda t: t - 1.0, 17)
p.save(size=None, pixels=2048)
