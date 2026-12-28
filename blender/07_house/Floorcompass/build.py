"""Compass rose inlaid in the hall floor, 42 wide."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Floorcompass", tile=8)
p.lathe("Marble", [(21, 0), (21, .03), (15, .03)], (0, 0, 0), 30)
p.lathe("BlackMarble", [(15, .03), (14, .03)], (0, 0, 0), 30)
p.lathe("Marble", [(14, .03), (.01, .03)], (0, 0, 0), 30)
for r in (20.4, 15.2, 13.8, 6.2):
    p.lathe("Brass", [(r - .12, .03), (r - .12, .05), (r + .12, .05), (r + .12, .03)], (0, 0, 0), 30)
def ray(a, long, wide, z, one, two):
    p.m = turn("Z", a)
    for s, mat in ((-1, one), (1, two)):
        p.sheet(mat, [(0, 0, z), (s * wide, long * .22, z), (0, long, z)], (0, 0, 1))
for i in range(8):
    ray(22.5 + i * 45, 11.5, 1.1, .035, "Stone", "BlackMarble")
for i in range(4):
    ray(45 + i * 90, 13.6, 1.8, .04, "Cloth", "Stone")
for i in range(4):
    ray(i * 90, 18.5, 2.6, .045, "BlackMarble", "Marble")
for i in range(48):
    p.m = turn("Z", i * 7.5)
    p.box("BlackMarble", (.35, 2.2 if i % 4 == 0 else 1.2, .012), (0, 17.9, .034), chamfer=False)
p.m = None
p.lathe("Brass", [(2.0, .05), (2.0, .06), (.01, .06)], (0, 0, 0), 24)
p.lathe("BlackMarble", [(1.7, .062), (.01, .062)], (0, 0, 0), 24)
p.save(size=None, pixels=2048)
