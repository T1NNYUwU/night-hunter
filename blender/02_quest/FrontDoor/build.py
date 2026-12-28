"""Oak front door with iron straps in a stone arch (door: Poly Haven large_castle_door, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("DoorFrame", tile=4)
W, H = 10, 13
for s in (-1, 1):
    p.box("Stone", (1.4, 1.8, H - .8), (s * 5.7, 0, H / 2 + .9))
    p.box("Stone", (1.7, 2.1, 1.3), (s * 5.75, 0, .65))
    p.box("Stone", (1.7, 2.1, .5), (s * 5.75, 0, H - .1))
p.box("Stone", (13.6, 2, 1.2), (0, 0, H + .75))
p.box("Stone", (14.0, 2.3, .35), (0, 0, H + 1.5))
p.rings("Stone", [[(b * w, y, z) for b, z, w in ((-1, H - .1, .55), (1, H - .1, .55), (1, H + 2, .85), (-1, H + 2, .85))] for y in (-1.2, 1.2)], 2)
a = Adopt("FrontDoor")
q = dict(w=10.1, d=1.5, h=13.1, whole=True, tone=(.55, .7))
a.part("DoorSlab", (0, 0, 6.5))
a.take("large_castle_door", only=("left", "right"), faces=6500, **q)
a.part("DoorFrame")
a.take("large_castle_door", only=("frame",), faces=880, **q)
a.kit(p)
a.save()
