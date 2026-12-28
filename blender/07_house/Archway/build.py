"""Open passage, 12 wide and 12.5 high: marble half-columns and a carved header."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import capital
p = Piece("Archway", tile=4, fine=.4)
for s in (-1, 1):
    x = s * 6.6
    p.box("Stone", (1.2, 1.4, 12.5), (x, 0, 6.25))
    for f in (0, 180):
        p.m = turn("Z", f)
        p.box("Stone", (1.2, .3, 1.5), (s * 6.6, -.78, .75))
        p.lathe("Marble", [(.5, 1.5), (.54, 1.62), (.46, 1.72), (.5, 1.82), (.42, 1.95)], (s * 6.6, -.55, 0), 14)
        p.m = None
        y = -.55 if f == 0 else .55
        p.flutes("Marble", .42, 1.95, 10.8, (x, y), 14, .37)
        capital(p, "Marble", .37, 10.8, 12.2, (x, y))
        p.box("Stone", (1.2, .4, .3), (x, -.72 if f == 0 else .72, 12.35))
p.box("Stone", (14.4, 1.6, .8), (0, 0, 12.9))
p.box("Stone", (14.6, 2.0, .2), (0, 0, 13.4))
for f in (0, 180):
    p.m = turn("Z", f)
    for i in range(27):
        p.box("Stone", (.26, .16, .22), ((i - 13) * .5, -.88, 13.2), chamfer=False)
    for i in range(-5, 6):
        if i:
            p.m = turn("Z", f) @ move(i * 1.15, -.8, 12.88) @ turn("X", 90)
            p.lathe("Stone", [(.26, 0), (.26, .05), (.18, .07), (.13, .03), (.06, .09)], (0, 0, 0), 12, (False, True))
p.m = None
p.box("Stone", (15, 2.3, .35), (0, 0, 13.67))
p.rings("Stone", [[(a * w, y, z) for a, z, w in ((-1, 12.5, .42), (1, 12.5, .42), (1, 14.1, .62), (-1, 14.1, .62))] for y in (-1.2, 1.2)], 2)
p.save(size=None)
