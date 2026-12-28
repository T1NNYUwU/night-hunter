"""The hall's memorial column. The game makes it 1.6 times wider. CapitalTop 9.5, ShaftRadius 0.62."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import capital
p = Piece("Asset_MemorialColumn", tile=3)
p.box("BlackMarble", (2.2, 2.2, .35), (0, 0, .175))
p.box("Marble", (1.95, 1.95, .2), (0, 0, .45))
p.box("Marble", (1.7, 1.7, 1.2), (0, 0, 1.1))
for i in range(4):
    p.m = turn("Z", 90 * i)
    p.door(1.4, 1.0, (0, -.83, 1.1), 0, "Marble", "BlackMarble", .04)
p.m = None
p.box("Marble", (1.9, 1.9, .18), (0, 0, 1.78))
p.lathe("Marble", [(.85, 1.87), (.88, 1.98), (.74, 2.08), (.78, 2.2), (.64, 2.32)], (0, 0, 0), 18)
p.flutes("Marble", .62, 2.32, 7.9, (0, 0), 18, .55)
p.lathe("Brass", [(.6, 5.0), (.68, 5.05), (.68, 5.25), (.6, 5.3)], (0, 0, 0), 18)
capital(p, "Marble", .56, 7.9, 9.2, (0, 0), 10)
p.box("Marble", (1.9, 1.9, .3), (0, 0, 9.35))
p.save(size=(2.2, 9.5, 2.2))
