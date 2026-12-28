"""Old enamel cooker (Poly Haven electric_stove, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("stove")
a.take("electric_stove", w=2.2, d=2.4, h=3.2, faces=6000, tone=(.5, .6, 1, .93, .8))
a.save()
