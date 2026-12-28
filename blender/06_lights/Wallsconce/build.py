"""Wall sconce: a carved back plate and one curling arm. Origin on the wall, at mid height."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Wallsconce", tile=1.2)
plate = curve([(0, -1.4, 0), (.2, -1.1, 0), (.18, -.7, 0), (.42, -.2, 0), (.45, .15, 0), (.25, .55, 0), (.22, .75, 0), (0, .95, 0)])
o = [(q.x, q.y) for q in plate] + [(-q.x, q.y) for q in plate[-2:0:-1]]
p.extrude("Brass", o, "y", -.08, 0)
p.extrude("Brass", [(a * .78, b * .86 - .03) for a, b in o], "y", -.13, -.07)
p.m = move(0, -.12, -.1) @ turn("X", 90)
p.lathe("Brass", [(.2, 0), (.2, .04), (.12, .08), (.15, .13), (.05, .2)], (0, 0, 0), 12, (False, True))
p.m = None
for i in range(8):
    p.m = move(0, -.16, -.1) @ turn("Y", i * 45)
    p.ball("Brass", (.1, .05, .22), (0, 0, .22), 6, 4)
p.m = None
p.tube("Brass", [(0, -.15, -.1), (0, -.45, -.42), (0, -.85, -.55), (0, -1.2, -.3), (0, -1.3, .1)], .05, 7, .035)
p.tube("Brass", [(0, y, z) for y, z in spiral(-.55, -.2, .2, 200, -1.3)], .025, 5)
p.lathe("Brass", [(.04, .05), (.14, .12), (.24, .2), (.26, .25), (.1, .24), (.12, .34), (.09, .36)], (0, -1.3, 0), 12, (False, True))
for i in range(8):
    p.ball("Brass", (.06, .06, .1), (.22 * math.cos(i * .785), -1.3 + .22 * math.sin(i * .785), .14), 5, 3)
p.candle(0, -1.3, .33, 1.07, .085)
p.save(size=None, floor=False)
