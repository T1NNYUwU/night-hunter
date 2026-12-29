"""The lion that keeps the front-door key: an aged bronze head on a black marble panel, in a carved oak frame that stands on the floor
against the round wall. The lower jaw is a part of its own that swings down.
Origin on the wall, in the middle of the head, 6.4 above the floor (head: Poly Haven lion_head, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

K = 2.5                                                 # the small head of LionHead, this many times larger
FLOOR = -6.4
# The rim of the mane leans: its foot stands 1 stud further out than its top. Tip the head until the rim lies flat on the panel.
LAY = move(0, .1, -2.6) @ turn("X", 12.5) @ move(0, 1.2, 2.6)
HINGE = tuple(LAY @ Vector((0, -.68 * K, -.30 * K)))
p = kit.Piece("gate", tile=2.5)
block = p.box
p.box = lambda *a, **k: block(*a, chamfer=False, **k)     # plain edges: no triangles to spare here


def laurel(at, long, wide):
    """One leaf in the frame p.m, along z."""
    x, y, z = at
    p.leaf("Brass", [(x, y, z - long / 2), (x, y - .03, z), (x, y, z + long / 2)], [.02, wide, .02], .06, (1, 0, 0))


# the frame: plinth, dado, two fluted columns, entablature, bowed pediment
p.box("Wood", (8.8, 2.5, .8), (0, .25, FLOOR + .4))
p.box("Wood", (8.5, 2.3, .22), (0, .25, FLOOR + .91))
p.box("Wood", (8.0, 2.1, 2.1), (0, .35, FLOOR + 2.05))
p.box("Wood", (8.7, 2.5, .3), (0, .25, -3.2))
p.box("Brass", (4.7, .12, 1.15), (0, -.74, -4.35))       # the plate for the words
for x in (-2.2, 2.2):
    for z in (-4.78, -3.92):
        p.ball("Brass", (.13, .1, .13), (x, -.82, z), 6, 4)
for s in (-1, 1):                                         # a raised field either side of the plate
    p.box("Wood", (.95, .1, 1.2), (s * 3.2, -.73, -4.35))
    p.box("Wood", (1.15, 1.9, 6.3), (s * 3.5, .6, .1))
    at = (s * 3.5, -.55)
    p.box("Wood", (1.05, 1, .3), (*at, -2.9))
    p.lathe("Wood", [(.5, -2.75), (.5, -2.6), (.42, -2.52), (.46, -2.42), (.36, -2.34)], (*at, 0), 14)
    p.flutes("Wood", .36, -2.36, 2.35, at, 12, .31)
    p.lathe("Brass", [(.33, 2.3), (.38, 2.36), (.33, 2.42)], (*at, 0), 14)
    p.lathe("Wood", [(.32, 2.4), (.34, 2.6), (.48, 2.9)], (*at, 0), 14)
    for i in range(8):                                    # leaves of the capital
        a = i * math.pi / 4
        c, d = math.cos(a), math.sin(a)
        p.leaf("Brass", [(at[0] + r * c, at[1] + r * d, z) for r, z in ((.34, 2.4), (.38, 2.55), (.44, 2.7), (.54, 2.83), (.6, 2.78))], [.14, .22, .2, .12, .03], .05, (-d, c, 0))
    p.box("Wood", (1.1, 1.05, .16), (*at, 2.98))
p.box("Wood", (8.4, 2.4, .5), (0, .25, 3.3))
p.box("Brass", (8.46, 2.4, .07), (0, .22, 3.58))
p.box("Wood", (8.2, 2.2, .3), (0, .3, 3.75))
p.box("Wood", (9.0, 2.7, .24), (0, .15, 4.02))
for i in range(17):
    p.box("Wood", (.24, .2, .18), ((i - 8) * .48, -.88, 3.8))
R = (4.4 ** 2 + 1.25 ** 2) / 2.5
half = math.degrees(math.asin(4.4 / R))
mid = 4.14 + 1.25 - R
p.hoop("Wood", R - .3, R, -1.2, 1.4, (0, mid), 90 - half, 90 + half, 20)
bow = [((R - .28) * math.cos(math.radians(a)), mid + (R - .28) * math.sin(math.radians(a))) for a in [90 - half * .93 + half * .93 * 2 * i / 16 for i in range(17)]]
p.extrude("Wood", [(bow[-1][0], 4.1), (bow[0][0], 4.1)] + bow, "y", -.7, 1.3)
p.m = move(0, -.7, 4.66) @ turn("X", 90)
p.lathe("Brass", [(.36, 0), (.36, .06), (.29, .1), (.24, .05), (.12, .08), (.02, .16)], (0, 0, 0), 16)
for s in (-1, 1):                                         # sprays of laurel beside the rosette
    for i in range(6):
        for up in (-1, 1):
            p.m = move(s * (.55 + i * .3), -.76, 4.62 - i * .035) @ turn("Y", s * (90 - up * 32))
            laurel((0, 0, .15), .36, .14)
p.m = None

# the panel behind the head and the wreath round it
p.box("NightMarble", (6.0, 1.5, 6.3), (0, .55, .1))
p.hoop("Brass", 2.62, 2.74, -.3, -.1, (0, 0), 0, 360, 48)
for i in range(44):
    for s in (-1, 1):
        p.m = turn("Y", i * 360 / 44) @ move(s * .1, -.27, 2.72) @ turn("Y", 90 + s * 28)
        laurel((0, 0, 0), .4, .15)

# the dark of the throat, seen from within; teeth and tongue. All in the head's own place, before it is laid on the panel
p.m = LAY
def bowl(mat, c, r, z0, z1, n=20, rows=8, inside=True):
    rings = []
    for i in range(rows + 1):
        h = z0 + (z1 - z0) * i / rows
        q = max(.001, 1 - h * h) ** .5
        rings.append([(K * (c[0] + r[0] * q * math.cos(a)), K * (c[1] + r[1] * q * math.sin(a)), K * (c[2] + r[2] * h)) for a in [2 * math.pi * j / n for j in range(n)]])
    p.rings(mat, rings, chamfer=False, inside=inside)
bowl("Void", (0, -.64, -.31), (.2, .2, .11), -.98, .98)
bowl("Brass", (0, -.64, -.33), (.215, .2, .14), -.98, -.2, inside=False, rows=5)       # the throat from below, behind the chin
def tooth(x, y, z, r, h):                               # a fang; h below 0 points down
    p.lathe("Linen", [(r, 0), (r * .8, h * .45), (r * .15, h)], (K * x, K * y, K * z), 8, (True, True))
for s in (-1, 1):
    tooth(s * .12, -.9, -.235, .085, -.36)
    for i in range(3):
        tooth(s * (.025 + i * .03), -.935 + i * .006, -.225, .035, -.1)
    tooth(s * .165, -.82, -.25, .05, -.14)
p.part("Jaw", HINGE)
bowl("Cloth", (0, -.80, -.375), (.13, .13, .03), -.95, .95, inside=False, rows=5)      # gums
bowl("Cloth", (0, -.81, -.352), (.07, .11, .03), -.95, .95, inside=False, rows=5)      # tongue
for s in (-1, 1):
    tooth(s * .1, -.905, -.35, .07, .28)
    for i in range(3):
        tooth(s * (.018 + i * .025), -.925 + i * .006, -.35, .03, .08)
p.m = None


def lip(c):
    x = abs(c.x / K)
    return K * (-.232 - 1.25 * x * x - max(0, x - .2) * .3)


def jaw(c):
    x, y, z = c.x / K, c.y / K, c.z / K
    return abs(x) < .27 and y < -.655 and -.50 < z and c.z < lip(c) and not (z < -.44 and y > -.74)


def bronze(rgb, arm):
    """Old bronze: green-black in the hollows, a dull rubbed shine on the high places. The stains of the source are mostly left out."""
    lum = rgb @ np.float32([.3, .59, .11])
    high = np.clip(arm[:, :1], 0, 1) ** 1.6
    stain = np.clip(1 + (lum / lum.mean() - 1) * .3, .75, 1.25)[:, None]
    return np.clip((np.float32([.085, .095, .08]) * (1 - high) + np.float32([.38, .335, .235]) * high) * stain, 0, 1)


def lay(c):
    """Onto the panel, and the outer locks bent back until their tips sink into it."""
    q = LAY @ c
    out = max(0, min(1, (math.hypot(q.x / 2.35, q.z / 2.6) - .62) / .3))
    q.y += .45 * out * out * (3 - 2 * out)
    return q


a = Adopt("LionGate")
a.take("lion_head", h=2.1 * K, at=(0, -.5 * K, -1.05 * K), faces=10500, tone=bronze, cut=.2, warp=lay,
       split=("Jaw", HINGE, jaw, (lip, 2, 0), (lambda c: 0, 1, -.655 * K)))
rim = [o for q in a.meshes.values() for o in q]
a.kit(p, 2048)
key = LAY @ Vector((0, -.84 * K, -.29 * K))
print("PIECE place of the key, Roblox:", [round(v, 2) for v in (-key.x, key.z, key.y)], "hinge", [round(v, 2) for v in (-HINGE[0], HINGE[2], HINGE[1])])
a.save(floor=False)
