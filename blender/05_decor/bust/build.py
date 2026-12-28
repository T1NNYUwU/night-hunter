"""Marble bust for the pedestals (Poly Haven marble_bust_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("bust")
a.take("marble_bust_01", h=1.9, faces=6000, tone=(.7, .8))
a.save()
