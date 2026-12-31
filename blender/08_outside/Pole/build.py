"""A leaning telephone pole; its two wires hang to the next one, 60 studs on (towards -y)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Pole", tile=4)
p.rings("Dead", [[(k * math.cos(t) + dx, k * math.sin(t), z) for t in [2 * math.pi * i / 8 for i in range(8)]] for k, z, dx in ((.55, -1, 0), (.5, 2, 0), (.36, 27, 0))], 2, chamfer=False)
p.box("Dead", (6, .4, .45), (0, -.45, 24.6))
for s in (-1, 1):
    p.tube("Dead", [(s * 2, -.45, 24.4), (0, -.35, 22.2)], .1, 4)
    p.lathe("Enamel", [(.08, 24.8), (.22, 24.95), (.16, 25.2), (.24, 25.3), (.02, 25.6)], (s * 2.5, -.45, 0), 8)
    p.tube("Void", [(s * 2.5, -.45 - 60 * t, 25.4 - 4 * 3.2 * t * (1 - t)) for t in [i / 10 for i in range(11)]], .05, 3)
p.save(pixels=512, floor=False)
