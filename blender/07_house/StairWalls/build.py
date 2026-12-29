"""Panelled walls that close the space under the two hall flights and their landing. Origin at the house's origin, like the flights."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

from house import panelling
p = Piece("StairWalls", tile=4, fine=.7)
def west(t, off):     # the middle line of the flight, as in StairCurved
    if t <= 5:
        return -22.5 - off, 41.5 - 2 * t
    a = (t - 5) / 9 * math.pi / 2
    return -7 - (15.5 + off) * math.cos(a), 31.5 - (15.5 + off) * math.sin(a)
high = lambda t: max(.05, min(t, 14) - 1.3)
bays = [1.4, 3.2, 5, 6.5, 8, 9.5, 11, 12.5, 14.1]
for name, k in (("WallWest", -1), ("WallEast", 1)):   # Blender x = -Roblox x
    p.part(name)
    for s in (-1, 1):
        panelling(p, lambda t, d: (k * west(t, s * (3.6 + d))[0], west(t, s * (3.6 + d))[1]), bays, high)
p.part("WallLanding")
panelling(p, lambda t, d: ((6.6 + d) * math.cos(math.radians(t)), 20 + (6.6 + d) * math.sin(math.radians(t))), [-4, 29, 60, 120, 151, 184], lambda t: 12.79, 6)
p.part("WallBack")
panelling(p, lambda t, d: (t, 12.4 - d), [-7.1, -2.4, 2.4, 7.1], lambda t: 12.79, 1)
p.save(size=None, pixels=2048)
