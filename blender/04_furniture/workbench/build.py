"""Workbench with a vice (Poly Haven WoodenTable_01 and bench_vice_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("workbench")
a.take("WoodenTable_01", w=5.2, d=2.2, h=2.75, faces=950, tone=(.55, .65))
a.take("bench_vice_01", skip=("Icosphere",), h=.75, at=(1.7, -.55, 2.74), faces=2300, tone=(.55, .6))
a.take("jug_01", h=.6, at=(-1.9, .4, 2.74), faces=1100, tone=(.3, .4))
a.save()
