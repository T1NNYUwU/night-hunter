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
on = lambda q: Vector((max(-14.8, min(14.8, q.x)), max(-14.8, min(14.8, q.y)), high(q.x + 15, q.y + 15) - .12))
for i in range(128):                                    # tall tufts stand together in heaps, long rows of short grass between them
    a, tall = r.uniform(0, 3.14), i % 3 == 0
    way = Vector((math.cos(a), math.sin(a), 0))
    lean = Vector((r.uniform(-.4, .4), r.uniform(-.4, .4), 0))
    if not tall:
        q, h = Vector((r.uniform(-14, 14), r.uniform(-14, 14), 0)), r.uniform(.8, 1.5)
        p.hedge([on(q + way * t * h * 2.2) for t in (-1, 0, 1)], h, lean * h)
        continue
    bush = i % 15 == 0
    q, h = Vector([max(-14, min(14, r.gauss(c, 2))) for c in r.choice(heaps)] + [0]), r.uniform(3, 4.5) if bush else r.uniform(1.8, 3)
    foot, tip = on(q), (lean + Vector((0, 0, 1))) * h
    for s in (way, Vector((-way.y, way.x, 0))):
        s = s * h * (.5 if bush else .8)
        p.card([(foot - s, foot + s), (foot + tip - s, foot + tip + s)], "bush" if bush else "grass", "Meadow")
p.save(pixels=1024, floor=False)
