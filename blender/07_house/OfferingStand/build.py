"""Stand for an offering before the lion: fluted marble column on a black plinth, bronze leaves, a velvet cushion in a brass dish.
The cushion's top is 3.15 above the floor."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("OfferingStand", tile=1.6)
p.box("NightMarble", (1.9, 1.9, .2), (0, 0, .1))
p.box("NightMarble", (1.66, 1.66, .2), (0, 0, .3))
p.lathe("OldMarble", [(.76, .4), (.8, .46), (.76, .54), (.64, .57), (.61, .63), (.66, .69), (.64, .75), (.52, .78)], (0, 0, 0), 16)
p.flutes("OldMarble", .52, .76, 2.12, (0, 0), 16, .45)
p.lathe("Brass", [(.46, 2.08), (.52, 2.12), (.52, 2.18), (.46, 2.22)], (0, 0, 0), 16)
p.lathe("OldMarble", [(.45, 2.2), (.47, 2.36), (.56, 2.52), (.72, 2.64)], (0, 0, 0), 16)
for i in range(10):                                     # bronze leaves curling out of the collar
    a = i * math.pi / 5
    c, s = math.cos(a), math.sin(a)
    p.leaf("Brass", [(r * c, r * s, z) for r, z in ((.48, 2.18), (.49, 2.3), (.54, 2.42), (.64, 2.54), (.75, 2.58), (.8, 2.52))], [.2, .3, .31, .27, .2, .1], .05, (-s, c, 0))
p.box("OldMarble", (1.62, 1.62, .1), (0, 0, 2.69))
p.box("Brass", (1.66, 1.66, .05), (0, 0, 2.765))
p.box("NightMarble", (1.74, 1.74, .13), (0, 0, 2.855))
for i in range(4):                                      # a swag and a stud on every side
    p.m = turn("Z", i * 90)
    p.tube("Brass", [(-.68, -.88, 2.86), (-.35, -.9, 2.835), (0, -.9, 2.828), (.35, -.9, 2.835), (.68, -.88, 2.86)], .025, 3)
    p.ball("Brass", (.12, .08, .12), (0, -.89, 2.86), 6, 4)
p.m = None
p.lathe("Brass", [(.42, 2.92), (.58, 2.94), (.72, 3.04), (.76, 3.1), (.73, 3.12), (.68, 3.06), (.6, 3.0)], (0, 0, 0), 18)
p.lathe("Cloth", [(.62, 2.97), (.66, 3.03), (.6, 3.1), (.4, 3.14), (.1, 3.15)], (0, 0, 0), 18, (False, True))
p.save(size=(1.9, 3.15, 1.9))
