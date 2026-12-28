"""The fireplaces: one build, four finishes. A carved surround, a brick hearth with an iron fireback and charred logs on iron dogs,
and an oak chimney breast up to the ceiling. What hangs over the mantel and stands on it are pieces of their own: see mantels.py.
Surround: "Fireplace" by Mark Bai (Sketchfab, CC BY 4.0), made light with weld.py ... 3500 2048 only=material."""
from kit import *
from adopt import Adopt

W, H, D = 9.4, 15, 3.4
B = D / 2
F = -B + 1.36                                          # back of the carved surround
TOP = 7.1                                              # top of the mantel shelf
face = B - 1.15                                        # front of the oak


def frame(p, w, z0, z1, x=0):
    """A moulding laid round a field, mitred at the corners."""
    P = []
    for sx, z, sz in ((-1, z0, 1), (1, z0, 1), (1, z1, -1), (-1, z1, -1), (-1, z0, 1)):
        P.append([(x + sx * (w / 2 - q), y, z + sz * q) for q, y in ((-.14, face + .02), (-.12, face - .14), (.02, face - .18), (.08, face - .09), (.2, face - .07), (.26, face + .02))])
    p.rings("Wood", P, None, (False, False), False)


def hearth(name, tone, side, panels=False):
    """tone: of the carving, see Adopt. side: kit material of the chimney behind it. panels: four small fields in the oak, where nothing hangs."""
    p = Piece(name + "_own", tile=4, fine=.6)
    p.box("BlackMarble", (W, D, .3), (0, 0, .15))
    for s in (-1, 1):                                      # chimney behind the marble, and the slanting cheeks of the hearth
        p.box(side, (1.75, B - F, TOP - .5), (s * 3.55, (B + F) / 2, .3 + (TOP - .5) / 2), chamfer=False)
        p.rings("Brick", [[(s * 2.7, F - .1, z), (s * 1.95, B - .3, z), (s * 2.7, B - .3, z)] for z in (.3, 5.4)], 1)
    p.box(side, (5.4, B - F, 1.5), (0, (B + F) / 2, 6.0), chamfer=False)
    p.box(side, (W - .7, B - F + .2, .42), (0, (B + F) / 2, TOP - .21))
    p.box("Brick", (5.4, .1, 5.2), (0, B - .25, 2.9))
    back = arch(3.3, .4, 2.9, 10, 1.0)                     # cast iron fireback: a raised rim, a rose
    p.extrude("Iron", back, "y", B - .42, B - .3)
    p.rings("Iron", [[(a * k, y, .4 + (b - .4) * k) for k, y in ((1, B - .42), (.98, B - .52), (.92, B - .52), (.9, B - .42))] for a, b in back], None, (False, False))
    for i in range(8):                                     # a star, long and short points by turns
        k = .95 - i % 2 * .4
        p.m = move(0, B - .43, 2.3) @ turn("Y", i * 45)
        p.rings("Iron", [[(-.13, 0, .2), (0, -.12, .2), (.13, 0, .2)], [(-.005, 0, .2 + k), (0, -.01, .2 + k), (.005, 0, .2 + k)]], 2, (False, False), False)
    p.m = None
    p.ball("Iron", (.5, .3, .5), (0, B - .43, 2.3), 4, 5)
    for x in (-1.45, 1.45):                                # iron dogs
        p.tube("Iron", [(x, 1.2, .8), (x, .1, .8), (x, -.35, .75), (x, -.5, .4)], .07, 6)
        p.lathe("Iron", [(.09, .5), (.13, .8), (.07, .95), (.07, 1.5), (.13, 1.6), (.07, 1.7)], (x, -.45, 0), 10)
        p.ball("Brass", (.34, .34, .34), (x, -.45, 1.85), 4, 7)
        for s in (-1, 1):
            p.tube("Iron", [(x, -.45, .75), (x + s * .3, -.5, .7), (x + s * .36, -.52, .34)], .06, 6)
    for y, z, a, r in ((.05, 1.08, 3, .23), (.62, 1.06, -5, .25), (.33, 1.46, 9, .2), (.5, 1.8, -14, .15)):
        p.m = move(0, y, z) @ turn("Z", a) @ turn("Y", 90)
        p.lathe("Dead", [(r * .92, -1.9), (r * 1.06, -.3), (r * .9, 1.85)], (0, 0, 0), 10, (True, True))
    p.m = None

    # chimney breast: oak, a sunk field with a moulded edge, two fluted columns, a deep cornice
    p.box("Wood", (W - .9, 1.15, 13.9 - TOP), (0, B - .575, (13.9 + TOP) / 2))
    p.box("Wood", (W - .5, 1.45, .45), (0, B - .725, TOP + .22))
    if panels:                                         # four small fields instead of a big one
        for x in (-1.45, 1.45):
            for z in (TOP + .8, TOP + 3.65):
                frame(p, 2.6, z, z + 2.6, x)
                p.box("Wood", (1.5, .16, 1.5), (x, face - .06, z + 1.3))
    else:
        frame(p, 5.5, TOP + .8, 13.35)
    for s in (-1, 1):
        x = s * 3.6
        p.box("Wood", (1.05, .75, .75), (x, face - .2, TOP + .8))
        p.box("Wood", (1.15, .85, .12), (x, face - .2, TOP + 1.22))
        p.lathe("Wood", [(.41, TOP + 1.27), (.42, TOP + 1.4), (.32, TOP + 1.5), (.29, TOP + 1.7)], (x, face - .2, 0), 16)
        p.flutes("Wood", .29, TOP + 1.7, 12.5, (x, face - .2), 14, .25)
        p.lathe("Brass", [(.31, 12.5), (.27, 12.66), (.3, 12.85), (.45, 13.2)], (x, face - .2, 0), 16)
        for a in (-3, -2, -1, 0, 1, 2, 3):                 # leaves of the capital, none at the back
            p.m = move(x, face - .2, 12.95) @ turn("Z", a * 45) @ move(0, -.33, 0) @ turn("X", 20)
            p.ball("Brass", (.2, .1, .42), (0, 0, 0), 6, 4)
        p.m = None
        p.box("Wood", (1.05, .9, .2), (x, face - .2, 13.3))
    p.box("Wood", (W - .6, 1.6, .5), (0, B - .8, 13.65))
    for i in range(23):
        p.box("Wood", (.2, .16, .22), ((i - 11) * .37, B - 1.66, 13.98), chamfer=False)
    p.box("Wood", (W - .5, 1.6, .2), (0, B - .8, 14.0))
    p.rings("Wood", [[(s * (W / 2 - .35 + o), B, z), (s * (W / 2 - .35 + o), B - 1.7 - o, z), (-s * (W / 2 - .35 + o), B - 1.7 - o, z), (-s * (W / 2 - .35 + o), B, z)] for s, o, z in ((1, 0, 14.1), (1, .06, 14.25), (1, .2, 14.4), (1, .22, 14.55), (1, .35, 14.72), (1, .35, 15))], None, (True, True))

    a = Adopt(name)
    a.take("../sketchfab/fireplace_carved/light.glb", w=W, h=TOP - .3, at=(0, (F - B) / 2, .3), faces=9999, tone=tone)
    a.kit(p, 2048)
    a.save()
