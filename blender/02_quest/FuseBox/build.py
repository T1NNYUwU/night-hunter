"""Rusty fuse cupboard with its door ajar and a red lamp on top. Hung by its middle (Poly Haven power_box_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("FuseBox", tile=1)
p.lathe("Iron", [(.17, 1.0), (.17, 1.06), (.1, 1.08), (.1, 1.12)], (0, -.02, 0), 20, (False, True))
p.part("Lamp", (0, -.02, 1.2))
p.lathe("GlowRed", [(.1, 1.1), (.115, 1.2), (.08, 1.28), (.02, 1.31)], (0, -.02, 0), 20, (True, True))
a = Adopt("FuseBox")
a.take("power_box_01", w=1.8, d=1.5, h=2.1, at=(0, -.6, -1.1), faces=7500, tone=(.42, .5, 1, .9, .8))
a.kit(p, 512)
a.save(floor=False)
