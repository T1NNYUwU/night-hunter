"""Gilt frame round the portrait of the lady of the house. Hung by its middle (frame: Poly Haven fancy_picture_frame_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

p = kit.Piece("canvas")
p.picture("PortraitLady", 2.72, 3.72, (0, -.1, 0))
a = Adopt("painting2")
a.take("fancy_picture_frame_01", w=3, h=4, d=.24, tilt=0, spin=0, roll=90, at=(0, -.12, -2), skip=("canvas",), faces=950, tone=(.62, .7))
a.kit(p)
a.save(floor=False)
