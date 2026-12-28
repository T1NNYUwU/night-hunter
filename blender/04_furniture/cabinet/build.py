"""Gothic cabinet, four carved doors (Poly Haven GothicCabinet_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("cabinet")
a.take("GothicCabinet_01", w=4.6, d=2.4, h=6.9, faces=8500, tone=(.68, .8))
a.save()
