"""The mansion's front door: two oak leaves with raised panels and a lion's head knocker each, in the same carved oak and brass
as the lion's frame at the other end of the hall. Opening 10 x 9.6; each leaf turns on its outer edge (knockers: Poly Haven lion_head, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

W, H = 10, 9.6
p = kit.Piece("DoorFrame", tile=3)
block = p.box
p.box = lambda *a, **k: block(*a, chamfer=False, **k)


def field(w, z0, z1, x, side):
    """A raised panel: a moulding mitred at the corners, a sloping border, a flat middle. side -1 = towards the room."""
    y = side * .17
    P = []
    for sx, z, sz in ((-1, z0, 1), (1, z0, 1), (1, z1, -1), (-1, z1, -1), (-1, z0, 1)):
        P.append([(x + sx * (w / 2 - q), y + side * d, z + sz * q) for q, d in ((-.1, -.02), (-.08, .08), (.02, .11), (.1, .03), (.16, .0), (.34, .09), (.36, .09))])
    p.rings("Wood", P, None, (False, False), False)
    p.box("Wood", (w - .7, .06, z1 - z0 - .7), (x, y + side * .06, (z0 + z1) / 2))


def rose(x, y, z, r, mat="Brass"):
    p.m = move(x, y, z) @ turn("X", 90)
    p.lathe(mat, [(r, 0), (r, r * .16), (r * .8, r * .28), (r * .66, r * .14), (r * .34, r * .22), (r * .05, r * .44)], (0, 0, 0), 14)
    p.m = None


# the frame, standing 0.9 into the room
for s in (-1, 1):
    p.box("Wood", (1.7, .5, H + .3), (s * (W / 2 + .85), -.72, (H + .3) / 2))
    p.box("Wood", (.06, 1.0, H), (s * (W / 2 + .03), 0, H / 2))               # the lining of the wall
    p.box("Wood", (1.8, 1.25, 1.3), (s * (W / 2 + .9), -.95, .65))
    p.box("Wood", (1.9, 1.35, .16), (s * (W / 2 + .9), -.95, 1.36))
    p.box("Wood", (1.2, .08, .8), (s * (W / 2 + .9), -1.6, .65))
    at = (s * (W / 2 + .9), -1.08)
    p.lathe("Wood", [(.56, 1.44), (.56, 1.6), (.46, 1.68), (.5, 1.8), (.4, 1.9)], (*at, 0), 14)
    p.flutes("Wood", .4, 1.88, 8.5, at, 12, .34)
    p.lathe("Brass", [(.36, 8.44), (.42, 8.5), (.36, 8.57)], (*at, 0), 14)
    p.lathe("Wood", [(.35, 8.55), (.37, 8.85), (.54, 9.3)], (*at, 0), 14)
    for i in range(8):
        a = i * math.pi / 4
        c, d = math.cos(a), math.sin(a)
        p.leaf("Brass", [(at[0] + r * c, at[1] + r * d, z) for r, z in ((.37, 8.55), (.41, 8.78), (.48, 9.02), (.6, 9.22), (.68, 9.14))], [.16, .26, .24, .14, .03], .05, (-d, c, 0))
    p.box("Wood", (1.25, 1.2, .2), (*at, 9.42))
    rose(s * (W / 2 + .9), -1.66, 10.05, .34)
p.box("Wood", (W + 3.5, 1.3, 1.0), (0, -.95, 10.05))
for s in (-1, 1):
    p.box("Wood", (1.5, .08, .82), (s * (W / 2 + .9), -1.63, 10.05))
p.box("Brass", (W + 3.56, 1.34, .07), (0, -.95, 10.6))
p.box("Wood", (W + 3.3, 1.2, .3), (0, -.9, 10.76))
for i in range(27):
    p.box("Wood", (.24, .16, .18), ((i - 13) * .48, -1.56, 10.8))
p.box("Wood", (W + 4.0, 1.65, .24), (0, -1.05, 11.02))
R = (6.6 ** 2 + 1.15 ** 2) / 2.3
half = math.degrees(math.asin(6.6 / R))
mid = 11.12 + 1.15 - R
p.hoop("Wood", R - .28, R, -1.85, -.5, (0, mid), 90 - half, 90 + half, 22)
bow = [((R - .26) * math.cos(math.radians(a)), mid + (R - .26) * math.sin(math.radians(a))) for a in [90 - half * .93 + half * .93 * 2 * i / 16 for i in range(17)]]
p.extrude("Wood", [(bow[-1][0], 11.1), (bow[0][0], 11.1)] + bow, "y", -1.5, -.5)
rose(0, -1.5, 11.6, .34)
for f, y, z, n, step, dip in ((1, -1.55, 11.55, 8, .34, .03), (0, -1.62, 10.05, 10, .36, 0)):      # laurel in the pediment and along the lintel
    for s in (-1, 1):
        for i in range(n):
            for up in (-1, 1):
                p.m = move(s * (.55 + i * step), y, z - i * dip) @ turn("Y", s * (90 - up * 32))
                p.leaf("Brass", [(0, 0, -.05), (0, -.04, .17), (0, 0, .4)], [.02, .17, .02], .06, (1, 0, 0))
p.m = None
rose(0, -1.62, 10.05, .34)

# the leaves
for s, name in ((-1, "DoorRight"), (1, "DoorLeft")):       # (named as in the game: Blender x is minus Roblox x)
    p.part(name, (s * W / 2, 0, 0))
    x = s * (W / 4)
    p.box("Wood", (W / 2 - .03, .34, H - .05), (x, 0, H / 2 + .02))
    for side in (-1, 1):
        field(3.7, .75, 2.75, x, side)
        for k in (-1, 1):
            field(1.7, 3.55, 8.95, x + k * 1.0, side)
        p.box("Brass", (W / 2 - .5, .05, .42), (x, side * .19, .3))            # kicking plate
        for z in (1.75, 8.0):                                                  # long strap hinges with a leaf at the end
            p.box("Iron", (1.0, .07, .2), (s * (W / 2 - .6), side * .3, z + 1.38))
        p.m = move(s * .42, side * .2, 3.15) @ turn("X", 90 * -side)           # handle on its plate
        p.m = None
        p.box("Brass", (.34, .05, 1.0), (s * .42, side * .19, 3.9))
        p.tube("Brass", [(s * .42, side * .2, 3.7), (s * .42, side * .42, 3.72), (s * .42, side * .46, 3.95), (s * .42, side * .42, 4.18), (s * .42, side * .2, 4.2)], .045, 6)
        ringc = [(s * 2.5 + .36 * math.cos(t), side * (.42 - .06 * math.sin(t)), 6.0 + .36 * math.sin(t)) for t in [math.pi * (.12 + 1.76 * i / 14) + math.pi / 2 for i in range(15)]]
        p.tube("Brass", ringc, .055, 6)
p.box("Wood", (.24, .5, H - .05), (.02, 0, H / 2 + .02))                       # the strip that covers the joint, on one leaf

a = Adopt("FrontDoor")
for s, name in ((-1, "DoorRight"), (1, "DoorLeft")):
    a.part(name, (s * W / 2, 0, 0))
    a.take("lion_head", h=1.35, at=(s * 2.5, -.42, 5.75), faces=700, cut=.2, tone=(.75, .35, 1, .84, .52))
a.part("DoorFrame")
a.kit(p, 2048)
a.save()
