"""Stag skull and antlers on an oak shield with a dark red field. Hung by its middle (skull: "White-Tailed Deer Skull With Antlers", RISD Nature Lab, CC BY 4.0, thinned and toned)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("shield", tile=2)
shield = curve([(0, -1.95, 0), (.38, -1.5, 0), (.6, -.9, 0), (.62, -.4, 0), (.5, -.1, 0), (0, .02, 0)])
o = [(q.x, q.y) for q in shield] + [(-q.x, q.y) for q in shield[-2:0:-1]]
p.extrude("Wood", o, "y", .72, .9)
p.extrude("Cloth", [(x * .82, z * .86 - .12) for x, z in o], "y", .64, .73)
a = Adopt("antlers")
a.take("../sketchfab/deer_skull/light.glb", w=3.0, tilt=58, at=(0, -.53, -1.72), faces=9999, tone=(.62, .65))
a.kit(p, 512)
a.save(floor=False)
