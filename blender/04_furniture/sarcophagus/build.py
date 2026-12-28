"""Stone tomb; on the lid a lady lies in her mantle, hands together, head on a pillow
(figure: "Tomb effigy of a woman", Migo's Workshop, CC BY 4.0, thinned and toned)."""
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
a.take("../sketchfab/tomb_effigy/light.glb", w=2.95, d=8.2, h=.8, at=(0, 0, 2.93), faces=9999, tone=(.62, .5))
a.kit(p)
a.save()
