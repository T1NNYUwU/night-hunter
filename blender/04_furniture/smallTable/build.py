"""Small open cabinet, used as a side table (Poly Haven ClassicNightstand_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("smallTable")
a.take("ClassicNightstand_01", w=2.1, d=1.55, h=2.1, faces=2100, tone=(1, .85))
a.save()
