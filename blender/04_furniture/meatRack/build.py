"""Iron rack with hooks and chains. Empty, mostly."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("meatRack", tile=2.5)
W, H, D = 6, 7.5, 2.2
for s in (-1, 1):
    for t in (-1, 1):
        p.tube("Iron", [(s * (W / 2 - .12), t * (D / 2 - .1), 0), (s * (W / 2 - .12), 0, H - .15)], .11, 5)
    p.box("Iron", (.12, 1.5, .12), (s * (W / 2 - .12), 0, 2.4))
    p.ball("Rust", (.3, .3, .3), (s * (W / 2 - .15), 0, H - .15), 6, 4)
p.tube("Iron", [(-W / 2 + .1, 0, H - .25), (W / 2 - .1, 0, H - .25)], .12, 6)
p.box("Iron", (W - .3, .1, .1), (0, D / 2 - .42, 2.4))
def hook(x, low):
    p.box("Rust", (.06, .06, H - .3 - low), (x, 0, (H - .3 + low) / 2))
    p.tube("Steel", [(x, 0, low), (x, -.22, low - .35), (x, -.05, low - .6), (x, .2, low - .4)], .055, 4, .012)
for x, low in ((-2.2, 5.6), (-1.1, 5.0), (.1, 5.7), (1.2, 4.6), (2.2, 5.4)):
    hook(x, low)
p.rings("Rag", [[(1.2 + a, b, z) for a, b in ring(r, 8, 0, r * .75)] for z, r in ((4.35, .08), (4.0, .32), (3.0, .5), (1.9, .42), (1.3, .16))], 2)   # something wrapped in sacking
for z, r in ((3.75, .42), (2.4, .5)):
    p.lathe("Card", [(r, z - .05), (r + .03, z), (r, z + .05)], (1.2, 0, 0), 8)
p.save(size=(W, H, D))
