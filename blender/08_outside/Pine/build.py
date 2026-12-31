"""A tall pine for the road through the wood. Its boughs are cards with a picture of needles. Seen at night and in fog, by the dozen.
Parts: Pine (trunk), Boughs (see-through picture: SurfaceAppearance.AlphaMode = Transparency)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Pine", tile=6)
r = p.rng
H = 34
p.rings("Dead", [[(k * math.cos(t) + dx, k * math.sin(t), z) for t in [2 * math.pi * i / 8 for i in range(8)]] for k, z, dx in ((1.1, 0, 0), (.7, 1.6, 0), (.42, 14, .15), (.06, H - 1.5, 0))], 2, (False, False), False)
for i in range(9):                                     # dead stumps of boughs under the crown
    a, z = r.uniform(0, 6.3), r.uniform(3, 9)
    p.tube("Dead", [(.4 * math.cos(a), .4 * math.sin(a), z), (r.uniform(1.2, 2.6) * math.cos(a), r.uniform(1.2, 2.6) * math.sin(a), z - .3)], .07, 3, caps=(False, False))
p.part("Boughs")
p.lit = lambda co: (co.x, co.y, 3.5)
turn0 = 0
for i in range(17):
    f = i / 16
    z, reach = 7 + (H - 8.5) * f ** .95, 7.4 * (1 - f) ** .8 + 1.1
    n = 6 if f < .5 else 5 if f < .8 else 4
    turn0 += 2.4
    for k in range(n):
        a = turn0 + 2 * math.pi * (k + r.uniform(-.25, .25)) / n
        q = reach * r.uniform(.75, 1.15)
        out, side = Vector((math.cos(a), math.sin(a), 0)), Vector((-math.sin(a), math.cos(a), 0))
        side = (side + Vector((0, 0, r.uniform(-.55, .55)))).normalized()
        lift, drop = .12 + .5 * f, .42 - .25 * f
        rows = []
        for t in (0, .5, 1):
            c = out * q * t + Vector((0, 0, z + q * (lift * t - (lift + drop) * t * t)))
            rows.append((c - side * q * .43, c + side * q * .43))
        p.card(rows, "bough")
for a in (0, 1.57):                                    # the tip
    s = Vector((math.cos(a), math.sin(a), 0)) * .7
    p.card([(Vector((0, 0, z)) - s, Vector((0, 0, z)) + s) for z in (H - 4, H)], "bough")
p.save(pixels=512, floor=False)
