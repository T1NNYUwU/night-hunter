"""A child's alphabet blocks, half a tower, half a mess, and a ball."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("toyBlocks", tile=1)
def block(x, y, z, a, mat, tip=0):
    p.m = move(x, y, z + .2) @ turn("Z", a) @ turn("X", tip)
    p.box(mat, (.38, .38, .38), (0, 0, 0))
    for k in range(4):      # a raised frame and a sign on every side
        q = p.m
        p.m = q @ turn("Z", 90 * k)
        for s in (-1, 1):
            p.box("Wood", (.38, .03, .04), (0, -.19, s * .17), chamfer=False)
            p.box("Wood", (.04, .03, .38), (s * .17, -.19, 0), chamfer=False)
        if (k + round(x * 10)) % 3 == 0:
            p.hoop("Wood", .06, .1, -.21, -.18, (0, 0), 0, 360, 14)
        elif (k + round(x * 10)) % 3 == 1:
            for s in (-1, 1):
                p.box("Wood", (.035, .03, .24), (s * .045, -.195, 0), rot=(0, -s * 20, 0), chamfer=False)
            p.box("Wood", (.1, .03, .03), (0, -.195, -.03), chamfer=False)
        else:
            for t in (-.09, 0, .09):
                p.box("Wood", (.16, .03, .035), (.0, -.195, t), chamfer=False)
            p.box("Wood", (.04, .03, .22), (-.07, -.195, 0), chamfer=False)
        p.m = q
    p.m = None
for x, y, z, a, mat in ((-1.55, .5, 0, 8, "Cloth"), (-1.12, .48, 0, -4, "Card"), (-1.36, .5, .39, 14, "Linen"), (-.4, -.2, 0, 35, "Linen"), (.2, .45, 0, -20, "Cloth"), (.75, -.35, 0, 60, "Card"), (1.55, .3, 0, 12, "Linen")):
    block(x, y, z, a, mat)
p.ball("Cloth", (.5, .5, .5), (1.1, .5, .25), 12, 8)
p.lathe("Linen", [(.252, .2), (.255, .25), (.252, .3)], (1.1, .5, 0), 14)
p.save(size=None, pixels=512)
