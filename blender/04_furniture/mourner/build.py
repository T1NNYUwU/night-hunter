"""Bronze king who guards the tombs, on a stone plinth (statue: Poly Haven gothic_statue, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("plinth", tile=3)
p.box("Stone", (3.3, 3.3, .35), (0, 0, .175))
p.box("Stone", (3.0, 3.0, .25), (0, 0, .47))
p.box("Stone", (2.7, 2.7, 1.3), (0, 0, 1.2))
p.box("Stone", (3.0, 3.0, .2), (0, 0, 1.92))
p.box("Stone", (3.3, 3.3, .2), (0, 0, 2.1))
a = Adopt("mourner")
a.take("gothic_statue", k=2.9, at=(0, 0, 2.19), faces=9500, tone=(.6, .5))
a.kit(p, 512)
a.save()
