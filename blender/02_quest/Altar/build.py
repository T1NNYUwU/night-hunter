"""The offering altar on its dais. Socket1 to Socket4 light up one by one; AltarPrompt and AltarGlow stay invisible parts in the code. Turn it 180 degrees when placing: its face looks to the front door."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Altar", tile=4)
p.lathe("BlackMarble", [(9, 0), (9, .42), (8.9, .5), (7.3, .5)], (0, 0, 0), 20)
p.lathe("Marble", [(7.2, .5), (7.2, .92), (7.1, 1)], (0, 0, 0), 20, (False, True))
for r, z in ((8.2, .5), (6.4, 1)):   # ring cut into each step, filled with old brass
    p.lathe("Brass", [(r, z), (r, z + .035), (r + .18, z + .035), (r + .18, z)], (0, 0, 0), 20)
p.box("BlackMarble", (9.6, 3.6, 2.2), (0, 0, 2.4))
p.box("Stone", (10.4, 4.4, .4), (0, 0, 1.2))
p.box("Stone", (10.0, 4.0, .16), (0, 0, 1.48))
p.box("Brass", (10.8, 4.8, .14), (0, 0, 3.55))
p.box("BlackMarble", (10.6, 4.6, .4), (0, 0, 3.8))
for s in (-1, 1):
    for y in (-1.75, 1.75):   # engaged columns at the corners
        p.lathe("Marble", [(.36, 1.5), (.36, 1.7), (.24, 1.8), (.21, 3.1), (.36, 3.3), (.36, 3.5)], (s * 4.75, y, 0), 8)
    p.lathe("Brass", [(.4, 4.0), (.42, 4.08), (.12, 4.18)], (s * 4.8, -1.3, 0), 8)
    p.lathe("Wax", [(.22, 4.1), (.24, 4.3), (.2, 4.9), (.17, 5.8)], (s * 4.8, -1.3, 0), 7, (False, True))
    for i in range(3):
        p.extrude("Stone", [(s * 1.5 * i + a, b) for a, b in arch(1.1, 1.75, 2.7, 6)], "y", 1.78, 1.88)
p.box("Brass", (7.6, .12, 1.5), (0, -1.86, 2.4))
p.box("Cloth", (3.2, 4.9, .06), (0, 0, 4.02))
p.box("Cloth", (3.2, .06, .55), (0, -2.42, 3.75))
p.box("Cloth", (3.2, .06, .55), (0, 2.42, 3.75))
for i in range(4):
    x = -3.45 + i * 2.3
    p.part("Altar")
    p.m = None
    p.lathe("Brass", [(.72, 4.0), (.85, 4.3), (.7, 4.34), (.6, 4.2)], (x, -.2, 0), 8, (False, True))
for i in range(4):
    x = -3.45 + i * 2.3
    p.part(f"Socket{i + 1}", (x, -.2, 4.3))
    p.lathe("GlowRed", [(.62, 4.24), (.5, 4.32)], (x, -.2, 0), 8, (False, True))
p.save()
