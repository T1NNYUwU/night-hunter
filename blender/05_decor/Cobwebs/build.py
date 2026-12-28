"""Old web across an upper corner. Threads are thin ribbons, seen from both sides. Hung by its middle."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Cobwebs", tile=5)
r = p.rng
def thread(a, b, sag, w=.035):
    a, b = Vector(a), Vector(b)
    pts = [a.lerp(b, t) - Vector((0, 0, sag * 4 * t * (1 - t))) for t in (0, .5, 1)]
    p.tube("Linen", pts, w, 2)
def web(corner, u, v, spokes, rings, long):
    corner, u, v = Vector(corner), Vector(u), Vector(v)
    ends = []
    for i in range(spokes):
        t = math.pi / 2 * i / (spokes - 1)
        ends.append((u * math.cos(t) + v * math.sin(t)) * long * r.uniform(.8, 1))
        thread(corner, corner + ends[-1], .12)
    for k in range(1, rings + 1):
        for a, b in zip(ends, ends[1:]):
            if r.random() < .85:
                q = (k + r.uniform(-.2, .2)) / (rings + .5)
                thread(corner + a * q, corner + b * q, .1 * q * long / 3, .02)
W, H, D = 15.2, 2.8, 15.7
for sx in (-1, 1):
    for sy in (-1, 1):
        c = (sx * W / 2, sy * D / 2, H / 2)
        web(c, (-sx, 0, 0), (0, -sy, -.12), 6, 5, 3.6)
        web(c, (-sx, 0, 0), (0, 0, -1), 5, 4, 2.7)
        web(c, (0, -sy, 0), (0, 0, -1), 5, 4, 2.7)
p.save(size=None, floor=False, pixels=512)
