"""Washstand: marble with a bowl, brass tap, two doors."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("vanity", tile=2.5)
W, H, D = 4, 3.2, 2
w, front, z0, z1 = p.case(W, D, 0, 2.7, foot=.35, top=.16)
for s in (-1, 1):
    p.door(w / 2 - .12, z1 - z0 - .12, (s * w / 4, front, (z0 + z1) / 2), -s)
p.box("Marble", (W, D, .12), (0, 0, 2.7))
p.box("Marble", (W, .1, .44), (0, D / 2 - .05, 2.98))
p.lathe("Enamel", [(.4, 2.76), (.72, 2.98), (.76, 2.98), (.66, 2.9), (.1, 2.79)], (0, -.12, 0), 12, (False, True), inside=True)
p.tube("Brass", [(0, .75, 2.76), (0, .75, 3.12), (0, .6, 3.17), (0, .4, 3.08)], .045, 5)
for s in (-1, 1):
    p.lathe("Brass", [(.06, 2.76), (.05, 2.9), (.1, 2.94), (.1, 2.99)], (s * .35, .75, 0), 6, (False, True))
p.box("Linen", (.7, .5, .1), (1.4, 0, 2.8))
p.save(size=(W, H, D))
