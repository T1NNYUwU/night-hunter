"""Porcelain doll sitting with her hands in her lap, ringlets, a crack across the face."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from clay import Clay
from figures import hand, head, scale, spot
p = Piece("PorcelainDoll", tile=.8)
H = spot(0, -.05, .7, .4, 4) @ scale(1.06, 1.0, .95)
f = Clay((-.24, -.3, .56), (.24, .2, 1.12), .0042)
f.at = H
head(f, eyes="open")
f.ball((.17, -.24, .34), (.24, .2, .22), k=.1, pair=True)                                                # round cheeks
f.mark()
crack = [(.1, .66), (.13, .58), (.17, .55), (.18, .43), (.23, .38), (.2, .28), (.25, .22)]
line = [f.drop((x, -1, z), (0, 1, 0)) for x, z in crack]
f.score([(x, -.4, z) for x, z in crack], .012, .012, reach=.2, smooth=1)
f.score([(.18, -.4, .43), (.12, -.4, .37), (.09, -.4, .32)], .01, .01, reach=.2, smooth=1)
p.clay("Enamel", f, 3400)
p.m = H
for s in (-1, 1):
    p.ball("Void", (.075, .04, .085), (s * .126, -.352, .5), 10, 6)
    p.tube("Hair", [(s * .07, -.372, .565), (s * .13, -.388, .585), (s * .2, -.335, .57)], .006, 4)
p.tube("Cloth", [(-.05, -.408, .212), (-.02, -.427, .216), (0, -.426, .212), (.02, -.427, .216), (.05, -.408, .212)], .013, 6, .004)
p.m = None
h = Clay((-.32, -.3, .5), (.32, .32, 1.2), .0055)
h.both = True
h.at = H
h.ball((0, .13, .66), (.84, .92, .86), k=0)
h.ball((0, -.42, .42), (.62, .72, .78), k=.03, cut=True)
h.mark()
for i in range(5):
    x = .03 + i * .085
    h.lock([(Vector((x * (.5 + t * .6) + .1 * t, -.9 + t * .5, 1.0 - t * .42 + .3 * (1 - t))), (0, 1 - .3 * (1 - t), -.9 * (1 - t))) for t in (0, .35, .7, 1)], .1, lift=.4)
for i in range(6):                                                                                       # ringlets
    a = math.radians(-22 + i * 24)
    x, y = .43 * math.cos(a), .12 + .42 * math.sin(a)
    n = 26
    h.limb([(x + .042 * math.cos(q * .95), y + .042 * math.sin(q * .95), .58 - q * .032) for q in range(n)], [.05 + .012 * math.sin(math.pi * q / n) for q in range(n)], k=.008, smooth=1)
p.clay("Hair", h, 3400)
for s in (-1, 1):                                                                                        # bow
    p.ball("Cloth", (.13, .05, .085), (s * .07, -.03, 1.115), 8, 5)
p.ball("Cloth", (.045, .06, .05), (0, -.03, 1.112), 6, 4)
d = Clay((-.44, -.5, 0), (.44, .4, .74), .0065)
d.fold([(0, .4, .4, -.06, .04), (.1, .36, .36, -.05, .035), (.24, .23, .22, -.03, .025), (.36, .135, .115, -.02, .01), (.5, .15, .115, -.02, .004), (.63, .13, .09, -.02, 0), (.7, .06, .06, -.02, 0)], 11, k=0, seed=2)
d.both = True
d.ball((.165, -.02, .6), (.15, .15, .15), k=.02)
d.limb([(.17, -.03, .56), (.225, -.08, .43), (.17, -.2, .34)], [.05, .04, .045], k=.02)
d.limb([(.08, -.2, .1), (.1, -.36, .1), (.105, -.42, .09)], [.1, .085, .075], k=.03)
for i in range(3):
    d.score([(.12 + i * .035, -.1, .67), (.13 + i * .04, -.1, .54)], .01, .006, reach=.12)
p.clay("Cloth", d, 2600)
p.lathe("Linen", [(.402, .012), (.425, .02), (.40, .05), (.372, .06)], (0, -.06, 0), 26)
p.lathe("Linen", [(.07, .705), (.15, .67), (.155, .655), (.08, .675)], (0, -.025, 0), 18)
l = Clay((-.3, -.75, 0), (.3, -.1, .5), .0045)
l.both = True
l.limb([(.1, -.38, .1), (.115, -.52, .085), (.12, -.6, .075)], [.05, .045, .034], k=0)
p.clay("Linen", l, 300)
l = Clay((-.3, -.75, -.01), (.3, -.1, .5), .0045)
l.both = True
l.limb([(.12, -.625, .055), (.125, -.655, .1), (.13, -.66, .15)], [.05, .048, .036], k=0, flat=((1, 0, 0), .85))
l.ball((.12, -.61, .05), (.085, .08, .085), k=.02)
p.clay("Leather", l, 500)
l = Clay((-.3, -.45, .2), (.3, -.1, .5), .0035)
l.both = True
l.at = move(.16, -.21, .335) @ turn("Z", 48) @ turn("X", 108) @ turn("Y", 180) @ scale(.15)
hand(l, (14, 22, 16), 3, (-20, 14))
p.clay("Enamel", l, 1300)
p.save(pixels=1024)
