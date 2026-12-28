"""Faded blue and white vase (Poly Haven antique_ceramic_vase_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("vase")
a.take("antique_ceramic_vase_01", h=1.6, faces=2600, tone=(.6, .45))
a.save()
