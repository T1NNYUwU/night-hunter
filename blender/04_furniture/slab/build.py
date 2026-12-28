"""Mortuary table: stained steel, a drain, straps."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("slab", tile=3)
W, H, D = 4, 3.2, 8
p.box("Iron", (1.2, 4.4, .2), (0, 0, .1))
p.lathe("Iron", [(.5, .2), (.32, .5), (.32, 2.3), (.6, 2.7)], (0, 0, 0), 10)
p.box("Steel", (W, D, .16), (0, 0, 2.86))
for s in (-1, 1):
    p.box("Steel", (.14, D, .3), (s * (W / 2 - .07), 0, 3.05))
    p.box("Steel", (W, .14, .3), (0, s * (D / 2 - .07), 3.05))
p.lathe("Void", [(.2, 2.945), (.2, 2.95)], (0, -2.8, 0), 8, (False, True))
p.box("Rust", (.5, 3.4, .012), (.1, -1.2, 2.948))
p.box("Rust", (1.1, .9, .014), (-.3, .8, 2.948), rot=(0, 0, 25))
for y in (-1.6, 1.4):
    for s in (-1, 1):
        p.box("Leather", (.06, .3, .9), (s * (W / 2 + .0), y, 2.8))
    p.box("Leather", (1.5, .3, .05), (-1.2, y, 3.0), rot=(0, 0, 8))
p.box("Wood", (1.0, .6, .3), (0, 3.2, 3.05))
p.save(size=(W, H, D))
