"""Round table under a cloth that stops just short of the floor. Cloth is a part of its own."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("HideTable", tile=3)
R = 3.3
p.lathe("Wood", [(R - .1, 2.8), (R, 2.86), (R, 2.98)], (0, 0, 0), 16, (True, True))
for i in range(4):
    a = math.radians(45 + 90 * i)
    p.leg(2.2 * math.cos(a), 2.2 * math.sin(a), 2.82, .3)
for a in (45, 135):
    p.box("Wood", (4.4, .14, .16), (0, 0, .57), rot=(0, 0, a))
p.part("Cloth", (0, 0, 3))
n = 96
def skirt(r, z, wave):
    return [((r + wave * math.cos(i * math.pi / 3)) * math.cos(2 * math.pi * i / n), (r + wave * math.cos(i * math.pi / 3)) * math.sin(2 * math.pi * i / n), z) for i in range(n)]
p.rings("Cloth", [skirt(R - .15, 3.1, 0), skirt(R + .05, 3.04, 0), skirt(R + .1, 2.6, .05), skirt(R + .16, .6, .12)], 2, (True, False))
p.rings("Cloth", [skirt(R + .08, .6, .12), skirt(R + .02, 2.6, .05), skirt(R - .06, 2.98, 0)], 2, (False, False), inside=True)   # inside of the cloth, seen when hiding
p.rings("Brass", [skirt(R + .19, .62, .12), skirt(R + .185, .74, .12)], 2, (False, False))
p.save()
