"""What lies beside the road, 30 long: a ditch, a bank under dead leaves, dry grass, stones, bushes, a post with a reflector. The road's
edge is x = 0 and the wood goes out along +x; both ends fit another one, and turned half round it does for the other side.
Parts: Verge, Grass (see-through picture, like the pine's)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Verge", tile=9)
r = p.rng
L, W = 30, 44


def high(x, y):
    k = 2 * math.pi / L
    bank = 2.6 * (max(0, min(1, (x - 4) / 9)) ** 2 * (3 - 2 * max(0, min(1, (x - 4) / 9))))
    ditch = -.75 * math.exp(-((x - 3.1) / 1.5) ** 2)
    rough = max(0, min(1, x / 5)) * (.3 * math.sin(k * 2 * y + x * .7) + .22 * math.sin(k * 5 * y - x * 1.3) + .35 * math.sin(k * y + x * .23 + 1))
    return bank + ditch + rough * (.5 + bank * .25) - (.06 if x <= 0 else 0)


X, N = (0, .7, 1.6, 2.6, 3.6, 5, 6.6, 8.4, 10.4, 13, 17, 23, 32, W), 10
b = bmesh.new()
V = [[b.verts.new((x, -L / 2 + L * j / N, high(x, L * j / N))) for j in range(N + 1)] for x in X]
for s, t in zip(V, V[1:]):
    for j in range(N):
        b.faces.new((s[j], t[j], t[j + 1], s[j + 1]))
p._add("Forest", b, 1, chamfer=False, known=True)
for i in range(8):                                     # stones
    x, y, k = r.uniform(1.5, 14), r.uniform(-14, 14), r.uniform(.25, .8)
    turn0 = r.uniform(0, 6)
    p.rings("Stone", [[(x + k * q * math.cos(turn0 + t), y + k * q * .75 * math.sin(turn0 + t), high(x, y + L / 2) + k * z) for t in [2 * math.pi * i / 7 for i in range(7)]] for q, z in ((1, -.4), (1.05, .15), (.8, .6), (.35, .8))], 2, chamfer=False)
a = Vector((11, -9, 0))                                # a fallen trunk
p.rings("Dead", [[q + Vector((0, math.cos(t), math.sin(t))) * k for t in [2 * math.pi * i / 7 for i in range(7)]] for q, k in (((a + Vector((0, 0, high(11, 6) + .5))), .75), ((a + Vector((9, 2.4, high(20, 8) + .3))), .5))], 0, chamfer=False)
p.box("Enamel", (.42, .3, 3.4), (1.0, 4, 1.5), chamfer=False)       # the post
p.box("Void", (.44, .32, .5), (1.0, 4, 2.75), chamfer=False)
p.part("Grass")
for i in range(96):
    x = r.uniform(.3, 6) if i < 48 else r.uniform(5, 26)
    y, a, bush = r.uniform(-14.3, 14.3), r.uniform(0, 3.14), i % 6 == 5
    h = r.uniform(3, 5.5) if bush else r.uniform(1.1, 2.6)
    if bush and x < 4:
        x += 5
    foot = Vector((x, y, high(x, y + L / 2) - .12))
    for k in ((0, 1.57) if x < 9 else (0,)):
        s = Vector((math.cos(a + k), math.sin(a + k), 0)) * h * .5
        lean = Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), 1)) * h
        p.card([(foot - s, foot + s), (foot + lean - s, foot + lean + s)], "bush" if bush else "grass")
p.part("Reflector")
for y in (3.8, 4.2):
    p.sheet("Glow", [(.88, y, 2.55), (1.12, y, 2.55), (1.12, y, 2.95), (.88, y, 2.95)], (0, y - 4, 0))
p.save(pixels=2048, floor=False)
