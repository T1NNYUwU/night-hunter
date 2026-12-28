"""Dry-lipped marble fountain, black water in both bowls."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("fountain", tile=4, fine=.75)
p.lathe("Marble", [(4.5, 0), (4.5, .2), (4.3, .28), (4.2, .5), (4.32, .9), (4.2, 1.15), (4.5, 1.25), (4.5, 1.45), (4.35, 1.5), (4.0, 1.5), (3.95, 1.4), (3.9, .7)], (0, 0, 0), 24)
for i in range(16):
    p.m = turn("Z", i * 22.5) @ move(0, -4.24, .72)
    p.ball("Marble", (.5, .2, .5), (0, 0, 0), 8, 4)
p.m = None
p.lathe("Marble", [(1.1, .6), (1.1, .9), (.8, 1.05), (.55, 1.4), (.42, 1.8), (.62, 2.2), (.5, 2.5), (.9, 2.7), (1.7, 2.95), (2.0, 3.2), (2.02, 3.3), (1.9, 3.32), (1.8, 3.2)], (0, 0, 0), 20)
p.lathe("Marble", [(.5, 3.05), (.4, 3.3), (.24, 3.6), (.34, 3.9), (.22, 4.1), (.4, 4.35), (.42, 4.5), (.3, 4.6), (.18, 4.75), (.06, 5.0)], (0, 0, 0), 14, (False, True))
for i in range(4):
    p.m = turn("Z", i * 90)
    p.tube("Brass", [(0, -.36, 3.9), (0, -.6, 3.98), (0, -.72, 3.85)], .07, 6)
    p.ball("Marble", (.4, .34, .44), (0, -.34, 3.92))
    p.ball("Marble", (.5, .24, .6), (0, -.72, 2.35), 8, 5)
p.m = None
p.part("Water")
p.lathe("Moon", [(3.95, 1.2), (2, 1.21)], (0, 0, 0), 24, (False, True))
p.lathe("Moon", [(1.86, 3.22), (.6, 3.23)], (0, 0, 0), 20, (False, True))
p.save(size=(9, 5, 9))
