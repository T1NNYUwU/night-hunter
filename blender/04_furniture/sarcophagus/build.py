"""Stone tomb of a knight; on the lid lie his sword and weathered shield (Poly Haven antique_estoc and kite_shield, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("sarcophagus", tile=3)
W, H, D = 4, 3.8, 9
p.box("Stone", (W, D, .4), (0, 0, .2))
p.box("Stone", (W - .3, D - .3, .2), (0, 0, .5))
p.box("Stone", (W - .7, D - .7, 1.7), (0, 0, 1.4))
for s in (-1, 1):
    p.m = turn("Z", 90 * s)
    for i in range(5):
        p.extrude("BlackMarble", [((i - 2) * 1.6 + a, b) for a, b in arch(1.0, .7, 1.6, 6)], "y", -(W / 2 - .33), -(W / 2 - .36))
        p.box("Stone", (.26, .2, 1.6), ((i - 2) * 1.6 + .8, -(W / 2 - .3), 1.4))
    p.m = turn("Z", 0 if s < 0 else 180)
    p.extrude("BlackMarble", arch(1.5, .7, 1.5, 8), "y", -(D / 2 - .33), -(D / 2 - .36))
p.m = None
p.box("Stone", (W - .3, D - .3, .2), (0, 0, 2.35))
p.box("Stone", (W, D, .35), (0, 0, 2.62))
p.box("Stone", (W - .5, D - .5, .15), (0, 0, 2.87))
a = Adopt("sarcophagus")
a.take("antique_estoc", d=7.4, w=1.75, h=.3, tilt=-90, at=(0, -.1, 2.9), faces=900, tone=(.75, .05))
a.take("kite_shield", w=2.3, d=3.7, h=.55, tilt=-90, at=(0, 1.2, 2.82), faces=2300, tone=(.5, .1))
a.kit(p)
a.save()
