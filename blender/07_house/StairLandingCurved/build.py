"""Landing where the two flights meet: a slab with a round front. Origin at the house's origin."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("StairLandingCurved", tile=4)
TOP = 16.97
def shape(r, back):
    return [(-r, back), (r, back)] + [(r * math.cos(t), 24 + r * math.sin(t)) for t in [math.pi * i / 36 for i in range(37)]]
p.extrude("Marble", shape(7, 12), "z", TOP - 1.2, TOP)
p.extrude("Marble", shape(7.25, 12), "z", TOP - .5, TOP - .22)
p.extrude("Marble", shape(7.5, 12), "z", TOP - .24, TOP - .04)
p.extrude("Stone", shape(6.6, 12), "z", TOP - 1.5, TOP - 1.15)
for i in range(31):     # brackets under the round edge
    a = math.pi * (i + .5) / 31
    p.m = move(7.05 * math.cos(a), 24 + 7.05 * math.sin(a), TOP - .72) @ turn("Z", math.degrees(a))
    p.box("Marble", (.3, .3, .34), (0, 0, 0))
p.m = None
p.extrude("Cloth", shape(5.7, 12), "z", TOP - .02, TOP + .03)
edge = shape(5.5, 12.01)[1:] + [(-5.5, 12.01)]
p.rings("Brass", [[(x * k, 24 + (y - 24) * k if y > 24 else y, z) for k, z in ((1.0, TOP + .03), (1.0, TOP + .045), (.975, TOP + .045), (.975, TOP + .03))] for x, y in edge])
p.save(size=None, floor=False)
