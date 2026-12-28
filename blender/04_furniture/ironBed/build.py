"""Hospital bed with a stained mattress (frame: Poly Haven old_bed_frame, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("mattress", tile=2)
p.rings("Linen", [[(-1.35 + k, -2.9 + k, z), (1.35 - k, -2.9 + k, z), (1.35 - k, 2.9 - k, z), (-1.35 + k, 2.9 - k, z)] for k, z in ((.1, 1.66), (0, 1.74), (.03, 1.9), (0, 2.08), (.1, 2.16))], 1)
p.ball("Linen", (2.0, .95, .5), (0, 2.25, 2.3), 12, 7)
p.rings("Rag", [[(-1.42 + k, -2.96 + k, z), (1.42 - k, -2.96 + k, z), (1.42 - k, .35, z), (-1.42 + k, .75, z)] for k, z in ((0, 1.35), (-.02, 1.9), (0, 2.12), (.1, 2.21))], 1, (False, True))
a = Adopt("ironBed")
a.take("old_bed_frame", w=3.2, d=6.8, h=3.9, faces=6500, tone=(.45, .5))
a.kit(p)
a.save()
