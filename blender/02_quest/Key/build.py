"""Heavy brass door key, lying along the floor, its bow to the back."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Key", tile=.8)
p.tube("Brass", [(.13 * math.cos(a), .43 + .15 * math.sin(a), 0) for a in [math.radians(-90 + i * 36) for i in range(11)]], .036, 5)
for a in (30, 150, 270):   # trefoil inside the bow
    p.ball("Brass", (.12, .12, .06), (.055 * math.cos(math.radians(a)), .43 + .06 * math.sin(math.radians(a)), 0), 6, 3)
p.tube("Brass", [(0, .29, 0), (0, -.6, 0)], .036, 6)
for y, r in ((.27, .062), (.18, .05), (-.36, .05)):
    p.tube("Brass", [(0, y + .025, 0), (0, y - .025, 0)], r, 6)
p.box("Brass", (.17, .09, .045), (.095, -.52, 0))
p.box("Brass", (.13, .06, .045), (.075, -.42, 0))
p.box("Brass", (.05, .05, .045), (.155, -.56, 0))
p.save(pixels=512, floor=False)
