"""Child's bed with barred sides and a moon cut in the headboard."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("childBed")
W, H, D = 3.4, 3.8, 4.7
for s in (-1, 1):
    for y, h in ((D / 2 - .12, 3.1), (-D / 2 + .12, 2.4)):
        p.box("Wood", (.22, .22, h), (s * (W / 2 - .13), y, h / 2))
        p.ball("Wood", (.3, .22, .3), (s * (W / 2 - .13), y, h + .1), 6, 4)
    p.box("Wood", (.12, D - .3, .4), (s * (W / 2 - .13), 0, .85))
    p.box("Wood", (.12, 2.0, .12), (s * (W / 2 - .13), 1.2, 2.2))
    for i in range(4):
        p.box("Wood", (.08, .1, 1.2), (s * (W / 2 - .13), .4 + i * .5, 1.6))
p.extrude("Wood", arch(W - .3, .7, 2.9, 10, .9), "y", D / 2 - .18, D / 2 - .06)
moon = [(.38 * math.cos(math.radians(a)), 2.9 + .38 * math.sin(math.radians(a))) for a in range(50, 311, 37)]
moon += [(.12 + .28 * math.cos(math.radians(a)), 2.9 + .28 * math.sin(math.radians(a))) for a in range(285, 74, -42)]
p.extrude("Brass", moon, "y", D / 2 - .23, D / 2 - .17)
p.extrude("Wood", arch(W - .3, .7, 2.1, 8, .4), "y", -D / 2 + .06, -D / 2 + .18)
def slab(mat, w, y0, y1, rows):
    p.rings(mat, [[(-w / 2 + k, y0 + k, z), (w / 2 - k, y0 + k, z), (w / 2 - k, y1 - k, z), (-w / 2 + k, y1 - k, z)] for k, z in rows], 1, (False, True))
slab("Linen", W - .5, -D / 2 + .2, D / 2 - .2, ((0, .8), (0, 1.3), (.1, 1.42)))
slab("Cloth", W - .4, -D / 2 + .18, .8, ((0, .85), (0, 1.42), (.1, 1.52)))
p.ball("Linen", (1.8, .8, .45), (0, 1.6, 1.55), 8, 4)
p.save(size=(W, H, D))
