"""Thirty studs of an old road, 22 wide: cracked, patched, water standing in it, the paint half gone. Both ends fit another one."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Road", tile=8)
r = p.rng
L, W = 30, 22
b = bmesh.new()
X = (-11, -10.2, -7.5, -4, 0, 4, 7.5, 10.2, 11)
top = lambda x: .22 - .22 * (abs(x) / 11) ** 2 - (.25 if abs(x) == 11 else 0)
V = [[b.verts.new((x + (.25 * math.sin(2 * math.pi * j * 3 / 10 + x) if abs(x) == 11 else 0), -L / 2 + L * j / 10, top(x))) for j in range(11)] for x in X]
for s, t in zip(V, V[1:]):
    for j in range(10):
        b.faces.new((s[j], t[j], t[j + 1], s[j + 1]))
p._add("Road", b, 1, chamfer=False, known=True)


def paint(x, y0, y1, w):
    """A line of old paint with bites out of its edges."""
    n = max(2, int((y1 - y0) / 1.0))
    left, right = [], []
    for i in range(n + 1):
        y = y0 + (y1 - y0) * i / n
        left.append((x - w / 2 + r.uniform(0, w * .35), y))
        right.append((x + w / 2 - r.uniform(0, w * .35), y))
    b = bmesh.new()
    V = [[b.verts.new((q[0], q[1], top(q[0]) + .025)) for q in row] for row in (left, right)]
    for j in range(n):
        if r.random() > .12:
            b.faces.new((V[0][j], V[1][j], V[1][j + 1], V[0][j + 1]))
    p._add("Stone", b, 1, chamfer=False, known=True)


paint(0, -10.5, -4.5, .45)
paint(0, 4.5, 10.5, .45)
for s in (-1, 1):
    paint(s * 9.4, -15, 15, .32)
for i in range(7):                                     # cracks filled with tar
    x, y, a = r.uniform(-9, 9), r.uniform(-12, 12), r.uniform(0, 6)
    P = [(x, y)]
    for k in range(6):
        a += r.uniform(-.6, .6)
        P.append((max(-10, min(10, P[-1][0] + .9 * math.cos(a))), max(-14.8, min(14.8, P[-1][1] + .9 * math.sin(a)))))
    b = bmesh.new()
    V = [[b.verts.new((u + s * .05, v + s * .05, top(u) + .035)) for u, v in P] for s in (-1, 1)]
    for j in range(6):
        b.faces.new((V[0][j], V[1][j], V[1][j + 1], V[0][j + 1]))
    b.normal_update()
    for f in b.faces:
        if f.normal.z < 0:
            f.normal_flip()
    p._add("Void", b, 1, chamfer=False, known=True)
p.save(pixels=2048, floor=False)
