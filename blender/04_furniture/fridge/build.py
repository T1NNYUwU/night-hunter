"""Old ice chest: enamel gone yellow, heavy brass latches, a door for the ice on top."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("fridge", tile=2.5)
W, H, D = 2.5, 6, 2.2
for s in (-1, 1):
    for t in (-1, 1):
        p.lathe("Iron", [(.08, 0), (.12, .35)], (s * (W / 2 - .2), t * (D / 2 - .25), 0), 6)
p.box("Enamel", (W - .06, D - .25, H - .55), (0, .1, H / 2 + .05))
p.box("Enamel", (W, D - .1, .2), (0, .04, H - .15))
p.box("Enamel", (W - .4, D - .5, .08), (0, .1, H - .04))
for z, h in ((2.1, 3.2), (4.75, 1.7)):
    p.door(W - .3, h, (0, -D / 2 + .24, z), 0, "Enamel", "Enamel", .12)
    p.box("Brass", (.5, .1, .16), (-W / 2 + .4, -D / 2 + .1, z))
    p.box("Brass", (.1, .16, .4), (-W / 2 + .5, -D / 2 + .08, z))
    for k in (-1, 1):
        p.box("Brass", (.34, .06, .2), (W / 2 - .28, -D / 2 + .1, z + k * h * .34))
p.box("Rust", (W - .02, .03, .35), (0, -D / 2 + .22, .5))
p.save(size=(W, H, D))
