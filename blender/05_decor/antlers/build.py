"""Mounted bull's head on an oak shield with a dark red field. Hung by its middle (head: Poly Haven bull_head, CC0).
(The game still calls this piece "antlers": it hangs where the stag's skull used to.)"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("shield", tile=2)
shield = curve([(0, -1.95, 0), (.38, -1.5, 0), (.6, -.9, 0), (.62, -.4, 0), (.5, -.1, 0), (0, .02, 0)])
o = [(q.x, q.y) for q in shield] + [(-q.x, q.y) for q in shield[-2:0:-1]]
p.extrude("Wood", o, "y", .72, .9)
p.extrude("Cloth", [(x * .82, z * .86 - .12) for x, z in o], "y", .64, .73)


def mount(c):
    """The neck bends back into the shield."""
    t = max(0, min(1, (.1 - c.z) / 1.4)) * max(0, min(1, max((c.y + 1.15) / .5, (-.84 - c.z) / .25)))
    c.y += (.72 - c.y) * t
    return c


a = Adopt("antlers")
a.take("bull_head", w=2.5, at=(0, -.45, -1.35), faces=5000, tone=(.95, .8), cut=.27, warp=mount)
a.kit(p, 512)
a.save(floor=False)
