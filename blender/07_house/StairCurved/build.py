"""The two sweeping flights of the hall. FlightWest and FlightEast both have their origin at the house's origin: drop them in as they are."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import soffit, steps
p = Piece("StairCurved", tile=4, fine=.7)
def west(t, off):     # Roblox (x, z) of the middle line: straight for 5 steps, then a quarter circle round (-7, 31.5)
    if t <= 5:
        return -22.5 - off, 41.5 - 2 * t
    a = (t - 5) / 9 * math.pi / 2
    return -7 - (15.5 + off) * math.cos(a), 31.5 - (15.5 + off) * math.sin(a)
for name, k in (("FlightWest", -1), ("FlightEast", 1)):   # Blender x = -Roblox x, y = Roblox z
    p.part(name)
    at = lambda t, off, k=k: (k * west(t, off)[0], west(t, off)[1])
    steps(p, at, 14, 4, 2.7, lambda t: t - 1.0)
    T = [0, 1, 2, 3, 4, 5] + [5 + i * .5 for i in range(1, 19)]
    for s in (-1, 1):
        def band(mat, a, b, lo, hi):
            rows = []
            for t in T:
                (x0, y0), (x1, y1) = at(t, s * a), at(t, s * b)
                rows.append([(x0, y0, min(14.0, max(0, t + lo))), (x1, y1, min(14.0, max(0, t + lo))), (x1, y1, min(14.05, t + hi)), (x0, y0, min(14.05, t + hi))])
            p.rings(mat, rows)
        band("Marble", 3.6, 4.0, -1.32, 1.2)
        band("Stone", 3.98, 4.05, -.6, .7)
        band("Marble", 3.52, 4.08, 1.1, 1.28)
    soffit(p, at, T, 3.65, lambda t: t - 1.12, 14)
p.save(size=None, pixels=2048)
