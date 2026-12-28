"""Gothic commode with three drawers (Poly Haven GothicCommode_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("drawer")
a.take("GothicCommode_01", w=4.2, d=2.0, h=3.3, faces=4000, tone=(.62, .75))
a.save()
