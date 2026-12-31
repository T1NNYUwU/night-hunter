"""What the pedlar wears and sits on. He himself is a Roblox R15 character 1.7 times a player's size (server: Merchant),
whose head, arms and hands show; this is the fur-trimmed robe that makes him huge, his cushions, and on the head a round
fur hat and a moustache. Robe: origin on the floor under him, the middle of his chest at z 3.7. Hat: pivot in the middle
of a head 2.04 wide at z 6.1. Front -y."""
import os
import random
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from clay import Clay, spline
from kit import *

p = Piece("Merchant", tile=2.6)
rng = random.Random(5)


def fur(path, r, n, long=.3, down=(0, 0, -1), mat="Hair"):
    """Hairs in tufts round a line, three triangles each: what makes a roll of fur read as fur."""
    b = bmesh.new()
    P = [Vector(q) for q in spline(path, 6)]
    far = [0]
    for u, w in zip(P, P[1:]):
        far.append(far[-1] + (w - u).length)
    for i in range(n):
        s = (i + rng.random()) / n * far[-1]
        k = next(j for j in range(len(P) - 1) if far[j + 1] >= s)
        t = k + (s - far[k]) / (far[k + 1] - far[k])
        q, d = P[k].lerp(P[k + 1], t - k), (P[k + 1] - P[k]).normalized()
        out = (Vector((rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1))).cross(d)).normalized()
        a = q + out * r * .93
        lie = (out * .5 + Vector(down) * .8 + d * rng.uniform(-.45, .45)).normalized()
        tip = a + lie * long * rng.uniform(.7, 1.3)
        u = lie.cross(out).normalized() * long * .17
        foot = [b.verts.new(v) for v in (a - u, a + u, a + out * long * .16 - lie * long * .1)]
        end = b.verts.new(tip)
        for i, j in ((0, 1), (1, 2), (2, 0)):
            f = b.faces.new((foot[i], foot[j], end))
            f.normal_update()
            if f.normal.dot((foot[i].co + foot[j].co) / 2 - (foot[0].co + foot[1].co + foot[2].co) / 3) < 0:
                f.normal_flip()
    p._add(mat, b, 2, chamfer=False, known=True)


p.part("Robe")
# cushions
q = Clay((-3.3, -2.7, -.1), (3.3, 2.3, 1.5), .045)
for x, y, z, w, d, h, a in ((-1.2, -.3, .42, 3.4, 4.0, .85, 6), (1.3, -.2, .44, 3.3, 3.9, .88, -8), (0, .2, .95, 4.4, 3.6, .8, 3)):
    q.ball((x, y, z), (w, d, h), rot=(0, 0, a), k=.03)
q.ball((0, 0, -.5), (9, 9, 1), k=.02, cut=True)
p.clay("Cloth", q, 500)
# the robe: wide folds from the shoulders over the belly down on the cushions
c = Clay((-3.9, -3.5, .3), (3.9, 2.4, 6.1), .04)
c.fold([(.55, 3.05, 2.4, -.1, .3), (1.0, 3.0, 2.4, -.1, .3), (1.6, 2.9, 2.35, -.12, .25), (2.4, 2.75, 2.3, -.15, .16), (3.3, 2.35, 2.1, -.08, .1), (4.2, 2.05, 1.75, .05, .08), (4.8, 1.95, 1.3, .15, .05), (5.1, 1.5, 1.05, .15, .02), (5.25, 1.1, .8, .15, 0)], 15, turn=.1, seed=7)
c.ball((0, -.35, 2.7), (4.5, 4.2, 3.3), k=.5)                                      # the belly under it
c.both = True
c.limb([(.9, -.3, 1.5), (2.2, -1.2, 1.55), (2.95, -1.75, 1.45)], [1.0, .95, .82], k=.35)      # his knees, wide apart; the shins cross in front
c.limb([(2.85, -1.9, 1.2), (1.6, -2.6, .95), (.2, -2.8, .85)], [.62, .55, .5], k=.3)
for i in range(5):                                                                # the cloth pulled over them
    c.score([(.9 + i * .22, -3.2, 2.35 - i * .2), (1.8 + i * .2, -3.2, 1.75 - i * .17), (2.7 + i * .12, -2.8, 1.75 - i * .2)], .12, .07, reach=1.6)
c.limb([(1.0, .1, 4.85), (1.75, .1, 4.65), (2.35, .05, 4.2)], [.45, .6, .72], k=.2)              # a cape over the shoulders, his arms come out under it
c.both = False
for s in (-1, 1):
    for i in range(4):
        c.score([(s * (1.1 + i * .3), -1.5, 4.9 - i * .12), (s * (1.4 + i * .22), -1.6, 4.0 - i * .1), (s * (1.5 + i * .15), -1.7, 3.3)], .12, .06, reach=1.2)
c.limb([(0, -1.0, 5.75), (0, -1.5, 4.9), (0, -2.1, 4.0), (0, -2.75, 2.8), (0, -3.2, 1.75)], [.4, .62, .8, .9, .6], k=.1, cut=True)
p.clay("Rag", c, 3300)
# the caftan inside it, tight over the belly
v = Clay((-1.7, -2.8, .7), (1.7, .6, 5.7), .036)
v.ball((0, -.32, 2.65), (4.3, 4.1, 3.5), k=0)
v.ball((0, .1, 4.05), (3.0, 2.5, 2.3), k=.7)
for z, w in ((4.3, .7), (3.75, 1.0), (3.2, 1.2), (2.1, 1.3), (1.6, 1.2)):
    v.score([(.1, -2.9, z), (w * .5, -2.8, z + .06), (w, -2.5, z + .22)], .1, .045, reach=1.8, pair=True)
v.score([(0, -2.9, 5.2), (0, -2.9, 1.0)], .06, .05, reach=2.2)
p.clay("Cloth", v, 1100)
for z, y in ((4.5, -1.1), (4.1, -1.42), (3.7, -1.8), (3.3, -2.1)):
    p.ball("Brass", (.22, .14, .22), (0, y - .02, z), 8, 5)
# sash, with a purse and keys
h = Clay((-2.0, -3.0, 2.2), (2.0, 0, 3.2), .03)
h.limb([(-1.75, -1.3, 2.75), (-1.0, -2.15, 2.68), (0, -2.43, 2.64), (1.0, -2.15, 2.68), (1.75, -1.3, 2.75)], .24, k=.03, flat=((0, 1, .1), .5))
for i in range(3):
    h.score([(-1.7, -3, 2.62 + i * .1), (0, -3, 2.52 + i * .1), (1.7, -3, 2.62 + i * .1)], .04, .035, reach=2)
p.clay("Leather", h, 420)
p.lathe("Leather", [(.05, 2.5), (.1, 2.42), (.09, 2.34), (.25, 2.12), (.3, 1.9), (.2, 1.72), (.05, 1.68)], (-.62, -2.5, 0), 10, (True, True))
# fur: collar and the edges of the robe down his front, cuffs
edge = [(.7, .85, 5.1), (1.12, .15, 5.08), (1.02, -.72, 4.85), (.92, -1.32, 4.3), (1.02, -1.95, 3.6), (1.08, -2.32, 2.7), (1.0, -2.6, 1.95), (1.3, -3.0, 1.35), (1.7, -3.05, .7)]
f = Clay((-2.2, -3.6, .3), (2.2, 1.4, 6.0), .036)
f.both = True
f.limb(edge, [.36, .4, .42, .36, .3, .27, .26, .25], k=.05)
f.limb([(0, 1.1, 5.1), (.35, 1.05, 5.12), (.7, .85, 5.1)], .36, k=.05)
p.clay("Hair", f, 700)
for s in (-1, 1):
    fur([(s * x, y, z) for x, y, z in edge], .36, 420, .25)
# a scarf where the robe meets the head
z = Clay((-1.5, -1.7, 4.4), (1.5, 1.4, 5.7), .03)
z.limb([(math.cos(a) * .85, .05 + math.sin(a) * .85, 4.98 + .08 * math.sin(a) + .05 * math.sin(3 * a)) for a in [math.pi * 2 * i / 12 for i in range(13)]], .24, k=.05)
for i in range(14):
    a = math.pi * 2 * i / 14
    z.score([(math.cos(a) * 1.2, .05 + math.sin(a) * 1.2, 5.3), (math.cos(a + .35) * 1.2, .05 + math.sin(a + .35) * 1.2, 4.7)], .06, .05, along=(math.cos(a), math.sin(a), 0), reach=.6)
p.clay("Leather", z, 500)

HEAD = 6.1
p.part("Hat", (0, 0, HEAD))
# moustache, curled up at its ends, lying on the round of the face
w = Clay((-1.2, -1.6, 5.3), (1.2, 0, 6.6), .02)
def on(x, z, out=0.):
    r = 1.05 + out
    return (r * math.sin(x), -r * math.cos(x), HEAD + z)
for j, (drop, out) in enumerate(((0, 0), (.05, .03), (.1, .05))):
    w.limb([on(.02, -.2 - drop * .6, .04), on(.2, -.27 - drop, .06), on(.45, -.35 - drop, .04), on(.68, -.28 - drop, .03), on(.8, -.1 - drop * 1.4, .06)], [.06, .1, .085, .05, .01], k=.025, pair=True)
for j in range(4):
    w.score([on(.06, -.19 - j * .035, .2), on(.26, -.26 - j * .04, .2), on(.46, -.31 - j * .035, .2), on(.68, -.26 - j * .03, .2)], .02, .025, reach=.5, pair=True)
p.clay("Linen", w, 900)
# round fur hat with a cloth crown and a brooch, a little on the back of his head
n, at = 28, move(0, .06, HEAD + .72) @ turn("X", -5)
band = [tuple(at @ Vector((1.02 * math.cos(t), 1.02 * math.sin(t), 0))) for t in [2 * math.pi * i / n for i in range(n + 1)]]
p.tube("Hair", band, .27, 8)
fur(band, .27, 480, .22, (0, 0, -.7))
p.rings("Cloth", [[tuple(at @ Vector((r * math.cos(t), r * math.sin(t), z + (.025 * math.cos(6 * t) if .2 < r < 1.02 else 0)))) for t in [2 * math.pi * i / 24 for i in range(24)]] for r, z in ((1.0, .05), (1.06, .3), (1.0, .52), (.75, .66), (.4, .7), (.04, .68))], 2, (False, True), False)
p.m = at @ move(0, -1.27, .03) @ turn("X", 85)
p.lathe("Brass", [(.16, 0), (.16, .04), (.11, .07), (.1, .05), (.065, .1), (.02, .115)], (0, 0, 0), 12, (False, True))
p.m = None
p.save(floor=False)
