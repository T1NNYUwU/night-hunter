"""Big open wardrobe the pedlar sells from: shelves of wares left and right, a lantern overhead. 9 x 10.5 x 5; doors hinge at x = +-4.5."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

W, D, H = 9.0, 5.0, 10.5
p = Piece("MerchantCase", tile=4, fine=.6)
p.part("Case")
F = -D / 2                                                     # the front
p.box("Wood", (W, D - .1, .7), (0, .05, .35))                  # plinth and floor
p.box("Wood", (W - .3, D - .4, .3), (0, .1, .85))
p.box("Planks", (W - .5, .2, 8.3), (0, D / 2 - .1, 4.95), grain=2)
for s in (-1, 1):
    p.box("Wood", (.3, D - .4, 8.3), (s * (W / 2 - .3), .15, 4.95), grain=2)
    p.lathe("Wood", [(.2, .72), (.22, .9), (.13, 1.0), (.17, 2.2), (.12, 5.0), (.15, 7.9), (.12, 8.6), (.2, 8.7), (.2, 8.9)], (s * (W / 2 - .2), F + .32, 0), 10)
p.box("Wood", (W - .1, D - .2, .3), (0, .1, 9.05))
p.box("Wood", (W + .2, D + .1, .2), (0, 0, 9.3))
p.box("Wood", (W + .5, D + .2, .16), (0, 0, 9.47))
for i in range(21):                                            # dentils
    p.box("Wood", (.2, .12, .16), ((i - 10) * .42, F - .02, 9.12), chamfer=False)
# the crest: a pointed gable between two scrolls, a rose in the middle, finials at the corners
p.extrude("Wood", [(-1.9, 9.55), (1.9, 9.55), (1.5, 9.68), (.9, 9.92), (.35, 10.3), (0, 10.5), (-.35, 10.3), (-.9, 9.92), (-1.5, 9.68)], "y", F + .15, F + .42)
p.m = move(0, F + .16, 9.92) @ turn("X", 90)
p.lathe("Wood", [(.3, 0), (.3, .05), (.22, .08), (.18, .04), (.08, .1)], (0, 0, 0), 14, (False, True))
p.m = None
for s in (-1, 1):
    p.tube("Wood", [(s * x, F + .28, z) for x, z in spiral(2.35, 9.86, .32, 270, 1.4)], .07, 6)
    p.tube("Wood", [(s * 2.35, F + .28, 9.57), (s * 3.1, F + .28, 9.66), (s * 3.75, F + .28, 9.58)], .07, 6)
    p.lathe("Wood", [(.2, 9.55), (.22, 9.62), (.1, 9.7), (.17, 9.9), (.09, 10.08), (.03, 10.25)], (s * 4.15, F + .3, 0), 10, (False, True))
    for z in (3.0, 4.7, 6.35):                                 # shelves either side of him
        p.box("Planks", (1.55, D - 1.2, .14), (s * 3.45, .5, z))
        for i in range(8):                                     # a little fretted edge
            p.ball("Wood", (.15, .06, .16), (s * (2.78 + i * .19), .5 - D / 2 + .6, z - .1), 6, 4)
p.box("Planks", (W - .9, 2.4, .16), (0, 1.1, 7.75))


def arch_line(x, y, z, w, h, r, mat="Wood"):
    """Pointed arch drawn as a rib: upright sides, then two arcs that meet."""
    low = z + h - w * .87
    left = [(x - w / 2 + w * (1 - math.cos(math.radians(a))), y, low + w * math.sin(math.radians(a))) for a in range(0, 61, 10)]
    right = [(2 * x - q[0], y, q[2]) for q in left[::-1]]
    p.tube(mat, [(x - w / 2, y, z)] + left + right[1:] + [(x + w / 2, y, z)], r, 5)


def bottle(x, y, z, k=1., mat="Copper"):
    p.lathe(mat, [(.17 * k, z), (.19 * k, z + .05 * k), (.19 * k, z + .45 * k), (.07 * k, z + .62 * k), (.06 * k, z + .82 * k), (.08 * k, z + .84 * k), (.08 * k, z + .9 * k)], (x, y, 0), 9, (True, True))


def tin(x, y, z, r=.2, h=.5, mat="Steel"):
    p.lathe(mat, [(r, z), (r, z + h * .1), (r * .95, z + h * .13), (r * .95, z + h * .85), (r * 1.04, z + h * .88), (r * 1.04, z + h)], (x, y, 0), 10, (True, True))


def clock(x, y, z):
    p.m = move(x, y, z + .42) @ turn("X", 90)
    p.lathe("Brass", [(.3, -.12), (.34, -.1), (.34, .1), (.3, .13)], (0, 0, 0), 14, (True, False))
    p.m = None
    p.picture("Dial", .56, .56, (x, y - .125, z + .42), 24)
    for s in (-1, 1):
        p.ball("Brass", (.22, .22, .16), (x + s * .17, y, z + .8), 8, 4)
        p.tube("Iron", [(x + s * .16, y, z + .16), (x + s * .24, y, z)], .035, 5)


for s, wares in ((1, ("clock", "tin", "bottle")), (-1, ("tin", "bottle", "clock"))):
    for z, kind in zip((3.07, 4.77, 6.42), wares):
        for i, x in enumerate((3.0, 3.5, 4.0)):
            y, x = -.95 + .12 * (i % 2), s * x
            if kind == "bottle":
                bottle(x, y, z, 1.05 + .15 * (i % 2), ("Copper", "Iron", "Brass")[i])
            elif kind == "tin":
                tin(x, y, z, .19, .45 + .15 * (i % 3), ("Steel", "Copper", "Rust")[i])
        if kind == "clock":
            clock(s * 3.05, -.9, z)
            clock(s * 3.85, -.75, z)
        p.box("Card", (.9, .8, .6), (s * 3.3, .4, z + .3), (0, 0, s * 8))
        p.box("Leather", (.7, .5, .8), (s * 3.95, .75, z + .4), (0, 0, -s * 5))
for i, x in enumerate((-3.4, -2.5, -1.5, 1.4, 2.3, 3.3)):      # along the top
    if i % 3 == 0:
        p.box("Leather", (.95, .75, .62), (x, .7, 8.14), (0, 0, 6 - i * 3))
    elif i % 3 == 1:
        tin(x, .6, 7.83, .28, .7, "Copper")
    else:
        bottle(x, .55, 7.83, 1.1, "Iron")
p.box("Cloth", (5.2, 3.2, .22), (0, .35, 1.1))                 # the cushion he sits on
# lantern on a hook
p.tube("Iron", [(1.95, F + .75, 8.9), (1.95, F + .75, 7.8)], .03, 5)
p.lathe("Iron", [(.03, 7.85), (.12, 7.78), (.3, 7.6), (.32, 7.56)], (1.95, F + .75, 0), 8, (True, True))
p.lathe("Iron", [(.3, 6.7), (.32, 6.74), (.3, 6.8)], (1.95, F + .75, 0), 8, (True, True))
for i in range(4):
    a = math.pi / 4 + i * math.pi / 2
    p.tube("Iron", [(1.95 + .27 * math.cos(a), F + .75 + .27 * math.sin(a), 6.75), (1.95 + .27 * math.cos(a), F + .75 + .27 * math.sin(a), 7.58)], .025, 4)
p.candle(1.95, F + .75, 6.8, .5, .11)

for name, s in (("DoorL", 1), ("DoorR", -1)):                  # (Roblox's -X is Blender's +x)
    p.part(name, (s * W / 2, F, 0))
    w, h, x, z = W / 2 - .04, 8.2, s * W / 4, 4.82
    p.box("Wood", (w, .16, h), (x, F - .1, z), grain=2)
    for q in (-1, 1):                                          # frame, two lancets with a quatrefoil over them, a carved foot
        p.box("Wood", (.3, .1, h), (x + q * (w / 2 - .15), F - .22, z), grain=2)
    for zz in (z - h / 2 + .2, z - h / 2 + 2.35, z + h / 2 - .2):
        p.box("Wood", (w - .1, .1, .3 if zz > 1 else .4), (x, F - .22, zz))
    for q in (-1, 1):
        arch_line(x + q * .92, F - .2, 3.25, 1.6, 4.1, .055)
        arch_line(x + q * .92, F - .2, 3.35, 1.3, 3.75, .035)
        p.lathe("Wood", [(.09, 3.2), (.05, 3.35), (.05, 5.8), (.09, 5.95)], (x + q * 1.72, F - .24, 0), 8)
        p.m = move(x + q * .92, F - .19, 6.2) @ turn("X", 90)
        for i in range(4):
            t = math.radians(45 + 90 * i)
            p.lathe("Wood", [(.13, 0), (.13, .03), (.08, .05), (.03, .02)], (.16 * math.cos(t), .16 * math.sin(t), 0), 8, (False, True))
        p.m = None
    arch_line(x, F - .2, 7.2, 1.3, 1.25, .045)
    p.rings("Wood", [[(x + a * (w / 2 - .45 - k), F - .18 - e, 1.9 + b * (.75 - k)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, e in ((0, .0), (.02, .08), (.14, .08), (.2, .02), (.3, .02), (.55, .1))], 0, caps=(False, True))
    p.box("Brass", (.12, .05, .7), (s * .3, F - .22, 5.0))
    p.ball("Brass", (.2, .2, .2), (s * .3, F - .33, 5.05), 8, 5)
    # inside: rails with keys and spoons hung up, seen when it stands open
    for zz in (3.0, 5.0, 7.0):
        p.box("Wood", (w - .5, .1, .22), (x, F + .03, zz), grain=0)
        for i in range(4):
            kx = x + (i - 1.5) * .85
            p.tube("Iron", [(kx, F + .1, zz - .02), (kx, F + .22, zz - .06), (kx, F + .2, zz + .06)], .025, 4)
            p.hoop("Brass", .1, .14, F + .15, F + .19, (kx, zz - .2), 0, 360, 12)
            p.box("Brass", (.05, .04, .5), (kx, F + .17, zz - .56), chamfer=False)
            p.box("Brass", (.16, .04, .06), (kx + .07, F + .17, zz - .74), chamfer=False)
p.save(floor=True)
