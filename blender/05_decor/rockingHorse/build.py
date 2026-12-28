"""Rearing horse on rockers (horse: Poly Haven horse_statue_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("rockers", tile=2)
for y in (-.5, .5):
    path = [(2.05 * math.sin(math.radians(t)) * 1.0, y, 2.41 - 2.3 * math.cos(math.radians(t))) for t in range(-56, 57, 8)]
    p.rings("Wood", [[(x + dx * nx, y + dy, z + dx * nz) for dx, dy in ((-.11, -.07), (.11, -.07), (.11, .07), (-.11, .07))] for (x, _, z), (nx, nz) in zip(path, [(-math.sin(math.radians(t)), math.cos(math.radians(t))) for t in range(-56, 57, 8)])], 0)
for x in (-1.05, 0, 1.05):
    p.box("Wood", (.2, 1.1, .12), (x, 0, .42 if x else .24))
p.box("Wood", (2.5, .8, .12), (0, 0, .54))
a = Adopt("rockingHorse")
a.take("horse_statue_01", h=2.75, at=(.05, 0, .59), drop=("base",), faces=4500, tone=(.42, .6, 1, .86, .7))
a.kit(p, 512)
a.save()
