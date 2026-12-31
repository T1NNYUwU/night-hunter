"""The way into the grounds: two stone posts with a ball, the iron leaves standing open, a stretch of railing each side."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Gate", tile=5, fine=.7)
HALF = 9


def rail(a, b, high, n, mid=0):
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    ang = math.degrees(math.atan2(d.y, d.x))
    for z in (.7, high * .78):
        c = (a + b) / 2
        p.box("Iron", ((b - a).length, .16, .2), (c.x, c.y, z), rot=(0, 0, ang), chamfer=False)
    for i in range(n):
        q = a + (b - a) * (i + .5) / n
        h = high + mid * math.sin(math.pi * (i + .5) / n)
        p.rings("Iron", [[(q.x + k * x, q.y + k * y, z) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, z in ((.07, .2), (.07, h - .5), (.17, h - .35), (.01, h + .15))], 2, chamfer=False)


for s in (-1, 1):
    x = s * (HALF + 1.6)
    p.box("Stone", (3.2, 3.2, 1.2), (x, 0, .6))
    for i in range(6):
        p.box("Stone", (2.7, 2.7, 1.62), (x, 0, 2.0 + i * 1.66))
    p.box("Stone", (3.3, 3.3, .45), (x, 0, 11.3))
    p.box("Stone", (2.6, 2.6, .5), (x, 0, 11.75))
    p.lathe("Stone", [(.55, 12), (.45, 12.35), (.9, 12.8), (1.15, 13.5), (.9, 14.2), (.35, 14.6), (.001, 14.7)], (x, 0, 0), 12)
    rail((s * HALF, 0, 0), (s * (HALF - 2.2), 8.4, 0), 8.6, 11, 1.4)                # leaf, pushed open towards the house
    for j in range(2):
        a, b = HALF + 3.2 + j * 15, HALF + 3.2 + (j + 1) * 15 - 1.2
        rail((s * a, 0, 0), (s * b, 0, 0), 7.6, 17)
        p.box("Stone", (1.6, 1.6, 8.6), (s * (b + .8), 0, 4.3))
        p.box("Stone", (2.0, 2.0, .4), (s * (b + .8), 0, 8.8))
p.save(pixels=1024)
