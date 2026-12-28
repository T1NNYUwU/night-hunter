"""Stone basin let into the counter, brass tap. The floor of this model is the counter top."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("sink", tile=2)
W, D = 2.0, 1.4
for s in (-1, 1):
    p.box("Enamel", (W, .14, .2), (0, s * (D / 2 - .07), .1))
    p.box("Enamel", (.14, D, .2), (s * (W / 2 - .07), 0, .1))
p.box("Enamel", (W - .2, D - .2, .03), (0, 0, .02))
p.lathe("Iron", [(.12, .03), (.12, .045)], (0, 0, 0), 8, (False, True))
p.box("Rust", (.2, .4, .012), (.02, .26, .036))
p.tube("Brass", [(0, D / 2 - .1, .15), (0, D / 2 - .1, .75), (0, D / 2 - .25, .92), (0, D / 2 - .5, .9), (0, D / 2 - .56, .75)], .05, 6)
for s in (-1, 1):
    p.tube("Brass", [(s * .4, D / 2 - .1, .15), (s * .4, D / 2 - .1, .4)], .045, 6)
    p.box("Brass", (.3, .07, .06), (s * .4, D / 2 - .1, .42))
    p.box("Brass", (.07, .3, .06), (s * .4, D / 2 - .1, .42))
p.save(pixels=512)
