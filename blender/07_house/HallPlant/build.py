"""Broad-leaved plant in a black marble urn (plant: Poly Haven anthurium_botany_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("urn", tile=1.8)
p.box("NightMarble", (1.5, 1.5, .24), (0, 0, .12))
p.lathe("NightMarble", [(.62, .24), (.6, .34), (.36, .46), (.3, .62), (.36, .74)], (0, 0, 0), 16)
p.lathe("Brass", [(.35, .72), (.42, .76), (.35, .8)], (0, 0, 0), 16)
p.lathe("NightMarble", [(.35, .78), (.68, .95), (.88, 1.3), (.86, 1.7), (.74, 1.95), (.76, 2.02)], (0, 0, 0), 18)
p.lathe("Brass", [(.76, 2.0), (.95, 2.06), (.98, 2.14), (.92, 2.18), (.8, 2.14)], (0, 0, 0), 18)
p.lathe("Dead", [(.82, 2.06), (.4, 2.12), (.02, 2.14)], (0, 0, 0), 14)
for s in (-1, 1):                                        # scroll handles
    p.tube("Brass", [(s * .8, 0, 1.2), (s * 1.0, 0, 1.24), (s * 1.13, 0, 1.38), (s * 1.16, 0, 1.56), (s * 1.1, 0, 1.76), (s * .98, 0, 1.9), (s * .84, 0, 2.05)], .05, 4)
a = Adopt("HallPlant")
a.part("Leaves")
a.take("anthurium_botany_01", only=["01_a"], h=2.7, at=(0, 0, 2.0), faces=2600, tone=(1.05, .7))
a.take("anthurium_botany_01", only=["01_b"], h=2.1, at=(.1, .15, 2.0), spin=70, faces=1600, tone=(1.05, .7))
a.part("HallPlant")
a.kit(p, 1024)
a.save()
