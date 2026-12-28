"""Riveted boiler: rust, a fire door, a dead gauge."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("boiler", tile=3)
R = 2.6
p.box("Stone", (6, 6, .5), (0, 0, .25))
p.lathe("Rust", [(R, .5), (R, 6.9), (R * .82, 7.8), (R * .4, 8.35), (.55, 8.45), (.55, 9)], (0, 0, 0), 16, (False, True))
for z in (.75, 3.4, 6.7):
    p.lathe("Iron", [(R, z - .15), (R + .1, z - .15), (R + .1, z + .15), (R, z + .15)], (0, 0, 0), 16)
    for i in range(8):
        a = math.radians(i * 45 + 9)
        p.box("Iron", (.14, .1, .14), ((R + .13) * math.sin(a), -(R + .13) * math.cos(a), z), rot=(0, 0, math.degrees(a)))
p.box("Iron", (1.9, .5, 1.6), (0, -R + .02, 1.95))
p.door(1.5, 1.2, (0, -R - .22, 1.95), 0, "Iron", "Rust", .1)
p.box("Brass", (.3, .14, .12), (-.55, -R - .38, 1.95))
p.box("Void", (1.0, .03, .1), (0, -R - .375, 1.55))
p.m = move(0, -R + .02, 5) @ turn("X", 90)
p.lathe("Brass", [(.5, 0), (.5, .22), (.42, .24), (.42, .16)], (0, 0, 0), 10)
p.m = None
p.picture("Dial", .86, .86, (0, -R - .15, 5), 10)
p.tube("Copper", [(1.4, -1.9, 4.2), (1.7, -2.45, 4.2), (1.7, -2.45, 1.0), (1.4, -1.9, 1.0)], .13, 6)
p.tube("Copper", [(-R + .1, 0, 5.8), (-R - .3, 0, 5.8), (-R - .3, 0, .5)], .18, 6)
p.m = move(1.7, -2.6, 2.8) @ turn("X", 90)
p.lathe("Cloth", [(.3, 0), (.3, .07)], (0, 0, 0), 8, (True, True))
p.save(size=(6, 9, 6))
