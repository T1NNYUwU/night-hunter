"""Three planks nailed over a small window. Origin in the middle."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("WindowBoards")
for z, a, w in ((2.4, 14, 6.6), (.1, -11, 6.4), (-2.3, 9, 6.6)):
    p.m = move(0, 0, z) @ turn("Y", -a)
    e = p.rng.uniform
    left = [(-w / 2 + e(0, .25), b) for b in (-.45, -.15, .1, .45)]
    right = [(w / 2 - e(0, .25), b) for b in (.45, .2, -.1, -.45)]
    p.extrude("Planks", left[::-1] + right[::-1], "y", -.125, .125)
    for s in (-1, 1):
        for b in (-.22, .22):
            p.m = move(0, 0, z) @ turn("Y", -a) @ move(s * (w / 2 - .5), -.12, b) @ turn("X", 90)
            p.lathe("Rust", [(.07, 0), (.06, .03), (.02, .045)], (0, 0, 0), 6, (False, True))
p.save(floor=False)
