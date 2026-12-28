"""Gothic bed under a canopy with drawn curtains (bed: Poly Haven GothicBed_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("canopy", tile=3)
W, H, D = 5.6, 8.4, 7.6
for s in (-1, 1):
    for t in (-1, 1):
        x, y = s * (W / 2 - .22), t * (D / 2 - .22)
        p.box("Wood", (.4, .4, 1.5), (x, y, .75))
        p.lathe("Wood", [(.13, 1.5), (.2, 1.7), (.12, 1.95), (.17, 2.5), (.12, 3.1), (.09, 6.5), (.18, 6.7), (.11, 6.9), (.15, 7.5)], (x, y, 0), 12)
        folds = []
        for z, w in ((7.55, .5), (5.4, .42), (3.7, .17), (3.5, .16), (2.4, .32), (.5, .42)):
            folds.append([(x - s * .42 + w * (1 + .16 * math.cos(9 * k * math.pi / 18)) * math.cos(k * math.pi / 18), y - t * .1 + .36 * w * (1 + .16 * math.cos(9 * k * math.pi / 18)) * math.sin(k * math.pi / 18), z) for k in range(36)])
        p.rings("Cloth", folds, 2)
        p.tube("Brass", [(x - s * .42 + .2 * math.cos(math.radians(k)), y - t * .1 + .09 * math.sin(math.radians(k)), 3.6) for k in range(0, 361, 30)], .03, 6)
        p.lathe("Wood", [(.14, 8.05), (.16, 8.18), (.02, 8.4)], (x, y, 0), 10, (False, True))
    p.box("Wood", (.24, D, .5), (s * (W / 2 - .14), 0, 7.8))
    p.box("Wood", (W, .24, .5), (0, s * (D / 2 - .14), 7.8))
    p.box("Cloth", (.05, D - .7, .55), (s * (W / 2 - .3), 0, 7.35))
p.box("Cloth", (W - .7, .05, .55), (0, -D / 2 + .3, 7.35))
p.box("Wood", (W, D, .1), (0, 0, 8.08))
a = Adopt("fourPoster")
a.take("GothicBed_01", w=4.7, d=6.9, h=4.8, faces=8000, tone=(.72, .75))
a.kit(p)
a.save()
