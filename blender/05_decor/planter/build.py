"""Dead shrub in a clay pot (pot: Poly Haven planter_pot_clay, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("shrub", tile=1.5)
from mathutils import Vector
p.lathe("Dead", [(.75, 1.5), (.4, 1.56)], (0, 0, 0), 14, (False, True))
r = p.rng
def twig(q, d, long, thick, deep):
    pts = [Vector(q)]
    for _ in range(3):
        d = (d + Vector((r.uniform(-.35, .35), r.uniform(-.35, .35), r.uniform(-.05, .3)))).normalized()
        pts.append(pts[-1] + d * long / 3)
    for q in pts:       # keep inside the box the game expects
        q.x, q.y, q.z = max(-1.18, min(1.18, q.x)), max(-1.18, min(1.18, q.y)), min(3.97, q.z)
    p.tube("Dead", pts, thick, 4, thick * .45)
    if deep:
        for k in (1, 2, 3):
            twig(pts[k], (d + Vector((r.uniform(-1, 1), r.uniform(-1, 1), r.uniform(-.1, .6)))).normalized(), long * .55, thick * .5, deep - 1)
for i in range(5):
    a = i * 1.257
    twig((math.cos(a) * .15, math.sin(a) * .15, 1.5), Vector((math.cos(a) * .5, math.sin(a) * .5, 1)).normalized(), 1.7, .055, 2)
for i in range(16):     # last leaves, fallen
    a, d = r.uniform(0, 6.3), r.uniform(.1, .65)
    p.ball("Dead", (.16, .09, .02), (d * math.cos(a), d * math.sin(a), 1.58), 5, 3)
a = Adopt("planter")
a.take("planter_pot_clay", w=2.0, d=2.0, h=1.7, faces=2400, tone=(.42, .5))
a.kit(p, 512)
a.save()
