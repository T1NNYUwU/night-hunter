"""The pedlar who sells from the wardrobe: a stout old man in a heavy coat, a wide hat, round spectacles and a great grey beard.
Our own figure. Fully dressed, nothing under the coat. Sits on the wardrobe's floor (z = 1), hands on his belly. Head turns on its own."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from clay import Clay
from figures import hand, head, scale
from kit import *

p = Piece("Merchant", tile=2.2)
p.part("Man")
# coat: belly, chest, sleeves, open in front
c = Clay((-3.1, -2.5, .9), (3.1, 1.8, 5.9), .036)
c.ball((0, .0, 2.75), (4.3, 3.7, 3.5), k=0)
c.ball((0, .2, 4.1), (3.7, 2.7, 2.6), k=.6)
c.limb([(-1.45, .25, 4.75), (0, .3, 5.0), (1.45, .25, 4.75)], [.62, .6, .62], k=.3)
c.both = True
c.limb([(1.7, .2, 4.65), (2.35, -.15, 3.75), (2.3, -.75, 3.05)], [.68, .62, .56], k=.16)
c.limb([(2.3, -.75, 3.05), (1.9, -1.45, 2.95), (1.42, -1.82, 3.0)], [.56, .46, .4], k=.1)
c.limb([(1.7, -1.62, 2.98), (1.54, -1.75, 3.0)], [.5, .5], k=.02)                           # turned cuff
c.limb([(.9, .2, 1.75), (1.6, -1.0, 1.75)], [.8, .74], k=.2)                                 # the skirts over his knees
c.limb([(1.6, -1.05, 1.7), (1.62, -1.3, 1.05)], [.7, .62], k=.12)
for i in range(4):                                                                           # creases
    c.score([(2.95 - i * .2, -.2, 3.5 + i * .1), (2.3 - i * .1, -.85, 3.35 + i * .16), (1.75, -.9, 3.7 + i * .12)], .09, .05, reach=.7)
    c.score([(1.9, -1.9, 2.5 - i * .24), (2.35, -1.2, 2.45 - i * .28), (2.7, -.4, 2.7 - i * .2)], .1, .045, reach=.8)
c.both = False
c.limb([(0, -1.05, 5.5), (0, -1.45, 4.6), (0, -1.95, 3.9), (0, -2.2, 2.7), (0, -2.1, 1.0)], [.42, .6, .85, 1.0, 1.05], k=.1, cut=True)
p.clay("Rag", c, 3400)
v = Clay((-1.7, -2.2, 1.0), (1.7, .6, 5.3), .036)                                            # waistcoat, tight over the belly
v.ball((0, .02, 2.75), (4.0, 3.62, 3.4), k=0)
v.ball((0, .2, 4.1), (3.4, 2.5, 2.4), k=.6)
v.score([(0, -2.5, 4.9), (0, -2.5, 1.1)], .05, .05, reach=1.6)
for z in (3.95, 3.45, 2.95, 2.45):
    v.score([(.08, -2.5, z), (.5, -2.4, z + .08), (1.0, -2.2, z + .22)], .07, .03, reach=1.6, pair=True)
p.clay("Cloth", v, 1500)
for z, y in ((4.0, -1.13), (3.5, -1.6), (3.0, -1.8), (2.5, -1.82), (2.05, -1.7)):
    p.ball("Brass", (.17, .1, .17), (.0, y - .02, z), 8, 5)
for s in (-1, 1):                                                                            # lapels
    p.leaf("Leather", curve([(s * .55, -.5, 5.25), (s * .78, -.93, 4.75), (s * .95, -1.27, 4.2), (s * .98, -1.55, 3.6)]), [.3, .42, .52, .56, .54, .48, .38, .26, .1, .06], .12, (1, -s * .55, 0))
# trousers and boots
b = Clay((-2.5, -2.4, .9), (2.5, -.4, 2.0), .03)
b.both = True
b.limb([(1.62, -1.35, 1.35), (1.62, -1.5, 1.22), (1.7, -2.05, 1.18)], [.36, .32, .27], k=.05)
b.ball((1.66, -1.8, 1.0), (.62, 1.05, .2), k=.03)
p.clay("Leather", b, 500)
# watch chain
p.tube("Brass", [(.05, -1.86, 2.75), (.45, -1.92, 2.5), (.9, -1.72, 2.62)], .03, 5)
# hands, resting on the belly
h = Clay((-1.8, -2.5, 2.3), (1.8, -1.2, 3.7), .019)
h.both = True
M = Matrix(((0, 0, -1, 0), (0, -1, 0, 0), (-1, 0, 0, 0), (0, 0, 0, 1)))
h.at = move(1.42, -1.84, 3.0) @ turn("Z", 12) @ M @ scale(-1.4, 1.45, 1.22)
hand(h, (10, 16, 12), 5, (-26, 12))
p.clay("Leather", h, 1300)                                                                   # worn gloves

p.part("Head", (0, .15, 5.3))
at = move(0, -.12, 5.2) @ scale(1.72, 1.6, 1.55)
f = Clay((-.85, -1.05, 4.9), (.85, .8, 6.9), .0135)
f.at = at
head(f, eyes="open", neck=False)
f.ball((.2, -.24, .33), (.25, .26, .25), k=.07, pair=True)                                   # full cheeks
f.ball((0, -.44, .36), (.15, .16, .14), k=.03)                                               # a broad nose
f.ball((.055, -.42, .35), (.09, .1, .08), k=.02, pair=True)
f.limb([(.07, -.34, .415), (.14, -.355, .395), (.2, -.31, .415)], .022, k=.02, pair=True)    # bags under the eyes
for i in range(2):
    f.score([(-.18, -.5, .67 + i * .05), (0, -.5, .685 + i * .05), (.18, -.5, .67 + i * .05)], .016, .012, reach=.25)
f.limb([(0, .1, .3), (0, .15, -.1)], [.3, .33], k=.1)
p.clay("Pedlar", f, 1700)
p.m = at
for s in (-1, 1):
    p.ball("Enamel", (.125, .125, .125), (s * .128, -.277, .5), 8, 5)
    p.ball("Void", (.056, .02, .056), (s * .124, -.337, .498), 8, 4)
    p.hoop("Brass", .1, .117, -.455, -.437, (s * .137, .485), 0, 360, 22)                    # spectacles, low on the nose
    p.tube("Brass", [(s * .25, -.445, .5), (s * .32, -.3, .515), (s * .36, .02, .52)], .009, 5)
    p.leaf("Linen", [(s * .045, -.365, .565), (s * .13, -.385, .605), (s * .24, -.29, .57)], [.045, .06, .02], .045, (0, 0, 1))   # eyebrows
p.tube("Brass", [(-.035, -.447, .5), (0, -.462, .515), (.035, -.447, .5)], .009, 5)
p.m = None
# beard and moustache in locks
q = Clay((-1.0, -1.35, 4.0), (1.0, .5, 6.2), .0145)
q.at = at
q.limb([(.33, .0, .42), (.3, -.1, .22), (.18, -.26, .08), (0, -.33, .02)], [.05, .09, .13, .15], k=.06, pair=True)
q.limb([(0, -.33, .06), (0, -.4, -.18), (0, -.4, -.5)], [.24, .22, .03], k=.1, flat=((0, 1, 0), .7))
q.ball((0, -.42, .245), (.26, .2, .1), k=.05)
q.ball((0, -.47, .19), (.13, .1, .035), k=.02, cut=True)
q.limb([(.015, -.455, .275), (.12, -.43, .25), (.24, -.33, .2), (.33, -.25, .24)], [.04, .055, .042, .008], k=.02, pair=True)
for i in range(6):
    x = .02 + i * .052
    q.score([(x, -.6, .13 - i * .004), (x * 1.05 + .02, -.62, -.08), (x * .75, -.6, -.26 + i * .03), (x * .4, -.6, -.45 + i * .06)], .02, .028, reach=.4, pair=True)
for i in range(3):
    q.score([(.02, -.6, .29 - i * .022), (.13, -.6, .265 - i * .022), (.25, -.5, .21 - i * .012)], .011, .014, reach=.3, pair=True)
p.clay("Linen", q, 1700)
# hat: soft, wide, dented
n = 40
rows = []
for r, z, dip in ((.37, .8, 0), (.6, .765, .3), (.83, .75, 1), (.845, .765, 1), (.6, .795, .3), (.41, .835, 0), (.405, .9, 0), (.385, 1.05, 0), (.33, 1.17, -.2), (.2, 1.2, -.6), (.02, 1.17, -1)):
    rows.append([(at @ Vector((r * math.cos(t), .02 + r * math.sin(t) * 1.06, z - dip * .035 * math.cos(2 * t) + (.012 * math.sin(3 * t + 1) if dip else 0)))) for t in [2 * math.pi * i / n for i in range(n)]])
p.rings("Leather", rows, 2, (False, True), False)
p.m = at
p.lathe("Cloth", [(.412, .84), (.422, .85), (.415, .93), (.405, .935)], (0, .02, 0), 26)
p.m = None
# scarf round the neck
s = Clay((-1.4, -1.5, 4.4), (1.4, 1.4, 5.7), .03)
s.limb([(math.cos(a) * .92, .22 + math.sin(a) * .68, 5.14 + .1 * math.sin(a) + .05 * math.sin(3 * a)) for a in [math.pi * 2 * i / 12 for i in range(13)]], .27, k=.05)
for i in range(12):
    a = math.pi * 2 * i / 12
    s.score([(math.cos(a) * 1.3, .12 + math.sin(a) * 1.2, 5.3), (math.cos(a + .3) * 1.3, .12 + math.sin(a + .3) * 1.2, 4.8)], .05, .04, along=(math.cos(a), math.sin(a), 0), reach=.6)
p.part("Man")
p.clay("Cloth", s, 700)
way = move(0, .15, .25) @ scale(.88)                                                         # he has to fit between the shelves
for name, (bm, pivot) in list(p.parts.items()):
    for b in bm.values():
        bmesh.ops.transform(b, matrix=way, verts=b.verts)
    p.parts[name] = (bm, tuple(way @ Vector(pivot)))
p.save(floor=False)
