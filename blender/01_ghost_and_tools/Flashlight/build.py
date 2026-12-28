"""Old steel flashlight with a brass collar. Shines out of the front."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Flashlight", tile=1)
p.part("Handle")
p.m = turn("X", 90)
p.lathe("Steel", [(.1, -.7), (.115, -.66), (.115, .25), (.17, .42), (.175, .66)], (0, 0, 0), 10, (True, False))
p.lathe("Leather", [(.122, -.5), (.122, .08)], (0, 0, 0), 10)
p.lathe("Brass", [(.175, .6), (.175, .7), (.145, .7), (.13, .6)], (0, 0, 0), 10, (False, True))
p.lathe("Brass", [(.125, .16), (.125, .23)], (0, 0, 0), 10)
p.m = None
p.box("Brass", (.06, .16, .05), (0, -.02, .125))
p.part("Lens")
p.m = turn("X", 90)
p.lathe("Glow", [(.14, .66), (.1, .685)], (0, 0, 0), 10, (False, True))
p.save(size=(.35, .35, 1.4), pixels=512, floor=False)
