"""Great cask lying on a cradle (cask: Poly Haven wine_barrel_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("cradle", tile=3)
for y in (-1.7, 1.7):
    p.extrude("Planks", [(-2.3, 0), (2.3, 0), (2.3, 1.3)] + [(2.42 * math.cos(math.radians(t)), 3.05 + 2.42 * math.sin(math.radians(t))) for t in range(-42, -139, -8)] + [(-2.3, 1.3)], "y", y - .22, y + .22)
for x in (-1.9, 1.9):
    p.box("Planks", (.35, 4.4, .4), (x, 0, .22))
a = Adopt("wineCask")
a.take("wine_barrel_01/light.glb", w=5, d=6, h=5, at=(0, 0, .55), tilt=90, faces=9999, tone=(.9, .7))
a.kit(p)
a.save()
