"""Oak barrel with iron hoops (Poly Haven wine_barrel_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("barrel")
a.take("wine_barrel_01/light.glb", h=3, faces=9999, tone=(.95, .7))
a.save()
