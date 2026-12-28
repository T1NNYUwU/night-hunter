"""Tall gothic chair for the head of a table (Poly Haven WoodenChair_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("gothicChair")
a.take("WoodenChair_01", h=6.4, faces=6500, tone=(.62, .7))
a.save()
