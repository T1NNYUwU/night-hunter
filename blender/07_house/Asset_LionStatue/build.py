"""Stone lion sitting guard with a shield, for the memorial column (Thomas Flynn, "Lion Statue - optimized", CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("Asset_LionStatue")
a.take("../sketchfab/lion_statue/light.glb", h=4.3, spin=90, faces=9999, tone=(.6, .6))
a.save()
