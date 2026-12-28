"""Steel and glass syringe, dull red inside. Needle to the front."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Adrenaline", tile=1)
p.part("Handle")
p.m = turn("X", 90)
p.lathe("Steel", [(.11, -.28), (.11, -.2)], (0, 0, 0), 8, (True, True))
p.lathe("Steel", [(.11, .3), (.11, .36), (.04, .43), (.012, .45), (.004, .8)], (0, 0, 0), 8, (True, True))
p.lathe("Steel", [(.03, -.72), (.03, -.2)], (0, 0, 0), 6)
p.lathe("Steel", [(.1, -.8), (.1, -.72)], (0, 0, 0), 8, (True, True))
p.box("Steel", (.42, .07, .04), (0, 0, -.26))
p.part("Glass")
p.m = turn("X", 90)
p.lathe("Glass", [(.1, -.2), (.1, .3)], (0, 0, 0), 8)
p.part("Fluid")
p.m = turn("X", 90)
p.lathe("Blood", [(.075, -.08), (.075, .29)], (0, 0, 0), 8, (True, True))
p.save(pixels=512, floor=False)
