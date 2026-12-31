"""A bare tree between the pines and before the house."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("DeadTree", tile=5)
r = p.rng


def grow(at, way, length, thick, deep):
    P = [Vector(at)]
    way = Vector(way).normalized()
    for i in range(4):
        way = (way + Vector((r.uniform(-.28, .28), r.uniform(-.28, .28), r.uniform(-.1, .2)))).normalized()
        P.append(P[-1] + way * length / 4)
    n = 7 if deep == 0 else 4 if deep == 1 else 3
    rows = []
    for i, q in enumerate(P):
        k = thick * (1 - .62 * i / 4) * (1.5 if deep == 0 and i == 0 else 1)
        d = (P[min(i + 1, 4)] - P[max(i - 1, 0)]).normalized()
        s = d.cross((0, 0, 1) if abs(d.z) < .9 else (1, 0, 0)).normalized()
        u = d.cross(s)
        rows.append([q + (s * math.cos(t) + u * math.sin(t)) * k for t in [2 * math.pi * j / n for j in range(n)]])
    p.rings("Dead", rows, None, (False, True), False)
    if deep < 3:
        for i in range(5 if deep == 0 else 3):
            j = r.randint(2, 4) if deep == 0 else r.randint(1, 4)
            a = r.uniform(0, 6.3)
            grow(P[j], way * .6 + Vector((math.cos(a), math.sin(a), r.uniform(0, .6))), length * r.uniform(.5, .72), thick * (1 - .6 * j / 4) * .62, deep + 1)


grow((0, 0, -.2), (0, 0, 1), 12, .8, 0)
p.save(pixels=512, floor=False)
