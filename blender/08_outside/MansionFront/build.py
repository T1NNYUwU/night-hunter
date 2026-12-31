"""The house from outside, for the scenes with the car: only its front and roofs, 116 wide. A middle block with a porch and a gable,
two wings, a tower at one end so that it is not a doll's house. Front -y, the wall of the wings at y = 0.
Parts: MansionFront, Panes (dark windows), LitPanes (one room with a light: the client puts it out), Watcher (a shape in that window)."""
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


def chimney(x, y, z0, z1):
    p.box("Brick", (3.4, 2.4, z1 - z0), (x, y, (z0 + z1) / 2), chamfer=False)
    p.box("OldMarble", (4, 3, .6), (x, y, z1))
    for s in (-1, 1):
        p.lathe("Brick", [(.5, z1 + .3), (.42, z1 + 1.9), (.55, z1 + 2)], (x + s * .8, y, 0), 8)


# wings and middle
block(-50, -17, 0)
block(17, 46, 0)
block(-17, 17, -4, deep=20)
for x in (-44.5, -37, -29.5, -22):
    window(x, 0, ground + 1, 3.8, 9)
    window(x, 0, upper + 1, 3.6, 8, False, light=x == -29.5)
for x in (22, 29.5, 37, 42.8):
    window(x, 0, ground + 1, 3.6 if x < 42 else 2.6, 9)
    window(x, 0, upper + 1, 3.6 if x < 42 else 2.6, 8, False)
for x in (-12, 12):
    window(x, -4, ground + 1, 3.8, 9)
for x in (-12, -5, 5, 12):
    window(x, -4, upper + 1, 3.4, 8, False)
window(0, -4, upper + .4, 4.2, 10)
roof(-50, -17, 0, 16, eaves, 11)
roof(17, 46, 0, 16, eaves, 11)
roof(-17, 17, -4, 16, eaves, 14)
for x in (-41, -26, 25, 38):
    dormer(x, .8, eaves + .6)
for x, y, z0, z1 in ((-46, 10, 32, 49), (-20, 9, 38, 52), (20, 9, 38, 52)):
    chimney(x, y, z0, z1)
# the gable over the middle, with a round window
p.extrude("OldMarble", [(-11, eaves + .1), (11, eaves + .1), (0, eaves + 8.6)], "y", -5.6, 0)
p.extrude("Stone", [(-9, eaves + .9), (9, eaves + .9), (0, eaves + 7.6)], "y", -5.75, -5.5)
p.hoop("OldMarble", 1.3, 1.8, -6.1, -5.6, (0, eaves + 3.3), 0, 360, 20)
panes.append([(1.35 * math.cos(t), -5.8, eaves + 3.3 + 1.35 * math.sin(t)) for t in [2 * math.pi * i / 20 for i in range(20)]])
# the tower at the end of the right wing
c, k = (51, 3), 7
wall = lambda r, z: [(c[0] + r * math.cos(t), c[1] + r * math.sin(t), z) for t in [math.pi / 8 + math.pi / 4 * i for i in range(8)]]
p.rings("Stone", [wall(k + .5, 0), wall(k + .5, 2.2), wall(k, 2.3), wall(k, 38)], 2, chamfer=False)
for z in (15.4, 30, 37.6):
    p.rings("OldMarble", [wall(k, z - .5), wall(k + .8, z), wall(k + .8, z + .5), wall(k, z + .6)], 2, chamfer=False)
p.rings("Slate", [wall(k + 1.2, 38), wall(k * .72, 43), wall(k * .4, 50), wall(.12, 60)], 2, chamfer=False)
p.lathe("Iron", [(.12, 59.5), (.5, 60.6), (.1, 61.5), (.04, 65)], (*c, 0), 8)
face = c[1] - k * math.cos(math.pi / 8)
for z, h in ((ground + 1, 9), (upper + 1, 8), (31.4, 5)):
    window(c[0], face, z, 2.6, h)

# porch: six steps, four columns, a balcony on top; the door behind it stands open on darkness
for i in range(5):
    p.box("Stone", (19 - i * .9, 3 + (5 - i) * 1.1 + 5, .42), (0, -4 - (3 + (5 - i) * 1.1 + 5) / 2, .21 + i * .42), chamfer=False)
for x in (-7.2, -4.6, 4.6, 7.2):
    p.box("OldMarble", (1.7, 1.7, 1), (x, -10.4, 2.6))
    p.lathe("OldMarble", [(.78, 3.1), (.82, 3.3), (.64, 3.6), (.66, 7), (.54, 12.4), (.6, 12.5), (.85, 13.2)], (x, -10.4, 0), 12)
    p.box("OldMarble", (1.8, 1.8, .4), (x, -10.4, 13.4))
p.box("OldMarble", (17.4, 8, 1.3), (0, -7.9, 14.2))
p.box("OldMarble", (18.4, 9, .45), (0, -7.9, 15.1))
for i in range(24):
    x = -8.4 + i * .73
    p.lathe("OldMarble", [(.18, 15.3), (.26, 15.8), (.12, 16.5), (.18, 17)], (x, -11.8, 0), 6)
p.box("OldMarble", (17.6, .7, .35), (0, -11.8, 17.2))
line = arch(6.6, 2.1, 9.4, 8)
p.rings("Void", [[(a, y, b) for a, b in line] for y in (-4.12, -4.02)], chamfer=False)
p.hoop("OldMarble", 3.3, 4.1, -4.7, -4, (0, 9.4), 0, 180, 16)
for s in (-1, 1):
    p.box("OldMarble", (.8, .7, 7.3), (s * 3.7, -4.35, 5.75))
    p.m = move(s * 3.2, -4.3, 2.1) @ turn("Z", s * 62)     # the leaves, pushed inwards as far as one can see
    p.box("Wood", (3.1, .24, 8.6), (-s * 1.55, -.2, 4.3))
    for z, h in ((2.1, 2.6), (5.9, 4)):
        p.box("Planks", (2.1, .1, h), (-s * 1.55, -.36, z), chamfer=False)
    p.m = None
    p.box("Iron", (.12, .9, .12), (s * 5.4, -4.6, 9.6))    # lanterns beside the door, dead
    p.lathe("Iron", [(.02, 8.2), (.3, 8.4), (.42, 9.2), (.1, 9.6)], (s * 5.4, -5.0, 0), 6)
for i in range(26):                                    # ivy: ragged dark patches climbing one corner of each wing
    s = -1 if i % 2 else 1
    x, z = (-48 if s < 0 else 19) + p.rng.uniform(-1, 7) * (1 - i / 40), p.rng.uniform(1, 4 + i * .75)
    b = [(x + p.rng.uniform(1, 2.6) * math.cos(t), -.12 - .01 * i, max(.05, z + p.rng.uniform(1.2, 3) * math.sin(t))) for t in [2 * math.pi * q / 9 for q in range(9)]]
    p.rings("Needles", [b, [(q[0], q[1] - .25, q[2]) for q in b]], chamfer=False)

for name, mat, shapes in (("Panes", "Moon", panes), ("LitPanes", "Glow", lit)):
    p.part(name)
    for q in shapes:
        p.sheet(mat, q, (0, -1, 0), [(0, 0)] * len(q))
# somebody stands in the lit window
p.part("Watcher")
man = [(-1.5, 0), (-1.5, 2.6), (-1.35, 3.15), (-.95, 3.42), (-.42, 3.6), (-.3, 3.8), (-.33, 4.02), (-.47, 4.3), (-.52, 4.7), (-.46, 5.05), (-.28, 5.3), (0, 5.38)]
man += [(-x, z) for x, z in man[-2::-1]]
p.sheet("Void", [(-29.1 + x, -.1, upper + 1 + z) for x, z in man], (0, -1, 0), [(0, 0)] * len(man))
p.save(pixels=2048)
