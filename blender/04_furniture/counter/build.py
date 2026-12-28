"""Kitchen counter: thick marble on panelled cupboards."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("counter")
W, H, D = 12.6, 3.1, 2.2
p.box("Wood", (W - .3, D - .4, .3), (0, .08, .15))
p.box("Wood", (W - .1, D - .2, H - .5), (0, .05, (H + .12) / 2))
p.box("Marble", (W, D, .2), (0, 0, H - .1))
p.box("Marble", (W, .1, .02), (0, D / 2 - .05, H - .01))
n = 6
for i in range(n):
    x = (i - (n - 1) / 2) * (W - .3) / n
    p.door((W - .3) / n - .14, .5, (x, -D / 2 + .15, H - .55), 0)
    p.box("Brass", (.4, .07, .07), (x, -D / 2 + .02, H - .55))
    p.door((W - .3) / n - .14, 1.75, (x, -D / 2 + .15, 1.3), 1 if i % 2 else -1)
p.save(size=(W, H, D))
