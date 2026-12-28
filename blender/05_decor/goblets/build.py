"""Two tarnished brass goblets (Poly Haven brass_goblets, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("goblets")
for n, x, y in ((1, -.32, 0), (3, .3, -.12)):
    a.take("brass_goblets", h=.85, only=(f"goblet_0{n}",), at=(x, y, 0), faces=1300, tone=(.7, .7))
a.save()
