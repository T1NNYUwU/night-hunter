"""Pair of bookcases, some of their books gone (cases: Poly Haven wooden_bookshelf_worn; spines: book_encyclopedia_set_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("books", tile=3)
r = p.rng
S = 8 / 2.063
for x in (-1.925, 1.925):
    for i, (z, top) in enumerate(((.1, .4), (.4, .68), (.68, .96), (.96, 1.28), (1.28, 1.66), (1.66, 2.03))):
        lo, room = z * S + .01, (top - z) * S - .16
        h = min(room, r.uniform(.95, 1.12))
        start = -1.62
        for part in range(2):
            wide = r.choice((1.55, 1.55, 1.2, .8))
            if start + wide > 1.62 or r.random() < .16:
                break
            u, v = r.random(), r.choice((0, .5))
            x0, x1, y = x + start, x + start + wide, -.52 + r.uniform(-.06, .06)
            p.sheet("Books", [(x0, y, lo), (x1, y, lo), (x1, y, lo + h), (x0, y, lo + h)], (0, -1, 0), [(u, v + .001), (u + wide / (h * 2), v + .001), (u + wide / (h * 2), v + .46), (u, v + .46)])
            p.sheet("Card", [(x0, y, lo + h * .8), (x1, y, lo + h * .8), (x1, .6, lo + h * .8), (x0, .6, lo + h * .8)], (0, 0, 1))
            p.sheet("Leather", [(x1, y, lo), (x1, .6, lo), (x1, .6, lo + h * .8), (x1, y, lo + h * .8)], (1, 0, 0))
            start += wide + (0 if r.random() < .6 else .25)
        if start < .6 and r.random() < .75:       # a few lying flat
            for k in range(r.randint(1, 3)):
                p.box("Leather", (r.uniform(.8, 1.0), .75, .15), (x + 1.0, -.1, lo + .08 + k * .16), rot=(0, 0, r.uniform(-14, 14)))
a = Adopt("shelf")
for x in (-1.925, 1.925):
    a.take("wooden_bookshelf_worn", w=3.85, d=1.8, h=8, at=(x, 0, 0), faces=1200, tone=(.42, .7, 1, .85, .72))
a.kit(p)
a.save()
