"""The house from outside, for the scenes with the car: only its front and roofs, 100 wide. A middle block with a porch and a gable,
two wings, all of what the hall inside is made of: round arches, stained pale marble, black iron, near-black oak, two small lamps. Front -y, the wall of the wings at y = 0.
Parts: MansionFront, Panes (dark windows), LitPanes (one room with a light: the client puts it out), Lamps (beside the door), Ivy, Watcher (a shape in that window)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("MansionFront", tile=9, fine=.5)
ground, upper, eaves = 2.4, 16.4, 30
panes, lit = [], []


def block(x0, x1, y, z1=eaves, deep=16):
    """A piece of wall, with its plinth, the band between the floors, the cornice and dressed corners."""
    x, w = (x0 + x1) / 2, x1 - x0
    p.box("Stone", (w, deep, z1), (x, y + deep / 2, z1 / 2), chamfer=False)
    p.box("Stone", (w + .8, .8, 2.2), (x, y - .2, 1.1))
    for z, h, out in ((15.4, .7, .35), (z1 - 1.0, .6, .4), (z1 - .3, .7, 1.0)):
        p.box("OldMarble", (w + 2 * out, 2 * out, h), (x, y, z), chamfer=False)
    for i in range(int(w / 1.6)):
        p.box("OldMarble", (.5, .8, .5), (x0 + .8 + i * 1.6, y - .3, z1 - .95), chamfer=False)
    for s, cx in ((1, x0), (-1, x1)):
        for i in range(int((z1 - 3) / 1.9)):
            k = 1.7 if i % 2 else 1.1
            p.box("OldMarble", (k, .3, 1.6), (cx + s * k / 2 - s * .12, y - .12, 3.2 + i * 1.9), chamfer=False)


def window(x, y, z, w=3.6, h=8, head=True, light=False):
    """Middle of the sill at (x, y, z). Round-headed under a hood, or square."""
    n = 10
    top = [(w / 2 * math.cos(math.pi * i / n), h - w / 2 + w / 2 * math.sin(math.pi * i / n)) for i in range(n + 1)] if head else [(w / 2, h), (-w / 2, h)]
    line = [(-w / 2, 0), (w / 2, 0)] + top
    (lit if light else panes).append([(x + a, y - .06, z + b) for a, b in line])
    path = [(w / 2, 0)] + top + [(-w / 2, 0)]
    rows = []
    for a, b in path:                                  # the stone round it
        c = Vector((a, 0, b - (h - w / 2))) if head and b > h - w / 2 else Vector((math.copysign(1, a), 0, 0 if b < h or head else 1))
        c = c.normalized() if head else c
        rows.append([(x + a + c.x * u, y - d, z + b + c.z * u) for u, d in ((0, -.1), (0, .45), (.55, .45), (.62, -.1))])
    p.rings("OldMarble", rows, chamfer=False)
    p.box("OldMarble", (w + 2, 1.1, .45), (x, y - .4, z - .2))
    if head:
        p.box("OldMarble", (.8, .8, 1.3), (x, y - .4, z + h + .35))
    else:
        p.box("OldMarble", (w + 2, 1.0, .4), (x, y - .4, z + h + .8))
    for a in (-w / 6, w / 6):
        p.box("Wood", (.14, .14, h - (.5 if head else .1)), (x + a, y - .13, z + h / 2 - .2), chamfer=False)
    for k in range(1, 5):
        p.box("Wood", (w, .14, .14), (x, y - .13, z + h * k / 5 - .1), chamfer=False)


def roof(x0, x1, y0, y1, z, high, lean=4.2):
    """Mansard: steep slates, a flat top with an iron crest."""
    a = [(x0 - .6, y0 - .6), (x1 + .6, y0 - .6), (x1 + .6, y1), (x0 - .6, y1)]
    b = [(x0 + lean, y0 + lean), (x1 - lean, y0 + lean), (x1 - lean, y1), (x0 + lean, y1)]
    m = [((u[0] * .4 + v[0] * .6), (u[1] * .4 + v[1] * .6)) for u, v in zip(a, b)]
    p.rings("Slate", [[(*q, z) for q in a], [(*q, z + high * .42) for q in m], [(*q, z + high) for q in b]], 0, chamfer=False)
    p.box("OldMarble", (x1 - x0 - 2 * lean + .6, .5, .5), ((x0 + x1) / 2, y0 + lean, z + high), chamfer=False)
    n = int((x1 - x0 - 2 * lean) / 1.1)
    for i in range(n):
        p.rings("Iron", [[(x0 + lean + (i + .5) * 1.1 + k * c, y0 + lean + k * d, q) for c, d in ((-1, -1), (1, -1), (1, 1), (-1, 1))] for k, q in ((.07, z + high), (.17, z + high + 1), (.01, z + high + 1.7))], 2, chamfer=False)


def dormer(x, y, z):
    p.box("OldMarble", (4.4, 5, 5.2), (x, y + 2, z + 2.6), chamfer=False)
    window(x, y - .5, z + .8, 2.4, 3.4, False)
    p.extrude("Slate", [(x - 2.9, z + 5.1), (x + 2.9, z + 5.1), (x, z + 7.4)], "y", y - 1.3, y + 6)


def chimney(x, y, z):
    """A stack standing on the flat of a roof at z: stone foot, panelled brick, a stepped head, three pots."""
    p.box("Stone", (6, 3.6, 1.6), (x, y, z + .6), chamfer=False)
    p.box("OldMarble", (6.5, 4.1, .4), (x, y, z + 1.6), chamfer=False)
    p.box("Brick", (5, 2.8, 7), (x, y, z + 5), chamfer=False)
    for a in (-2.2, 0, 2.2):                           # ribs, so that three flues can be read in it
        p.box("Brick", (.7, 3.2, 5.6), (x + a, y, z + 4.8), chamfer=False)
    for u, h in ((.35, 7.7), (.75, 8.2)):
        p.box("Brick", (5 + 2 * u, 2.8 + 2 * u, .5), (x, y, z + h), chamfer=False)
    p.box("OldMarble", (7.1, 4.9, .45), (x, y, z + 8.7), chamfer=False)
    for a in (-1.8, 0, 1.8):
        p.lathe("Brick", [(.62, z + 8.9), (.5, z + 9.2), (.42, z + 10.7), (.56, z + 10.8), (.52, z + 11.1)], (x + a, y, 0), 6, caps=(False, True))


def pilaster(x, y, z0=2.2, z1=28.6):
    for z, h, w in ((z0 + .5, 1, 2.4), (z1 - .4, .5, 2.2), (z1, .4, 2.6)):
        p.box("OldMarble", (w, .9, h), (x, y - .3, z), chamfer=False)
    p.box("OldMarble", (1.7, .5, z1 - z0 - 1), (x, y - .22, (z0 + z1) / 2), chamfer=False)


# wings and middle, the same on both sides. Few windows, tall and round-headed like the arches of the hall, and much bare wall
W, X = 50, (25.2, 41.8)
for s in (-1, 1):
    block(*sorted((s * 17, s * W)), 0)
    roof(*sorted((s * 17, s * W)), 0, 16, eaves, 11)
    pilaster(s * 33.5, 0)
    for x in X:
        window(s * x, 0, ground + 1.2, 4.2, 9.6)
        window(s * x, 0, upper + 1, 4, 9, light=s * x == -X[0])
    dormer(s * 33.5, .8, eaves + .6)
    chimney(s * 41, 9.5, eaves + 11)
    chimney(s * 8.6, 10, eaves + 14)
    window(s * 11.6, -4, ground + 1.2, 4, 9.6)
    window(s * 11.6, -4, upper + 1, 3.8, 9)
for x0, x1, y in ((-W, -17, 0), (17, W, 0), (-17, 17, -4)):       # courses cut into the stone of the ground floor
    for z in np.arange(3.6, 15, 1.9):
        p.box("Void", (x1 - x0 - 3.2, .1, .09), ((x0 + x1) / 2, y, z), chamfer=False)
block(-17, 17, -4, deep=20)
window(0, -4, upper + .6, 6.4, 11.2)
roof(-17, 17, -4, 16, eaves, 14)
# the gable over the middle, with a round window
p.extrude("OldMarble", [(-11, eaves + .1), (11, eaves + .1), (0, eaves + 8.6)], "y", -5.6, 0)
p.extrude("Stone", [(-9, eaves + .9), (9, eaves + .9), (0, eaves + 7.6)], "y", -5.75, -5.5)
p.hoop("OldMarble", 1.3, 1.8, -6.1, -5.6, (0, eaves + 3.3), 0, 360, 20)
panes.append([(1.35 * math.cos(t), -5.8, eaves + 3.3 + 1.35 * math.sin(t)) for t in [2 * math.pi * i / 20 for i in range(20)]])
# porch: six steps, four columns, a balcony on top; the door behind it stands open on darkness
for i in range(5):
    p.box("Stone", (19 - i * .9, 3 + (5 - i) * 1.1 + 5, .42), (0, -4 - (3 + (5 - i) * 1.1 + 5) / 2, .21 + i * .42), chamfer=False)
for x in (-7.2, -4.6, 4.6, 7.2):
    p.box("OldMarble", (1.7, 1.7, 1), (x, -10.4, 2.6))
    p.lathe("OldMarble", [(.78, 3.1), (.82, 3.3), (.64, 3.6), (.66, 7), (.54, 12.4), (.6, 12.5), (.85, 13.2)], (x, -10.4, 0), 12)
    p.box("OldMarble", (1.8, 1.8, .4), (x, -10.4, 13.4))
p.box("OldMarble", (17.4, 8, 1.3), (0, -7.9, 14.2))
p.box("OldMarble", (18.4, 9, .45), (0, -7.9, 15.1))
p.box("Iron", (17, .16, .16), (0, -11.8, 15.6), chamfer=False)       # the iron railing of the gallery inside, out here on the balcony
p.box("Iron", (17.4, .3, .2), (0, -11.8, 18), chamfer=False)
for i in range(7):
    x = -8.4 + i * 2.8
    p.box("Iron", (.26, .26, 2.9), (x, -11.8, 16.6), chamfer=False)
    p.ball("Iron", (.5, .5, .5), (x, -11.8, 18.3), 4, 3)
    if i < 6:
        for e in (-1, 1):
            p.tube("Iron", [(x + 1.4 + e * a, -11.8, b) for a, b in ((0, 15.6), (.95, 16.1), (1.05, 16.8), (.6, 17.2), (.25, 16.85), (.5, 16.6))], .06, 2)
        p.box("Iron", (.09, .09, 2.4), (x + 1.4, -11.8, 16.8), chamfer=False)
line = arch(6.6, 2.1, 9.4, 8)
p.rings("Void", [[(a, y, b) for a, b in line] for y in (-4.12, -4.02)], chamfer=False)
p.hoop("OldMarble", 3.3, 4.1, -4.7, -4, (0, 9.4), 0, 180, 16)
for s in (-1, 1):
    p.box("OldMarble", (.8, .7, 7.3), (s * 3.7, -4.35, 5.75))
    p.m = move(s * 3.2, -4.3, 2.1) @ turn("Z", s * 62)     # the leaves, pushed inwards as far as one can see
    p.box("Wood", (3.1, .24, 8.6), (-s * 1.55, -.2, 4.3))
    for z, h in ((2.1, 2.6), (5.9, 4)):
        p.box("Wood", (2.3, .12, h), (-s * 1.55, -.36, z))
        p.box("Planks", (1.7, .14, h - .6), (-s * 1.55, -.42, z))
    p.ball("Brass", (.3, .3, .3), (-s * 2.75, -.55, 4.1), 4, 3)
    p.m = None
    x = s * 5.9                                        # lanterns beside the door, on brackets
    p.box("Iron", (.5, .14, 1.4), (x, -4.1, 10), chamfer=False)
    p.tube("Iron", [(x, -4.1, 10.4), (x, -4.7, 10.8), (x, -5.2, 10.5), (x, -5.2, 10.1)], .07, 3)
    p.lathe("Iron", [(.62, 9.75), (.5, 9.95), (.12, 10.2)], (x, -5.2, 0), 6)
    p.lathe("Iron", [(.08, 8.0), (.3, 8.2), (.44, 8.35)], (x, -5.2, 0), 6, caps=(True, True))
    for k in range(6):
        t = math.pi / 3 * k
        p.tube("Iron", [(x + .4 * math.cos(t), -5.2 + .4 * math.sin(t), 8.3), (x + .52 * math.cos(t), -5.2 + .52 * math.sin(t), 9.8)], .035, 2)
p.part("Lamps")
for s in (-1, 1):
    p.lathe("Glow", [(.33, 8.36), (.44, 9.76)], (s * 5.9, -5.2, 0), 6)

# ivy: stems that climb and fork, a leaf at every hand's breadth, thick at the foot and thin where it still grows
p.part("Ivy")
LEAF = [(0, -.1), (.32, -.22), (.5, .12), (.24, .3), (0, .78), (-.24, .3), (-.5, .12), (-.32, -.22)]
rnd = p.rng


def leaf(x, y, z, size):
    m = move(x, y, z) @ turn("X", rnd.uniform(-38, 8)) @ turn("Z", rnd.uniform(-32, 32)) @ turn("Y", 180 + rnd.uniform(-60, 60))
    b = bmesh.new()
    b.faces.new([b.verts.new(m @ Vector((a * size, -.05 * (abs(a) < .1), c * size))) for a, c in LEAF])
    p._add("Ivy", b, chamfer=False, face=(0, -1, 0))


def vine(x, y, z, way, long, thick, lo, hi):
    if long < 2.6:
        return
    P = [(x, y - .12, z)]
    for i in range(int(long / 1.3)):
        way += rnd.uniform(-.42, .42) - way * .12
        x, z = min(hi, max(lo, x + 1.3 * math.sin(way))), z + 1.3 * math.cos(way)
        P.append((x, y - .12, z))
        left = 1 - i * 1.3 / long
        for _ in range(2 + int(3.2 * left)):
            leaf(min(hi, max(lo, x + rnd.gauss(0, .3 + .75 * left))), y - rnd.uniform(.12, .5), max(1.5, z + rnd.uniform(-.8, .8)), rnd.uniform(.75, 1.25) * (.75 + .5 * left))
        if thick > .07 and i > 1 and left > .3 and rnd.random() < .3:
            vine(x, y, z, way + rnd.choice((-1, 1)) * rnd.uniform(.6, 1.1), long * rnd.uniform(.3, .5) * left, thick * .5, lo, hi)
    p.tube("Ivy", P, thick, 2, thick * .3)


for x, long in ((-49, 27), (-47.6, 20), (-46.2, 12), (-19, 15), (-17.8, 9), (18.4, 23), (20, 17), (48.8, 10), (47.4, 6)):
    vine(x, 0, .2, 0, long, .16, -49.7 if x < -30 else -22 if x < 0 else 17.4 if x < 30 else 45, -44.6 if x < -30 else -17.4 if x < 0 else 22 if x < 30 else 49.7)

for name, mat, shapes in (("Panes", "NightPane", panes), ("LitPanes", "Glow", lit)):
    p.part(name)
    for q in shapes:
        p.sheet(mat, q, (0, -1, 0), [(0, 0)] * len(q))
# somebody stands in the lit window
p.part("Watcher")
man = [(-1.5, 0), (-1.5, 2.6), (-1.35, 3.15), (-.95, 3.42), (-.42, 3.6), (-.3, 3.8), (-.33, 4.02), (-.47, 4.3), (-.52, 4.7), (-.46, 5.05), (-.28, 5.3), (0, 5.38)]
man += [(-x, z) for x, z in man[-2::-1]]
p.sheet("Void", [(-X[0] + .4 + x, -.1, upper + 1 + z) for x, z in man], (0, -1, 0), [(0, 0)] * len(man))
p.save(pixels=2048)
