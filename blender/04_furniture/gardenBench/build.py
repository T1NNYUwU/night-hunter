"""Weathered bench (Poly Haven painted_wooden_bench, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("gardenBench")
a.take("painted_wooden_bench", w=5.1, d=1.9, h=3.1, faces=700, tone=(.4, .5))
a.save()
