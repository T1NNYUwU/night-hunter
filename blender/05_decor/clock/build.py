"""Longcase clock (Poly Haven vintage_grandfather_clock_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("clock")
a.take("vintage_grandfather_clock_01", h=7.3, faces=6000, tone=(.66, .75))
a.save()
