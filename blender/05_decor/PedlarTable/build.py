"""The pedlar's low table, 8.4 long: a red cloth with a fringe over it, and what he sells: a strongbox, bottles, a pair of
scales, books, coins, a clock. The ends of the board stay free for the game's candelabra. Front -y (towards the buyer)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("PedlarTable", tile=3, fine=.6)
W, D, H = 8.4, 2.6, 3.1                                        # H: top of the board, where the candelabra stand
p.box("Wood", (W - .1, D - .1, .16), (0, 0, H - .1))
for x in (-1, 1):
    for y in (-1, 1):
        p.leg(x * (W / 2 - .35), y * (D / 2 - .3), H - .18, .34)
p.box("Wood", (W - .7, .14, .3), (0, D / 2 - .3, H - .33))
# the cloth: one sheet over the board, hanging in folds in front and at the ends
n = 96
half = [(math.copysign(min(abs(a), 1), a), math.copysign(min(abs(b), 1), b)) for a, b in [(1.42 * math.cos(t), 1.42 * math.sin(t)) for t in [2 * math.pi * (i + .5) / n for i in range(n)]]]
def hem(k, z, wave):
    out = []
    for i, (a, b) in enumerate(half):
        w = wave * (math.sin(i * 1.05) + .4 * math.sin(i * .47 + 1))
        out.append((a * (W / 2 + .03 + k + w), b * (D / 2 + .03 + k + w), z + (.05 * math.sin(i * .52) if z < 2.5 else 0)))
    return out
p.rings("Cloth", [hem(.2, .75, .17), hem(.16, 1.5, .13), hem(.09, 2.4, .06), hem(.03, 2.95, .01), hem(0, H - .02, 0), hem(-.05, H, 0)], 2, (False, True), False)
for i, (x, y, z) in enumerate(hem(.2, .78, .17)):               # fringe
    if y < D / 2 - .1 or abs(x) > W / 2:
        p.box("Brass", (.06, .06, .2), (x, y, z - .1), chamfer=False)
band = hem(.2, 1.02, .155)
p.tube("Brass", band + band[:1], .035, 4)


def bottle(x, y, z, k=1., mat="Copper"):
    p.lathe(mat, [(.17 * k, z), (.19 * k, z + .05 * k), (.19 * k, z + .42 * k), (.07 * k, z + .6 * k), (.06 * k, z + .8 * k), (.085 * k, z + .82 * k), (.08 * k, z + .9 * k)], (x, y, 0), 9, (True, True))


def coins(x, y, z, n, r=.11):
    for i in range(n):
        a = p.rng.uniform(0, 6.3)
        p.lathe("Brass", [(r, 0), (r, .035)], (x + .012 * math.cos(a), y + .012 * math.sin(a), z + i * .036), 9, (i == 0, True))


# strongbox, open, with coins in it
x, y = -1.75, -.15
p.box("Wood", (1.5, 1.0, .62), (x, y, H + .31), (0, 0, 8))
for s in (-.5, 0, .5):
    p.m = move(x, y, H) @ turn("Z", 8)
    p.box("Iron", (.12, 1.04, .66), (s * 1.1, 0, .32))
    p.m = None
p.m = move(x, y, H + .62) @ turn("Z", 8) @ move(0, .5, 0) @ turn("X", -62)
p.box("Wood", (1.5, 1.0, .1), (0, -.5, .05))
for s in (-.5, 0, .5):
    p.box("Iron", (.12, 1.04, .14), (s * 1.1, -.5, .05))
p.m = move(x, y, H) @ turn("Z", 8)
p.box("Brass", (1.3, .8, .06), (0, 0, .62), chamfer=False)
for i in range(16):
    p.lathe("Brass", [(.1, 0), (.1, .03)], (p.rng.uniform(-.55, .55), p.rng.uniform(-.3, .3), .64 + .012 * i % .08), 8, (False, True))
p.box("Brass", (.24, .06, .26), (0, -.52, .5))
p.m = None
# scales
x, y = .1, .1
p.lathe("Brass", [(.42, H), (.42, H + .07), (.18, H + .16), (.07, H + .3), (.05, H + 1.0), (.09, H + 1.08), (.05, H + 1.2), (.05, H + 1.9), (.1, H + 1.98), (.02, H + 2.12)], (x, y, 0), 14, (True, True))
p.tube("Brass", [(x - .95, y, H + 1.72), (x - .5, y, H + 1.84), (x, y, H + 1.8), (x + .5, y, H + 1.88), (x + .95, y, H + 1.88)], .035, 5)
for s, z in ((-1, 1.72), (1, 1.88)):
    for i in range(3):
        a = 2 * math.pi * i / 3 + .4
        p.tube("Brass", [(x + s * .95, y, H + z), (x + s * .95 + .3 * math.cos(a), y + .3 * math.sin(a), H + z - 1.0)], .01, 3)
    p.lathe("Brass", [(.02, z - 1.12), (.2, z - 1.1), (.33, z - .99), (.34, z - 1.0), (.19, z - 1.13), (.02, z - 1.15)], (x + s * .95, y, H), 16)
coins(x - .95, y, H + .64, 4)
# books with a candle stub, bottles, a little clock, papers, coins in stacks
for i, (w, d, h, a) in enumerate(((1.0, .75, .2, 14), (.9, .68, .16, -6), (.85, .62, .22, 22))):
    z = H + (0, .2, .36)[i]
    p.box("Leather" if i != 1 else "Cloth", (w, d, h), (2.1, .3, z + h / 2), (0, 0, a))
    p.box("Card", (w - .04, d - .08, h - .07), (2.12, .27, z + h / 2), (0, 0, a), chamfer=False)
for x, y, k, mat in ((1.35, -.65, 1.15, "Copper"), (1.75, -.78, .85, "Iron"), (-.62, .75, 1.3, "Iron"), (-.25, .85, 1.0, "Copper"), (-2.75, .55, 1.2, "Copper")):
    bottle(x, y, H, k, mat)
p.m = move(2.12, .28, H + .58 + .33) @ turn("Z", -14) @ turn("X", 90)
p.lathe("Brass", [(.3, -.14), (.34, -.11), (.34, .11), (.3, .14)], (0, 0, 0), 16, (True, False))
p.m = move(2.12, .28, H + .58 + .33) @ turn("Z", -14)
p.picture("Dial", .56, .56, (0, -.145, 0), 22)
p.hoop("Brass", .06, .1, -.03, .03, (0, .42), 0, 360, 10)
for s in (-1, 1):
    p.tube("Brass", [(s * .18, 0, -.26), (s * .24, 0, -.34)], .04, 5)
p.m = None
p.box("Linen", (.8, .55, .02), (.35, -.85, H + .012), (0, 0, -12), chamfer=False)
p.box("Card", (.6, .42, .02), (.55, -.72, H + .03), (0, 0, 18), chamfer=False)
for x, y, k in ((-.45, -.85, 5), (-.72, -.7, 8), (-.62, -1.0, 3), (-.9, -.92, 2)):
    coins(x, y, H, k)
p.save()
