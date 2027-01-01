"""Twenty-five studs square of the court before the house: gravel nobody has raked for years, with grass creeping in.
Four pieces from this file: Gravel (the middle), GravelSide (+x runs out into the lawn), GravelCorner (+x and +y), GravelDrive (both x sides).
Parts: the piece itself (baked), Grass (see-through picture), Puddles."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *
from mathutils import noise

NAME = globals().get("NAME", "Gravel")
FADE = {"Gravel": (), "GravelSide": ((1, 0),), "GravelCorner": ((1, 0), (0, 1)), "GravelDrive": ((1, 0), (-1, 0))}[NAME]
HOLES = {"Gravel": [(-6, 5, 2.2)], "GravelSide": [(-5, 4, 2.8), (3, -6.5, 2)], "GravelCorner": [(-4, -4, 2.5)], "GravelDrive": [(2.5, -4, 1.5)]}[NAME]        # hollows where rain stands: x, y, radius
p = kit.Piece(NAME, tile=8)
r = p.rng
W = 12.5
SEED = len(NAME) * 7.3


def high(x, y):
    """Humps and hollows. Every side of a piece has the same outline, so that they fit however they are turned."""
    z = .07 * (math.cos(4 * math.pi * x / 25) + math.cos(4 * math.pi * y / 25))
    calm = .3 + .7 * min(1, max(0, (abs(x) - 3) / 4)) if NAME in ("Gravel", "GravelDrive") else 1       # where the car drives and people walk
    near = max([0] + [math.exp(-((x - a) ** 2 + (y - b) ** 2) / (k * k * .9)) for a, b, k in HOLES])
    z += 1.35 * noise.fractal(Vector((x * .15, y * .15, SEED + 4)), 1, 2, 1) * calm * (1 - near) * min(1, (W - max(abs(x), abs(y))) / 3.5)
    for a, b, k in HOLES:
        z -= .5 * math.exp(-((x - a) ** 2 + (y - b) ** 2) / (k * k * .6))
    for a, b in FADE:                                  # the rim dives under the lawn
        z -= .2 * max(0, 1 - (W - a * x - b * y) / 1.7)
    return max(z, -.8)


def grown(x, y):
    """How much grass stands here, 0 to 1. The same at every seam between two pieces."""
    lawn = max([0] + [1 - (W - a * x - b * y) / 8 for a, b in FADE])
    inner = min([W] + [W - (a * x + b * y) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (a, b) not in FADE])
    wild = noise.fractal(Vector((x * .15, y * .15, SEED)), 1, 2, 3) * 1.5 * min(1, inner / 2.5)
    return max(0, min(1.25, .5 + wild + lawn * 1.1 + .35 * high(x, y)))


def litter(x, y):
    inner = min([W] + [W - (a * x + b * y) for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (a, b) not in FADE])
    return max(0, min(1.2, .68 - .5 * high(x, y) + noise.fractal(Vector((x * .22, y * .22, SEED + 9)), 1, 2, 3) * 1.6 * min(1, inner / 2.5)))


n = 128
im = bpy.data.images.new("grown", n, n, float_buffer=True, is_data=True)
im.pixels.foreach_set(np.array([[(grown(x, y), litter(x, y), 0, 1) for x in [-W + 25 * (i + .5) / n for i in range(n)]] for y in [-W + 25 * (j + .5) / n for j in range(n)]], np.float32).ravel())
kit.GROWN = (im, 25)


b = bmesh.new()
V = [[b.verts.new((x, y, high(x, y))) for y in [-W + 25 * j / 12 for j in range(13)]] for x in [-W + 25 * i / 12 for i in range(13)]]
for s, t in zip(V, V[1:]):
    for j in range(12):
        b.faces.new((s[j], t[j], t[j + 1], s[j + 1]))
p._add("Gravel", b, 1, chamfer=False, known=True)
for i in range(9):                                     # loose stones
    x, y, k = r.uniform(-12, 12), r.uniform(-12, 12), r.uniform(.15, .4)
    a = r.uniform(0, 6)
    p.rings("Slate", [[(x + k * q * math.cos(a + t), y + k * q * .75 * math.sin(a + t), high(x, y) + k * z) for t in [2 * math.pi * j / 5 for j in range(5)]] for q, z in ((1, -.3), (.6, .6))], 2, (False, True), chamfer=False)
for i in range(5):                                     # twigs the wind broke off
    x, y, a, k = r.uniform(-9, 9), r.uniform(-10, 10), r.uniform(0, 6), r.uniform(.8, 2.4) if i % 6 else 4.5
    z = high(x, y) + .1
    tip = lambda q, bend: (x + k * q * math.cos(a + bend), y + k * q * math.sin(a + bend), z + .05 * q)
    p.tube("Dead", [(x, y, z), tip(.5, .15), tip(1, -.1)], .02 * k + .02, 3, caps=(False, False))
    p.tube("Dead", [tip(.5, .15), tip(.95, .6)], .03, 3, caps=(False, False))
for i in range(5):                     # slates off the roof, whole and broken
    x, y = r.uniform(-12, 12), r.uniform(-12, 12)
    p.box("Slate", (r.uniform(.3, .8), r.uniform(.4, 1.1), .06), (x, y, high(x, y) + .06), rot=(r.uniform(-9, 9), r.uniform(-9, 9), r.uniform(0, 180)), chamfer=False)
if NAME == "GravelSide":                                          # broken boards
    for x, y, k, a in ((-8.5, -7, 3.4, 20), (-7.6, -6.2, 2.3, 75), (7.5, 2.5, 2.8, 130)):
        p.box("Planks", (.55, k, .1), (x, y, high(x, y) + .12), rot=(2, 5, a), chamfer=False)
p.part("Grass")
got = 0
while got < 125:                                       # long rows that follow the humps, and single tufts between them
    x, y, a = r.uniform(-12, 12), r.uniform(-12, 12), r.uniform(0, 3.14)
    g = grown(x, y) + r.uniform(-.2, .2)
    if g < .45 or r.random() > g:
        continue
    got += 1
    h = r.uniform(.7, 1.1) + max(0, g - .5) * r.uniform(.8, 2.2)     # tall in the thick of it, short where it thins out
    if NAME in ("Gravel", "GravelDrive") and abs(x) < 6 or NAME == "GravelSide" and x < -5:
        h = min(h, .7)                                 # (people walk here)
    lean, way = Vector((r.uniform(-.4, .4), r.uniform(-.4, .4), 0)) * h, Vector((math.cos(a), math.sin(a), 0))
    on = lambda q: Vector((q.x, q.y, high(q.x, q.y) - .16))
    if got % 5:
        k = r.uniform(1.7, 2.3) * min(h, 1.5)
        side = Vector((-way.y, way.x, 0)) * r.uniform(-.5, .5)
        p.hedge([on(Vector((max(-W, min(W, q.x)), max(-W, min(W, q.y)), 0))) for q in (Vector((x, y, 0)) + way * k * t + side * (t == 0) for t in (-1, 0, 1))], h, lean)
    else:
        for s in (way, Vector((-way.y, way.x, 0))):
            s, foot, tip = s * h * .7, on(Vector((x, y, 0))), lean + Vector((0, 0, h * 1.25))
            p.card([(foot - s, foot + s), (foot + tip - s, foot + tip + s)], "grass", "Meadow")
p.part("Puddles")
for x, y, k in HOLES:
    b = bmesh.new()                                    # flat water: the ground cuts out its shore
    u, v = r.uniform(0, 6), r.uniform(0, 6)
    far = lambda t: k * (1.1 + .16 * math.sin(2 * t + u) + .1 * math.sin(3 * t + v))
    b.faces.new([b.verts.new((x + far(t) * math.cos(t), y + far(t) * math.sin(t), high(x, y) + .19)) for t in [2 * math.pi * i / 12 for i in range(12)]])
    p._add("Mirror", b, 1, chamfer=False, known=True)
p.save(pixels=2048, floor=False)
