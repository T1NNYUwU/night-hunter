"""Lacquered folding screen (Poly Haven chinese_screen_panels, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("foldingScreen")
a.take("chinese_screen_panels", w=5.6, d=1.4, h=6.5, faces=790, tone=(.6, .7))
a.save()
