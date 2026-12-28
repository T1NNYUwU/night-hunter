"""Gilt frame round the portrait of the family. Hung by its middle (frame: Poly Haven fancy_picture_frame_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("canvas")
p.picture("PortraitFamily", 4.66, 3.42, (0, -.1, 0))
a = Adopt("painting3")
a.take("fancy_picture_frame_01", w=5, h=3.75, d=.24, tilt=0, spin=0, roll=0, at=(0, -.12, -1.875), skip=("canvas",), faces=950, tone=(.62, .7))
a.kit(p)
a.save(floor=False)
