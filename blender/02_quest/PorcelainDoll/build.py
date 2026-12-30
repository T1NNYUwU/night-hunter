"""Porcelain doll sitting with her hands in her lap: ringlets, a lace-edged bonnet, a crack across the brow.
The shape of head and hands comes from MakeHuman (CC0), its glaze is painted in figure.py: run that first."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *
from clay import Clay
from kit import Piece

p = Piece("PorcelainDoll", tile=.8)
# hair: smooth from a middle parting, then ringlets before and behind the ears
h = Clay((-.26, -.3, .6), (.26, .26, 1.2), .0055)
h.ball((0, -.035, .965), (.375, .47, .35), k=0)
h.ball((0, -.15, 1.05), (.29, .27, .19), k=.03)
h.ball((0, -.27, .87), (.29, .34, .325), k=.02, cut=True)
h.limb([(0, -.27, 1.05), (0, -.2, 1.1), (0, -.1, 1.14), (0, .1, 1.13)], .006, k=.012, cut=True)
p.clay("Hair", h, 1300)
for s in (-1, 1):
    for i, (x, y) in enumerate(((.172, -.135), (.195, -.08), (.205, -.01), (.195, .06))):
        n, low = 30, .30 + .02 * (i % 2)
        p.tube("Hair", [(s * (x + .018 * math.cos(q * .9 + i)), y + .018 * math.sin(q * .9 + i), .9 - low * q / (n - 1)) for q in range(n)], .021, 4, .012)
# bonnet: a swept shell, open under the chin, its edge pleated
C = (0, .965)
n = 108
rows = []
for i in range(n + 1):
    t = math.radians(-38 + 256 * i / n)
    wave = math.cos(i * math.pi / 2)
    prof = [(.2, -.125), (.21, -.02), (.2, .09), (.15, .17), (.03, .205), (.03, .19), (.14, .155), (.188, .08), (.196, -.02), (.186, -.12)]
    rows.append([(C[0] + r * math.cos(t), y, C[1] + r * math.sin(t)) for r, y in prof])
p.rings("Cloth", rows[::3], None, (True, True), False)
rows = []
for i in range(n + 1):
    t = math.radians(-38 + 256 * i / n)
    w = math.cos(i * math.pi / 2)
    rows.append([(C[0] + r * math.cos(t), y, C[1] + r * math.sin(t)) for r, y in ((.186, -.115), (.225, -.14 + .009 * w), (.268, -.15 + .02 * w), (.266, -.142 + .02 * w), (.225, -.13 + .009 * w), (.2, -.105))])
p.rings("Linen", rows, None, (True, True), False)
band = [[(C[0] + r * math.cos(t), y, C[1] + r * math.sin(t)) for r, y in ((.2, -.13), (.212, -.128), (.214, -.1), (.2, -.1))] for t in [math.radians(-38 + 256 * i / 36) for i in range(37)]]
p.rings("Leather", band, None, (True, True), False)
for s in (-1, 1):                                          # its ribbons, tied under the chin
    p.tube("Leather", [(s * .16, -.115, .84), (s * .12, -.17, .74), (s * .04, -.205, .69), (0, -.21, .685)], .009, 5)
    p.leaf("Leather", [(0, -.215, .685), (s * .05, -.225, .705), (s * .09, -.215, .69), (s * .06, -.23, .675), (0, -.218, .683)], [.02, .04, .05, .04, .02], .008, (0, 0, 1))
    p.leaf("Leather", [(0, -.215, .685), (s * .025, -.205, .62), (s * .035, -.2, .55)], [.012, .03, .034], .006, (1, 0, 0))
# dress
d = Clay((-.46, -.55, 0), (.46, .42, .74), .0065)
d.fold([(0, .41, .4, -.06, .045), (.1, .37, .36, -.05, .04), (.24, .24, .22, -.03, .028), (.36, .135, .115, -.02, .012), (.5, .15, .115, -.02, .004), (.63, .14, .095, -.02, 0), (.7, .07, .07, -.02, 0)], 13, k=0, seed=2)
d.both = True
d.ball((.16, -.02, .62), (.17, .17, .16), k=.02)           # puffed sleeves
d.limb([(.175, -.03, .56), (.23, -.085, .43), (.18, -.195, .345)], [.05, .04, .042], k=.02)
d.limb([(.08, -.2, .1), (.1, -.36, .1), (.105, -.42, .09)], [.1, .085, .075], k=.03)
for i in range(3):
    d.score([(.03 + i * .035, -.2, .6), (.02 + i * .03, -.2, .42)], .008, .005, reach=.12)
p.clay("Cloth", d, 2900)
p.lathe("Linen", [(.41, .012), (.435, .02), (.41, .05), (.38, .06)], (0, -.06, 0), 26)
wide = []
for i in range(73):                                        # lace collar, pleated
    t, w = math.radians(5 * i), math.cos(i * math.pi / 2)
    wide.append([(r * math.cos(t), -.03 + r * .85 * math.sin(t), z) for r, z in ((.075, .715), (.13, .7 + .004 * w), (.18, .662 + .014 * w), (.178, .655 + .014 * w), (.12, .685), (.075, .7))])
p.rings("Linen", wide, None, (False, False), False)
for s in (-1, 1):
    p.m = move(s * .172, -.205, .34) @ turn("Z", -s * 52) @ turn("X", 120)
    p.lathe("Linen", [(.036, -.005), (.054, .0), (.056, .012), (.036, .016)], (0, 0, 0), 14)
p.m = None
for i in range(3):
    p.ball("Brass", (.018, .012, .018), (0, -.145 + i * .006, .6 - i * .07), 6, 4)
# legs and buttoned boots
q = Clay((-.3, -.75, 0), (.3, -.1, .5), .0045)
q.both = True
q.limb([(.1, -.38, .1), (.115, -.52, .085), (.12, -.6, .075)], [.05, .045, .034], k=0)
p.clay("Linen", q, 260)
q = Clay((-.3, -.75, -.01), (.3, -.1, .5), .0045)
q.both = True
q.limb([(.12, -.55, .08), (.12, -.61, .07)], [.042, .04], k=.01)
q.limb([(.12, -.625, .055), (.125, -.655, .1), (.13, -.66, .15)], [.05, .048, .036], k=.01, flat=((1, 0, 0), .85))
p.clay("Leather", q, 560)
# the crack
line = [(.055, -.249, 1.05), (.05, -.257, 1.02), (.065, -.258, 1.0), (.058, -.262, .975), (.075, -.257, .958)]
p.tube("Void", line, .0016, 3, .0008)

a = Adopt("PorcelainDoll")
foot = [float(v) for v in open(os.path.join(SRC, "..", "doll", "flesh.txt")).read().split()]
for part, n in (("Face", 2300), ("Eyes", 200), ("Hand", 700)):
    a.take("../doll/flesh.glb", k=1, at=foot, faces=n, tone=(1, 1, 1, 1, 1) if part != "Eyes" else (.95, .6, 1, .97, .92), weld=True, whole=True, only=(part,))
a.kit(p, 1024)
a.save()
