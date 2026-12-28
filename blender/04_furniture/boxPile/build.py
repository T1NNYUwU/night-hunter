"""Trunk, crate and suitcase left in a pile (Poly Haven wooden_crate_01, wooden_crate_02 and vintage_suitcase, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("boxPile")
a.take("wooden_crate_02", w=1.75, d=3.8, h=1.55, at=(-.6, 0, 0), faces=2400, tone=(.5, .7))
a.take("wooden_crate_01", k=3, at=(.85, -.2, 0), spin=84, faces=2400, tone=(.55, .6))
a.take("wooden_crate_01", w=2.3, d=1.2, h=1.0, at=(-.5, .75, 1.55), spin=8, faces=2000, tone=(.55, .6))
a.take("vintage_suitcase", only=("_02_",), h=1.5, at=(.95, -.2, 1.05), spin=80, faces=2400, tone=(.6, .6))
a.save()
