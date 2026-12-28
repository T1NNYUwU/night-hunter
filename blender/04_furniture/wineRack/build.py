"""Shelves of specimen jars, cloudy glass over things best left alone."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("wineRack", fine=.6)
W, H, D = 8.1, 6.3, 1.8
for x in (-1, -.33, .33, 1):
    p.box("Planks", (.18, D, H), (x * (W / 2 - .09), 0, H / 2))
p.box("Planks", (W - .1, .08, H - .3), (0, D / 2 - .08, H / 2))
levels = (.35, 1.85, 3.35, 4.85)
for z in levels + (H - .1,):
    p.box("Planks", (W - .05, D - .05, .13), (0, 0, z - .065 if z < 6 else z))
jars = []
for z in levels:
    for bay in (-1, 0, 1):
        for k in (-1, 0, 1):
            if p.rng.random() < .72:
                r, h = p.rng.uniform(.24, .34), p.rng.uniform(.65, 1.05)
                jars.append((bay * 2.65 + k * .78, p.rng.uniform(-.35, .1), z, r, h))
for x, y, z, r, h in jars:
    p.lathe("Copper", [(r * .8, z + h), (r * .84, z + h + .1)], (x, y, 0), 6, (False, True))
    if p.rng.random() < .75:
        p.ball(p.rng.choice(("Skin", "Wax", "Leather")), (r * 1.1, r * 1.0, h * .5), (x, y, z + h * .42), 5, 3)
p.part("Jars")
for x, y, z, r, h in jars:
    p.lathe("Glass", [(r, z + .01), (r, z + h * .82), (r * .75, z + h)], (x, y, 0), 6, (True, False))
p.save(size=(W, H, D))
