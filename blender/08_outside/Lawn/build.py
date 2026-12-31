"""Thirty studs square of the garden nobody has cut for years. Parts: Lawn, Grass (see-through picture, like the pine's)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Lawn", tile=9)
r = p.rng
k = 2 * math.pi / 30
high = lambda x, y: .22 * math.sin(k * 2 * x) * math.cos(k * y) + .15 * math.sin(k * 3 * y + 1)
b = bmesh.new()
V = [[b.verts.new((-15 + 6 * i, -15 + 6 * j, high(6 * i, 6 * j))) for j in range(6)] for i in range(6)]
for s, t in zip(V, V[1:]):
    for j in range(5):
        b.faces.new((s[j], t[j], t[j + 1], s[j + 1]))
p._add("Turf", b, 1, chamfer=False, known=True)
p.part("Grass")
heaps = [(r.uniform(-13, 13), r.uniform(-13, 13)) for _ in range(11)]
for i in range(258):                                   # tall tufts stand together in heaps, short grass between them
    a, bush, tall = r.uniform(0, 3.14), i % 43 == 42, i % 3 == 0
    q = r.choice(heaps)
    x, y = [max(-14.6, min(14.6, r.gauss(c, 2))) if tall else r.uniform(-14.6, 14.6) for c in q]
    h = r.uniform(3, 4.5) if bush else r.uniform(1.7, 2.9) if tall else r.uniform(.6, 1.2)
    foot = Vector((x, y, high(x + 15, y + 15) - .12))
    for q in (0, 1.57) if tall or bush else (0,):           # the short grass is one card, the tall a cross of two
        s = Vector((math.cos(a + q), math.sin(a + q), 0)) * h * (.5 if bush else .7 if tall else 1.7)
        lean = Vector((r.uniform(-.2, .2), r.uniform(-.2, .2), 1)) * h
        p.card([(foot - s, foot + s), (foot + lean - s, foot + lean + s)], "bush" if bush else "grass")
p.save(pixels=1024, floor=False)
