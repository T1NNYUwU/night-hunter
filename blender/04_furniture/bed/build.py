"""Gothic bed (Poly Haven GothicBed_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("bed")
a.take("GothicBed_01", h=4.6, faces=9500, tone=(.72, .75))
a.save()
