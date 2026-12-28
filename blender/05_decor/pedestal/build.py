"""Tall round plant stand (Poly Haven side_table_tall_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("pedestal")
a.take("side_table_tall_01", h=3, faces=2600, tone=(.7, .75))
a.save()
