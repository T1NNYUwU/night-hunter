"""Mantel clock (Poly Haven mantel_clock_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("mantelClock")
a.take("mantel_clock_01", w=1.5, faces=4500, tone=(.8, .8))
a.save()
