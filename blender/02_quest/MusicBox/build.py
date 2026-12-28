"""Wooden music box: a dancer in a tutu turns before the mirror in the lid; the pinned drum and its comb show beside her."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from clay import Clay
from figures import dancer, scale
p = Piece("MusicBox", tile=1, fine=.75)
W, D = 1.1, .8
# box: moulded foot and rim, sunk panels with a brass line, corner mounts
p.box("Wood", (W + .1, D + .1, .05), (0, 0, .085))
p.box("Wood", (W + .05, D + .05, .035), (0, 0, .125))
for s in (-1, 1):
    p.box("Wood", (W, .06, .33), (0, s * (D / 2 - .03), .3))
    p.box("Wood", (.06, D - .1, .33), (s * (W / 2 - .03), 0, .3))
    p.box("Wood", (W + .03, .085, .03), (0, s * (D / 2 - .03), .475))
    p.box("Wood", (.085, D - .1, .03), (s * (W / 2 - .03), 0, .475))
    for t in (-1, 1):
        p.lathe("Brass", [(.0, .0), (.045, .005), (.062, .03), (.05, .055), (.03, .065)], (s * (W / 2 - .05), t * (D / 2 - .05), 0), 12, (False, True))
        for z in (.17, .44):                       # corner mounts
            p.box("Brass", (.13, .012, .05), (s * (W / 2 - .06), t * (D / 2 + .003), z))
            p.box("Brass", (.012, .13, .05), (s * (W / 2 + .003), t * (D / 2 - .06), z))
        p.box("Brass", (.045, .014, .3), (s * (W / 2 - .02), t * (D / 2 + .002), .305))


def frame(mat, w, h, t, y, z, deep=.012):          # a thin rectangle of strips on a face that looks to -Y
    for s in (-1, 1):
        p.box(mat, (w, deep, t), (0, y, z + s * (h - t) / 2), chamfer=False)
        p.box(mat, (t, deep, h - 2 * t), (s * (w - t) / 2, y, z), chamfer=False)


for turned, w in ((0, W - .3), (90, D - .28), (180, W - .3), (270, D - .28)):
    p.m = turn("Z", turned)
    y = -(D if turned % 180 == 0 else W) / 2
    frame("Brass", w, .2, .012, y - .002, .305, .01)
    if turned != 90:
        for s in (-1, 1):                          # a leaf spray on each side of the middle
            for k in range(4):
                q = p.m
                p.m = q @ move(s * (.12 + k * .055), y - .003, .305 + (.02 if k % 2 else -.02)) @ turn("Y", s * (60 if k % 2 else 120))
                p.ball("Brass", (.022, .012, .07), (0, 0, 0), 6, 4)
                p.m = q
p.m = None
p.rings("Brass", [[(a * k, y, .305 + b * k) for a, b in ring(.075, 20, 0, .095)] for y, k in ((-D / 2 - .001, 1), (-D / 2 - .014, .92), (-D / 2 - .02, .7))], 1)
p.ball("Void", (.03, .01, .03), (0, -D / 2 - .02, .32), 8, 4)
p.box("Void", (.012, .008, .05), (0, -D / 2 - .021, .29), chamfer=False)
# inside: red velvet with a piped edge, the works on the right
p.box("Cloth", (W - .12, D - .12, .03), (0, 0, .4))
p.tube("Cloth", [(s * (W / 2 - .08), t * (D / 2 - .08), .418) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], .014, 6)
p.box("Brass", (.34, .5, .012), (.31, 0, .42))
p.m = move(.27, 0, .47) @ turn("X", 90)
p.lathe("Brass", [(.0, -.2), (.045, -.2), (.045, .2), (.0, .2)], (0, 0, 0), 18)
for i in range(9):                                 # pins on the drum
    for k in range(3):
        a = (i * 2.4 + k * 2.1) % 6.28
        p.box("Steel", (.012, .012, .012), (.048 * math.cos(a), .048 * math.sin(a), -.18 + i * .045), chamfer=False)
p.m = None
for i in range(13):
    p.box("Steel", (.1, .013, .008), (.375, -.18 + i * .03, .478), chamfer=False)
p.box("Steel", (.05, .4, .05), (.435, 0, .455))
for s in (-1, 1):
    p.box("Brass", (.05, .02, .09), (.27, s * .215, .46))
# crank
p.tube("Brass", [(W / 2 - .02, 0, .305), (W / 2 + .07, 0, .305)], .02, 10)
p.tube("Brass", curve([(W / 2 + .065, 0, .305), (W / 2 + .075, .05, .345), (W / 2 + .07, .11, .43)]), .014, 8)
p.tube("Brass", [(W / 2 + .06, .11, .43), (W / 2 + .1, .11, .43)], .011, 8)
p.ball("Enamel", (.075, .045, .045), (W / 2 + .13, .11, .43), 10, 6)
# lid, leaning back on two hinges
p.m = move(0, D / 2 - .02, .49) @ turn("X", -14)
p.box("Wood", (W, .05, .7), (0, .03, .35))
for s in (-1, 1):
    p.box("Wood", (W, .06, .06), (0, -.015, .35 + s * .32))
    p.box("Wood", (.06, .06, .58), (s * (W / 2 - .03), -.015, .35))
    p.box("Brass", (.12, .012, .08), (s * .32, .06, .05))
frame("Brass", W - .13, .57, .03, -.004, .35, .02)
for i in range(22):                                # beading round the mirror
    a, b = i % 11 / 5 - 1, 1 if i < 11 else -1
    p.ball("Brass", (.02, .014, .02), (a * (W / 2 - .13), -.016, .35 + b * .24), 5, 3)
lid = p.m
# the turntable and the dancer
p.m = None
p.lathe("Brass", [(.17, .416), (.17, .43), (.155, .436), (.15, .45), (.03, .455), (.028, .485)], (-.17, -.03, 0), 28, (False, True))
for i in range(28):
    a = i * 2 * math.pi / 28
    p.box("Brass", (.018, .018, .014), (-.17 + .172 * math.cos(a), -.03 + .172 * math.sin(a), .423), rot=(0, 0, math.degrees(a)), chamfer=False)
c = Clay((-.18, -.12, -.01), (.18, .1, .74), .0034)
place = move(-.17, -.03, .483) @ turn("Z", 14)
c.at = scale(.66)
dancer(c)
c.at = None
p.m = place
p.clay("Enamel", c, 2000)
S = scale(.66)
p.m = place @ S
p.ball("Hair", (.112, .108, .1), (0, .02, .955), 12, 7)
p.ball("Hair", (.08, .075, .075), (0, .062, .985), 10, 6)
for i in range(14):                                # bodice trimming and a wreath of beads
    a = i * 2 * math.pi / 14
    p.ball("Brass", (.014, .014, .014), (.058 * math.cos(a), .015 + .056 * math.sin(a), .99 + .008 * math.sin(a)), 5, 3)
n = 56
for z, r, k in ((.578, .2, .012), (.56, .25, .015), (.54, .225, .015)):          # three layers of tulle
    p.rings("Linen", [[(q * math.cos(2 * math.pi * i / n), q * math.sin(2 * math.pi * i / n), z + dz + (w if i % 2 else -w)) for i in range(n)] for q, dz, w in ((.05, .01, 0), (r * .6, .008, k * .4), (r, -.012, k), (r * .6, .002, k * .4), (.05, .002, 0))], None, (False, False))
p.rings("Cloth", [[(a * math.cos(2 * math.pi * i / 20), y + b * math.sin(2 * math.pi * i / 20), z + .012 * math.cos(4 * math.pi * i / 20) * (z > .77)) for i in range(20)]      # the bodice
        for z, a, b, y in ((.585, .068, .056, .006), (.62, .055, .046, .004), (.66, .06, .05, 0), (.7, .078, .073, -.008), (.735, .09, .088, -.014), (.765, .084, .074, -.006), (.785, .068, .05, .004))], 2, (False, False))
for z in (.61, .65, .69, .73):                     # laced down the front
    p.ball("Brass", (.012, .01, .012), (0, -.046 - (z - .61) * .46, z), 5, 3)
p.m = None
p.part("Mirror")
p.m = lid
p.rings("Mirror", [[(a, y, .35 + b) for a, b in ((-W / 2 + .1, -.25), (W / 2 - .1, -.25), (W / 2 - .1, .25), (-W / 2 + .1, .25))] for y in (-.012, .0)], 0)
p.save(pixels=1024)
