"""Straight flight: 14 steps of 1, 20 long, 9 wide (scale X for the narrow one). Origin at the foot, going up to the back."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import soffit, steps
p = Piece("StairStraight", tile=4)
RUN = 20 / 14
at = lambda t, off: (off, t * RUN)
under = lambda t: t - .9
steps(p, at, 14, 4.5, 3.2, under)
for s in (-1, 1):
    x = s * 4.6
    side = [(-.15, 0), (1.86, 0), (20, 12.7), (20, 14.05), (18.36, 14.05), (-.15, 1.1)]
    p.extrude("Marble", side, "x", x - .2, x + .2)
    p.extrude("Stone", [(a, b - .05) for a, b in ((.4, .35), (1.9, .4), (19.7, 12.86), (19.7, 13.7), (18.3, 13.7), (.4, 1.15))], "x", x + s * .18, x + s * .24)
soffit(p, at, [i * 14 / 12 for i in range(13)], 4.45, lambda t: t - 1.0, 14)
p.save(size=None, pixels=2048)
