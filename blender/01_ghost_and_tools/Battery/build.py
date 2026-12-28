"""Flashlight battery: worn paper sleeve, brass cap."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Battery", tile=1)
p.part("Handle")
p.lathe("Leather", [(.2, -.42), (.2, .17)], (0, 0, 0), 10, (True, False))
p.lathe("Copper", [(.21, .15), (.21, .36), (.17, .4), (.07, .4), (.06, .45)], (0, 0, 0), 10, (False, True))
p.lathe("Steel", [(.21, -.45), (.21, -.38)], (0, 0, 0), 10, (True, True))
p.save(size=(.42, .9, .42), pixels=512, floor=False)
