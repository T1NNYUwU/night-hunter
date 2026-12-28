"""Round silver locket on its chain, a portrait set in the lid (case: Poly Haven vintage_pocket_watch, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

Z = .4                                                 # middle of the case
p = kit.Piece("locket", tile=1)
o = ring(.5, 40)
p.sheet("PhotoLocket", [(x * .53, -.087, Z + z * .53) for x, z in o], (0, -1, 0), [(x + .5, z + .5) for x, z in o])      # over the numerals: no longer a watch
p.hoop("Steel", .252, .278, -.098, -.07, (0, Z), 0, 360, 40)
for i in range(24):
    t = 2 * math.pi * i / 24
    p.ball("Steel", (.018, .018, .018), (.265 * math.cos(t), -.1, Z + .265 * math.sin(t)), 4, 2)
# the chain: through the bow, down behind the case, round it on the floor
half = [(0, -.01, 1.07), (.09, .07, .93), (.24, .125, .6), (.4, .14, .22), (.52, .1, .02), (.6, -.08, .018), (.48, -.3, .018), (.22, -.4, .018), (0, -.42, .018)]
P = [Vector(q) for q in kit.curve(half, 5)]
P += [Vector((-q.x, q.y, q.z)) for q in reversed(P[:-1])]
STEP, left, links = .088, 0, 0
for a, b in zip(P, P[1:]):
    d = (b - a).normalized()
    s = left
    while s <= (b - a).length:
        q = a + d * s
        side = d.cross(Vector((0, 0, 1)) if abs(d.z) < .9 else Vector((0, 1, 0))).normalized()
        if links % 2:
            side = (d.cross(side) + side * .6).normalized()
        p.tube("Steel", [tuple(q + d * .059 * math.cos(t) + side * .03 * math.sin(t)) for t in [2 * math.pi * k / 8 for k in range(9)]], .0085, 3, caps=(False, False))
        links += 1
        s += STEP
    left = s - (b - a).length
a = Adopt("SilverLocket")
a.take("vintage_pocket_watch", h=1.1, drop=("glass", "hands"), faces=4700, tone=(.95, .15))
a.kit(p, 1024)
a.save()
