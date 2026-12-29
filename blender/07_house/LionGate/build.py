"""The lion that keeps the front-door key: bronze head on a round oak plaque, its lower jaw a part of its own that swings down.
Origin on the wall, in the middle (head: Poly Haven lion_head, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

K = 2.5                                                 # the small head of LionHead, this many times larger
HINGE = (0, -.68 * K, -.30 * K)
p = kit.Piece("gate", tile=2.5)
p.m = turn("X", 90)
p.lathe("Wood", [(3.05, -1.1), (3.05, .12), (2.95, .2), (.02, .2)], (0, 0, 0), 40, (False, False))
p.lathe("Brass", [(3.0, .16), (3.0, .3), (2.88, .36), (2.76, .3), (2.76, .16)], (0, 0, 0), 40)
p.lathe("Brass", [(2.5, .16), (2.5, .24), (2.42, .24), (2.42, .16)], (0, 0, 0), 40)
for i in range(24):
    p.m = turn("Y", i * 15) @ move(0, -.2, 2.63) @ turn("X", 90)
    p.lathe("Brass", [(.1, 0), (.09, .06), (.03, .1)], (0, 0, 0), 8, (False, True))
p.m = None
# the dark of the throat, seen from within
def bowl(mat, c, r, z0, z1, n=20, rows=8, inside=True, front=None):
    rings = []
    for i in range(rows + 1):
        h = z0 + (z1 - z0) * i / rows
        q = max(.001, 1 - h * h) ** .5
        rings.append([(K * (c[0] + r[0] * q * math.cos(a)), K * (c[1] + r[1] * q * math.sin(a)), K * (c[2] + r[2] * h)) for a in [2 * math.pi * j / n for j in range(n)]])
    p.rings(mat, rings, chamfer=False, inside=inside)
bowl("Void", (0, -.66, -.33), (.225, .23, .13), -.98, .98)
def tooth(x, y, z, r, h):                               # a fang; h below 0 points down
    p.lathe("Linen", [(r, 0), (r * .8, h * .45), (r * .15, h)], (K * x, K * y, K * z), 8, (True, True))
for s in (-1, 1):
    tooth(s * .12, -.9, -.235, .085, -.36)
    for i in range(3):
        tooth(s * (.025 + i * .03), -.935 + i * .006, -.225, .035, -.1)
    tooth(s * .165, -.82, -.25, .05, -.14)
p.part("Jaw", HINGE)
bowl("Cloth", (0, -.80, -.375), (.13, .13, .03), -.95, .95, inside=False, rows=5)      # gums
bowl("Cloth", (0, -.81, -.352), (.07, .11, .03), -.95, .95, inside=False, rows=5)      # tongue
for s in (-1, 1):
    tooth(s * .1, -.905, -.35, .07, .28)
    for i in range(3):
        tooth(s * (.018 + i * .025), -.925 + i * .006, -.35, .03, .08)

def jaw(c):
    x, y, z = c.x / K, c.y / K, c.z / K
    lip = -.232 - 1.25 * x * x - max(0, abs(x) - .2) * .3
    return abs(x) < .27 and y < -.655 and -.50 < z < lip and not (z < -.44 and y > -.74)
a = Adopt("LionGate")
a.take("lion_head", h=2.1 * K, at=(0, -.5 * K, -1.05 * K), faces=9500, tone=(.95, .9, 1.14, .97, .74), cut=.2, split=("Jaw", HINGE, jaw))
a.kit(p)
a.save(floor=False)
