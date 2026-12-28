"""Empty suit of armour on a plinth, both hands on a grounded sword."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("suitOfArmor", tile=1.6, fine=.85)
def turnon(mat, rows, x=0, y=0, n=12, caps=(False, False)):
    q = curve([(rx, z, ry) for rx, ry, z in rows])
    p.rings(mat, [[(x + a, y + b, v.y) for a, b in ring(v.x, n, 0, v.z)] for v in q], 2, caps)
p.box("Wood", (2.3, 2.0, .25), (0, 0, .125))
p.box("Wood", (2.1, 1.8, .15), (0, 0, .32))
for s in (-1, 1):
    x = s * .36
    p.rings("Steel", [[(x + a * w, y, .4 + b * h) for a, b in ((-1, 0), (1, 0), (.95, .5), (.5, 1), (-.5, 1), (-.95, .5))] for y, w, h in ((.25, .12, .3), (0, .16, .34), (-.3, .18, .2), (-.6, .1, .1))], 1)
    turnon("Steel", [(.14, .15, .6), (.2, .22, 1.1), (.23, .25, 1.45), (.17, .18, 1.75)], x)
    p.ball("Steel", (.42, .46, .4), (x, -.04, 1.85))
    p.m = move(x + s * .18, -.04, 1.85) @ turn("Y", 90)
    p.lathe("Brass", [(.13, -.02), (.12, .03), (.03, .05)], (0, 0, 0), 8, (True, True))
    p.m = None
    turnon("Steel", [(.18, .19, 1.95), (.25, .27, 2.4), (.28, .3, 2.85)], x)
    for i in range(3):    # tassets
        p.ball("Steel", (.56 - i * .02, .3, .34), (s * .3, -.24, 2.95 - i * .16))
    p.ball("Steel", (.72, .78, .62), (s * .82, .02, 4.62))      # pauldrons in three plates
    p.ball("Steel", (.6, .66, .5), (s * .92, 0, 4.38))
    p.ball("Steel", (.5, .54, .4), (s * .97, -.02, 4.18))
    p.tube("Steel", [(s * .95, 0, 4.4), (s * 1.08, -.05, 3.85), (s * 1.08, -.12, 3.55)], .17, 8)
    p.ball("Steel", (.42, .44, .42), (s * 1.08, -.12, 3.5))
    p.tube("Steel", [(s * 1.08, -.14, 3.5), (s * .75, -.55, 3.35), (s * .25, -.85, 3.25)], .18, 8, .13)
    p.ball("Steel", (.3, .3, .36), (s * .12, -.9, 3.2 + s * .1))
    for k in range(4):
        p.ball("Steel", (.22, .1, .09), (s * .08, -1.02, 3.08 + s * .1 + k * .08), 6, 3)
turnon("Steel", [(.5, .4, 2.85), (.44, .35, 3.15), (.42, .34, 3.35), (.6, .5, 3.95), (.62, .5, 4.35), (.42, .34, 4.75), (.24, .24, 4.85)], n=14)
p.tube("Steel", [(0, -.36, 3.3), (0, -.54, 3.95), (0, -.5, 4.4), (0, -.3, 4.8)], .035, 5)
turnon("Leather", [(.46, .37, 3.18), (.45, .36, 3.3)], n=14)
p.box("Brass", (.2, .06, .18), (0, -.37, 3.24))
turnon("Steel", [(.25, .27, 4.8), (.2, .22, 4.95), (.22, .24, 5.05)])
turnon("Steel", [(.22, .25, 5.05), (.3, .34, 5.25), (.32, .37, 5.6), (.26, .31, 5.9), (.1, .12, 6.08), (.02, .02, 6.1)], n=14, caps=(False, True))
p.rings("Steel", [[(a * w, y, z) for a, z in ((-1, 5.2), (0, 5.12), (1, 5.2), (1, 5.62), (0, 5.72), (-1, 5.62))] for y, w in ((-.2, .3), (-.38, .2), (-.5, .05))], 1)
for s in (-1, 1):
    p.box("Void", (.2, .05, .04), (s * .14, -.42, 5.56), rot=(0, 0, -s * 38), chamfer=False)
    for i in range(3):
        p.box("Void", (.03, .04, .12), (s * (.06 + i * .055), -.47 + i * .04, 5.34), rot=(0, 0, -s * 38), chamfer=False)
p.tube("Steel", [(0, -.32, 5.75), (0, -.2, 6.05), (0, .1, 6.15), (0, .35, 5.85)], .045, 5)
p.tube("Cloth", [(0, .15, 6.1), (0, .45, 6.2), (0, .65, 5.8), (0, .62, 5.3)], .1, 6, .03)
p.rings("Steel", [[(a * w, -1.0 + b * .03, z) for a, b in ((-1, 0), (0, -1), (1, 0), (0, 1))] for z, w in ((.4, .02), (.6, .08), (3.1, .1))], 2)
p.tube("Brass", [(-.5, -1.0, 3.02), (0, -1.0, 3.1), (.5, -1.0, 3.02)], .045, 6)
p.tube("Leather", [(0, -1.0, 3.1), (0, -1.0, 3.7)], .045, 6)
p.ball("Brass", (.17, .17, .17), (0, -1.0, 3.76))
p.save(size=None, most=14000)
