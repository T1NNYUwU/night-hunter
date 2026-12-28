"""Portrait of the family in a standing frame (frame: Poly Haven standing_picture_frame_02, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("OldPhotograph")
a.take("standing_picture_frame_02", h=1.1, spin=-90, faces=2300, tone=(.34, .6, 1, .86, .7), swap={"artwork": "Photo"})
a.save()
