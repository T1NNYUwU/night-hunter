"""Wooden wash tub on a low stand (tub: Poly Haven wooden_bucket_02, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("stand", tile=2)
for y in (-.6, .6):
    p.box("Planks", (2.6, .22, .22), (0, y, 1.25))
for x in (-1, 1):
    p.box("Planks", (.22, 1.7, .2), (x, 0, 1.05))
    for y in (-.7, .7):
        p.box("Planks", (.2, .2, 1.0), (x, y, .5))
    p.box("Planks", (.12, 1.4, .14), (x, 0, .35))
a = Adopt("washtub")
a.take("wooden_bucket_02", w=3.2, d=2.4, h=1.8, at=(0, 0, 1.34), faces=3600, tone=(.55, .7))
a.kit(p, 512)
a.save()
