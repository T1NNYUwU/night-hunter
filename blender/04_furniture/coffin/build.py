"""Shouldered coffin in black wood, brass handles, lid a finger's width open."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("coffin", tile=3)
W, H, D = 2.9, 1.25, 7.8
o = [(-.5, -D / 2), (.5, -D / 2), (1, 1.6), (.62, D / 2), (-.62, D / 2), (-1, 1.6)]
def ringat(k, z, dx=0, turnby=0):
    t = math.radians(turnby)
    q = [(a * W / 2 * k, b * (1 - (1 - k) * .4)) for a, b in o]
    return [(a * math.cos(t) - b * math.sin(t) + dx, a * math.sin(t) + b * math.cos(t), z) for a, b in q]
p.rings("Wood", [ringat(.86, 0), ringat(.95, .85)], 1, (True, False))
p.rings("Void", [ringat(.95, .85), ringat(.5, .84)], 1, (False, True))
p.rings("Wood", [ringat(1, .0), ringat(1, .12), ringat(.9, .14)], 1, (True, False))
p.rings("Wood", [ringat(.98, .87, .0, 1.4), ringat(.98, .98, .0, 1.4), ringat(.8, 1.18, .0, 1.4)], 1)
p.m = move(0, .9, 1.2) @ turn("Z", 1.4)
p.box("Brass", (.18, 2.6, .07), (0, -.3, 0))
p.box("Brass", (1.1, .18, .07), (0, .35, 0))
p.m = None
for s in (-1, 1):
    for y, x in ((-2.2, .87), (0, 1.17), (2.6, 1.17)):
        p.tube("Brass", [(s * x, y - .35, .55), (s * (x + .17), y - .3, .48), (s * (x + .17), y + .3, .48), (s * x, y + .35, .55)], .045, 4)
p.save(size=(W, H, D))
