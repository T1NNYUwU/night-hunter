"""A tall pine for the road through the wood: tiers of drooping, ragged boughs. Seen at night and in fog, by the dozen."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Pine", tile=6)
r = p.rng
H = 34
p.rings("Dead", [[(k * math.cos(t) + dx, k * math.sin(t), z) for t in [2 * math.pi * i / 6 for i in range(6)]] for k, z, dx in ((1, 0, 0), (.6, 1.8, 0), (.12, H - 3, 0))], 2, (False, False), False)
for i in range(12):
    f = i / 11
    z, reach = 6.5 + (H - 9) * f ** .92, 6.8 * (1 - f) ** .85 + .6
    turn0, n = r.uniform(0, 6), 7 if f < .55 else 5 if f < .95 else 4
    for k in range(n):                                 # one bough: a leaf folded along its rib, one half each side
        a = turn0 + 2 * math.pi * (k + r.uniform(-.2, .2)) / n
        q = reach * r.uniform(.75, 1.15)
        c, s = math.cos(a), math.sin(a)
        drop = q * r.uniform(.28, .5)
        spot = lambda t, w, up: Vector((q * t * c - w * s, q * t * s + w * c, z + up))
        P = [spot(0, 0, 1.9), spot(1, 0, -drop), spot(.62, q * .5, -drop * .95), spot(.62, -q * .5, -drop * .95), spot(.1, q * .3, -drop * .1), spot(.1, -q * .3, -drop * .1)]
        b = bmesh.new()
        for down in (0, .04):                          # and the same seen from below
            v = [b.verts.new(x - Vector((0, 0, down))) for x in P]
            for tri in ((0, 1, 2), (0, 2, 4), (0, 3, 1), (0, 5, 3)):
                t = [v[x] for x in tri]
                g = b.faces.new(t)
                g.normal_update()
                if (g.normal.z < 0) != (down > 0):
                    g.normal_flip()
        p._add("Needles", b, chamfer=False, known=True)
p.save(pixels=512, floor=False)
