"""Victorian closet: patterned bowl, wooden seat, low cistern."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("toilet", tile=2)
W, H, D = 1.4, 2.7, 1.9
p.rings("Enamel", [[(a, -.2 + y + b, z) for a, b in ring(rx, 10, 0, ry)] for z, rx, ry, y in ((0, .4, .55, .1), (.12, .36, .5, .1), (.5, .25, .36, .1), (.95, .5, .6, 0), (1.18, .56, .68, 0))], 2, (False, False))
p.rings("Wood", [[(a, -.2 + b, z) for a, b in ring(rx, 10, 0, ry)] for z, rx, ry in ((1.18, .6, .72), (1.3, .6, .72), (1.3, .38, .48), (1.1, .34, .44))], 2, (False, False))
p.lathe("Void", [(.37, 1.12), (.3, 1.05)], (0, -.2, 0), 10, (False, True), inside=True)
p.box("Enamel", (.5, .5, 1.5), (0, .6, .75))
p.box("Enamel", (W - .1, .55, 1.1), (0, D / 2 - .29, 1.95))
p.box("Wood", (W, .62, .12), (0, D / 2 - .31, 2.55))
p.lathe("Brass", [(.08, 2.6), (.1, 2.66), (.02, 2.7)], (0, D / 2 - .3, 0), 6, (False, True))
p.box("Brass", (.34, .07, .08), (.4, D / 2 - .6, 2.3))
p.save(size=(W, H, D), pixels=512)
