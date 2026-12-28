"""Two-tier brass chandelier on its chain (Poly Haven Chandelier_03, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("Chandelier")
a.take("Chandelier_03", h=8.7, faces=13000, lamps=lambda s, n: n == 150 and s[2] > .6, tone=(.72, .7))
a.save()
