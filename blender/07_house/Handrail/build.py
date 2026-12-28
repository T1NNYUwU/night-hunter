"""One stud of handrail to repeat and stretch along X, with its bead underneath."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Handrail", tile=2)
o = curve([(-.3, .06, 0), (-.31, .2, 0), (-.22, .42, 0), (0, .5, 0), (.22, .42, 0), (.31, .2, 0), (.3, .06, 0)])
p.extrude("Wood", [(q.x, q.y) for q in o] + [(.18, 0), (.14, -.1), (.16, -.2), (-.16, -.2), (-.14, -.1), (-.18, 0)], "x", -2, 2, (False, False))
p.save(size=(4, .7, .62), floor=False, pixels=512)
