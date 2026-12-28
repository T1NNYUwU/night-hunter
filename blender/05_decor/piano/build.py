"""Grand piano, lid propped open, a candle left on the music desk."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("piano")
W, H, D = 8.1, 5.1, 8.3
o = [(4.05, -2.6), (4.05, .5), (3.7, 1.6), (2.6, 2.4), (1.7, 3.1), (.9, 3.8), (-.8, 4.15), (-2.6, 4.0), (-3.8, 3.2), (-4.05, 2.0), (-4.05, -2.6)]
body = [(q.x, q.y) for q in curve([(a, b, 0) for a, b in o])]
inner = [(a * .94, b * .94) for a, b in body]
p.extrude("Wood", body, "z", 1.95, 2.95)
p.extrude("Wood", [(a * 1.012, b * 1.012) for a, b in body], "z", 1.95, 2.1)
p.extrude("Brass", inner, "z", 2.9, 2.99)
for i in range(26):   # strings
    x = -3.3 + i * .22
    p.box("Steel", (.02, 5.2 - max(0, i - 12) * .22, .02), (x, .9 - max(0, i - 12) * .1, 3.02), chamfer=False)
p.box("Wood", (W, 1.6, .5), (0, -3.35, 2.2))
for s in (-1, 1):
    p.box("Wood", (.42, 1.6, 1.0), (s * (W / 2 - .21), -3.35, 2.45))
    p.m = move(s * (W / 2 - .21), 0, 2.85)
    p.ball("Wood", (.42, .5, .4), (0, -3.95, 0))
    p.m = None
p.box("Enamel", (7.1, 1.0, .12), (0, -3.55, 2.5))
for i in range(51):
    p.box("Void", (.012, 1.0, .02), (-3.5 + i * .14, -3.55, 2.56), chamfer=False)
for i in range(51):
    if i % 7 not in (2, 6):
        p.box("Hair", (.08, .62, .1), (-3.5 + i * .14, -3.36, 2.6), chamfer=False)
p.box("Wood", (7.3, .14, .75), (0, -2.75, 2.75))
p.m = move(0, -2.2, 3.0) @ turn("X", -18)
p.extrude("Wood", arch(3.4, 0, .55, 10, .35), "y", -.05, .05)
p.box("Linen", (1.2, .02, .75), (-.3, -.09, .5))
p.m = None
p.m = move(-4.05, 0, 3.0) @ turn("Y", -15) @ move(4.05, 0, 0)     # the lid, hinged on the long side
p.extrude("Wood", body, "z", 0, .1)
p.m = None
p.tube("Wood", [(2.9, .6, 2.9), (2.7, .6, 4.75)], .05, 6)
for x, y in ((-3.3, -2.6), (3.3, -2.6), (-.6, 3.0)):
    p.lathe("Wood", [(.11, .25), (.2, .4), (.13, .55), (.17, .8), (.3, 1.4), (.36, 1.7), (.26, 1.8), (.36, 1.95)], (x, y, 0), 10)
    p.lathe("Brass", [(.12, 0), (.15, .1), (.12, .25), (.05, .27)], (x, y, 0), 8, (True, True))
for s in (-1, 1):     # lyre with pedals
    p.tube("Wood", [(s * .25, -2.3, 1.95), (s * .42, -2.3, 1.4), (s * .2, -2.3, .9), (s * .3, -2.3, .35)], .06, 6)
p.box("Wood", (.95, .5, .16), (0, -2.35, .3))
for x in (-.28, 0, .28):
    p.box("Brass", (.12, .6, .04), (x, -2.8, .24))
p.save(size=None)
