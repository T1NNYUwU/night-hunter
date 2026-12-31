"""The house from outside, for the scenes with the car: only its front and roofs, 150 wide. A tall middle with a round-topped gable and one great
arched window over the door; low, long wings set back behind an arcade that carries a balcony; a gabled end to each; wide eaves, slate roofs, dormers.
Of what the hall inside is made: round arches on straight columns, pale old stone, black iron, near-black oak, dull red cloth, two small lamps.
Front -y, the door's wall at y = -4. Parts: MansionFront (dressed stone, wood, iron, curtains), Walls, Roof, Ivy (each with pictures of its own),
Panes (glass, the dark rooms are built behind it), LitPanes (one room with a light: the client puts it out), Watcher (a shape in that room), Lamps."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("MansionFront", tile=9, fine=.4)
p.sheets = [["MansionFront", "Watcher"], ["Walls"], ["Roof"], ["Ivy"]]
TILE, HOME = {"Ashlar": 12, "Dressed": 6, "Brick": 5, "Wood": 5, "Cloth": 3, "IvyLeaf": 5}, {"Ashlar": "Walls", "Slate": "Roof", "IvyLeaf": "Ivy"}
plain_add = p._add


def add(mat, part, *a, **k):
    """Every material at its own scale, and in the part that it belongs to."""
    p.tile, was = TILE.get(mat, 9), (p.bm, p.pivot)
    if mat != "Wood":                                  # nobody comes near enough to see a rounded edge, but on the door
        k["chamfer"], a = False, a[:2]
    if mat in HOME:
        p.part(HOME[mat])
    plain_add(mat, part, *a, **k)
    p.bm, p.pivot = was


p._add = add
BIG = 1.25                                             # all numbers below are before this
ground = 2.1
A, C, E = 22, 60, 46                                   # half the middle; half the whole house; where the gabled ends begin
FM, FA, FB, FW, FE = -4, 10.5, -2.4, 5, -2.5           # front of the door's bay and half its width; fronts of the middle, the wings, the ends
TOP, LOW = 30.5, 24                                    # where the walls end: the middle, the wings


def shape(w, h, head=False, n=10):
    """Outline of an opening, its foot at (0, 0)."""
    if not head:
        return [(w / 2, 0), (w / 2, h), (-w / 2, h), (-w / 2, 0)]
    r = w / 2
    return [(r, 0)] + [(r * math.cos(math.pi * i / n), h - r + r * math.sin(math.pi * i / n)) for i in range(n + 1)] + [(-r, 0)]


def wall(outer, y, holes=(), thick=1.2):
    """Squared stone with real openings in it. outer: (x0, x1, z0, z1) or an outline; holes: (x, z, outline)."""
    if len(outer) == 4 and not isinstance(outer[0], tuple):
        x0, x1, z0, z1 = outer
        outer = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]
    c = bpy.data.curves.new("wall", "CURVE")
    c.dimensions, c.fill_mode, c.extrude = "2D", "BOTH", thick / 2
    for line in [outer] + [[(x + a, z + b) for a, b in o] for x, z, o in holes]:
        s = c.splines.new("POLY")
        s.points.add(len(line) - 1)
        for q, (a, b) in zip(s.points, line):
            q.co = (a, b, 0, 1)
        s.use_cyclic_u = True
    o = bpy.data.objects.new("wall", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(move(0, y + thick / 2, 0) @ turn("X", 90))
    while me.uv_layers:
        me.uv_layers.remove(me.uv_layers[0])
    b = bmesh.new()
    b.from_mesh(me)
    bpy.data.objects.remove(o)
    bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-4)
    p._add("Ashlar", b, 0, chamfer=False)


def run(mat, path, prof):
    """A moulding along a plan line (left to right, the outside in front), mitred at the corners. prof: (outwards, up)."""
    P, rows = [Vector(q) for q in path], []
    for i, q in enumerate(P):
        d = [(b - a).normalized() for a, b in zip(P[max(0, i - 1):i + 1], P[max(1, i):i + 2])]
        n = [Vector((v.y, -v.x)) for v in d]
        m = n[0] if len(n) == 1 else (n[0] + n[1]) / (1 + n[0].dot(n[1]))
        rows.append([(q.x + m.x * a, q.y + m.y * a, z) for a, z in prof])
    p.rings(mat, rows, 0, chamfer=False)


FOOT = [(-.1, 0), (.55, 0), (.55, 1.55), (.3, 1.95), (-.1, 1.95)]
CORNICE = [(-.1, 28.3), (.12, 28.3), (.16, 29.1), (.45, 29.35), (.5, 29.6), (1.05, 29.85), (1.15, 30.25), (-.1, 30.5)]
EAVES = [(a * .8, z - TOP + LOW) for a, z in CORNICE]


rnd = p.rng


def strip(x0, x1, z0, z1, y):
    """A bar of a window: from the drive only its front can be seen."""
    p.sheet("Wood", [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)], (0, -1, 0))


def window(x, y, z, w, h, head=False, light=False, bars=(2, 4), flat=False):
    """In an opening of wall(): a moulded frame of stone, a sill, sashes set back in the wall. Its foot at (x, y, z)."""
    line = shape(w, h, head)
    rows = []
    for a, b in line:
        c = Vector((a, 0, b - (h - w / 2))).normalized() if head and b > h - w / 2 else Vector((math.copysign(1, a), 0, 1 if b >= h and not head else 0))
        rows.append([(x + a + c.x * u, y - d, z + b + c.z * u) for u, d in ((0, -.3), (0, .12), (.2, .2), (.42, .2), (.46, -.05))])
    p.rings("Dressed", rows, 2, (False, False), chamfer=False)
    p.box("Dressed", (w + 1.3, .75, .3), (x, y - .1, z - .15), chamfer=False)
    if head:
        p.box("Dressed", (.6, .5, .9), (x, y - .1, z + h + .25), chamfer=False)
    elif not flat:
        run("Dressed", [(x - w / 2 - .75, y + .1), (x - w / 2 - .75, y), (x + w / 2 + .75, y), (x + w / 2 + .75, y + .1)], [(-.05, z + h + .5), (.25, z + h + .6), (.6, z + h + .95), (.6, z + h + 1.1), (-.05, z + h + 1.25)])
    back = y + .72
    frame = [[(x + a * k, back - d, z + (b - h / 2) * (1 - (1 - k) * w / h) + h / 2) for k, d in ((1, .14), (1 - .36 / w, .14), (1 - .36 / w, 0))] for a, b in line]
    p.rings("Wood", frame + frame[:1], 2, (False, False), chamfer=False)
    for i in range(1, bars[0] + 1):
        a = -w / 2 + w * i / (bars[0] + 1)
        strip(x + a - .05, x + a + .05, z, z + h - (w / 2 - math.sqrt(w * w / 4 - a * a) if head else 0), back - .08)
    for i in range(1, bars[1] + 1):
        thick = .22 if i == (bars[1] + 1) // 2 else .1
        mid = z + (h - (w / 2 if head else 0)) * i / (bars[1] + (0 if head else 1))
        strip(x - w / 2, x + w / 2, mid - thick / 2, mid + thick / 2, back - (.12 if thick > .1 else .07))
    back = [(x + a, z + b) for a, b in line]
    p.sheet("Void", [(a, y + 1.16, b) for a, b in back], (0, -1, 0), [(0, 0)] * len(back))
    if not light:                                      # drawn half open, heavy cloth in folds
        for s in (-1, 1):
            folds = [(x + s * (w / 2 - k * w * .055), y + .92 + .1 * (-1) ** k) for k in range(6)]
            for (x0, y0), (x1, y1) in zip(folds, folds[1:]):
                p.sheet("Cloth", [(x0, y0, z), (x1, y1, z), (x1, y1, z + h * .97), (x0, y0, z + h * .97)], (0, -1, 0))
    was = p.bm, p.pivot
    if light:
        p.part("LitPanes")
        p.sheet("Glow", [(a, y + 1.1, b) for a, b in back], (0, -1, 0), [(0, 0)] * len(back))
    p.part("Panes")
    n, m = bars[0] + 1, bars[1] + (0 if head else 1)
    high = h - (w / 2 if head else 0)
    cells = [[(x - w / 2 + w * (i + u) / n, z + high * (j + v) / m) for u, v in ((0, 0), (1, 0), (1, 1), (0, 1))] for i in range(n) for j in range(m)]
    if head:
        cells.append([(a, b) for a, b in back if b >= z + high - .01])
    for q in cells:
        if not light and rnd.random() < .07:           # broken: a splinter is left in the frame
            q = [q[0], q[1], (q[0][0] + (q[1][0] - q[0][0]) * rnd.uniform(.1, .9), q[0][1] + .6)]
        tx, tz = rnd.uniform(-.02, .02), rnd.uniform(-.02, .02)
        cx, cz = q[0]
        p.sheet("NightPane", [(a, y + .72 + (a - cx) * tx + (b - cz) * tz, b) for a, b in q], (0, -1, 0), [(0, 0)] * len(q))
    p.bm, p.pivot = was


def slope(*q):
    """One face of a roof: two points at the eaves, then its top. The slates hang from the top line."""
    q = [Vector(v) for v in q]
    n = (q[1] - q[0]).cross(q[2] - q[0]).normalized()
    if n.z < 0:
        q[0], q[1], n = q[1], q[0], -n
        q[2:] = q[2:][::-1]
    along = (q[1] - q[0]).normalized()
    up = n.cross(along)
    high = max((v - q[0]).dot(up) for v in q)
    b = bmesh.new()
    b.faces.new([b.verts.new(v) for v in q])
    p._add("Slate", b, None, [((v - q[0]).dot(along) / 15, .92 - (high - (v - q[0]).dot(up)) / 17.6) for v in q], chamfer=False, known=True)


def lead(*P):
    p.tube("Iron", P, .17, 4)


def spike(x, y, z):
    p.lathe("Iron", [(.3, z - .3), (.16, z + .3), (.34, z + .75), (.1, z + 1.1), (.02, z + 2.9)], (x, y, 0), 6)


def chimney(x, y, z, high, pots, d=2.1):
    """A brick stack from z up to high, as wide as its row of pots."""
    w = .95 * pots + .5
    p.box("Brick", (w, d, high - z), (x, y, (high + z) / 2), chamfer=False)
    for u, h, t in ((.12, high - 1.3, .3), (.28, high - .3, .35), (.42, high + .05, .4)):
        p.box("Brick" if u < .4 else "Dressed", (w + 2 * u, d + 2 * u, t), (x, y, h), chamfer=False)
    for i in range(pots):
        h = 1.5 + .35 * ((i * 7 + int(abs(x))) % 3)
        p.rings("Brick", [[(x + (i - (pots - 1) / 2) * .95 + r * math.cos(math.pi * k / 4), y + r * math.sin(math.pi * k / 4), v) for k in range(8)] for r, v in ((.4, high + .2), (.3, high + h - .3), (.4, high + h - .2), (.36, high + h))], 2, (False, True), chamfer=False)


def coping(x, half, z, rise, y):
    """The sloping stones on a gable."""
    long, tilt = math.hypot(half + 1, rise + .5), math.degrees(math.atan2(rise, half))
    for s in (-1, 1):
        for u, d, h in ((0, 1.2, .34), (.3, 1.7, .26)):
            p.m = move(x + s * (half + .7) / 2, y, z + rise / 2 + .1 + u) @ turn("Y", s * tilt)
            p.box("Dressed", (long, d, h), (0, 0, 0), chamfer=False)
            p.m = None


def eye(x, y, z, r):
    """A small round window."""
    p.hoop("Dressed", r, r + .4, y - .3, y + .3, (x, z), 0, 360, 14)
    was = p.bm, p.pivot
    p.part("Panes")
    p.sheet("NightPane", [(x + r * math.cos(t), y - .02, z + r * math.sin(t)) for t in [2 * math.pi * i / 14 for i in range(14)]], (0, -1, 0), [(0, 0)] * 14)
    p.bm, p.pivot = was
    p.sheet("Void", [(x + r * math.cos(t), y + .02, z + r * math.sin(t)) for t in [2 * math.pi * i / 14 for i in range(14)]], (0, -1, 0), [(0, 0)] * 14)


# the middle: the door's bay under its round gable, the great window of the stairs, one window a floor on each side
D, SPRING, RISE = 4.2, 7.8, 5.4                        # the doorway: half its width, where its arch begins. How high the gable is
R = (FA ** 2 + RISE ** 2) / (2 * RISE)
arc = [(R * math.sin(t), TOP + RISE - R + R * math.cos(t)) for t in [math.asin(FA / R) * (1 - i / 9) for i in range(19)]]
bay = [(0, 19.6, 6.2, 10.2, True), (-5.3, 19.6, 2.2, 7.2, True), (5.3, 19.6, 2.2, 7.2, True)]
wall([(-FA, 0), (FA, 0)] + arc, FM, [(x, z, shape(w, h, head)) for x, z, w, h, head in bay] + [(0, ground, shape(2 * D, SPRING - ground + D, True, 16))])
for x, z, w, h, head in bay:
    window(x, FM, z, w, h, head, bars=(3, 4) if w > 3 else (1, 4))
p.box("Dressed", (15, .9, .5), (0, FM - .15, 19.2), chamfer=False)
p.rings("Dressed", [[(x * (1 + u / R), FM - d, z + u * z / 60) for u, d in ((-.9, -.3), (-.9, .2), (-.5, .35), (0, .9), (.5, 1.0), (.62, .2), (.5, -.4))] for x, z in arc], 1, chamfer=False)
eye(0, FM - .05, 33.1, 1.05)
for x in (-FA + 1, FA - 1):                            # flat pillars that carry it
    p.box("Dressed", (1.7, .5, 26.4), (x, FM - .15, 15.1), chamfer=False)
    for z, h, w in ((2.6, 1.2, 2.1), (27.3, .3, 1.9), (27.8, .8, 2.15)):
        p.box("Dressed", (w, .85, h), (x, FM - .2, z), chamfer=False)
for s in (-1, 1):
    wall((*sorted((s * FA, s * A)), 0, TOP), FB, [(s * 16.2, z, shape(4, h, head)) for z, h, head in ((3.6, 9.4, True), (18.2, 8.6, False))])
    p.box("Ashlar", (1, 5, TOP), (s * (FA - .5), FM + 2.6, TOP / 2), grain=1, chamfer=False)
    window(s * 16.2, FB, 3.6, 4, 9.4, True)
    window(s * 16.2, FB, 18.2, 4, 8.6)
    p.box("Ashlar", (1.2, 17.2, TOP), (s * (A - .6), FB + 9.8, TOP / 2), grain=1, chamfer=False)
    for i in range(24):                                # dressed corners, long and short
        w = 1.7 if i % 2 else 1.05
        p.box("Dressed", (w, .3, 1.02), (s * (A + .12 - w / 2), FB + .03, 2.7 + i * 1.09), chamfer=False)
front = [(-A, 15), (-A, FB), (-FA, FB), (-FA, FM), (FA, FM), (FA, FB), (A, FB), (A, 15)]
run("Dressed", front, FOOT)
for q in (front[:4], front[4:]):                       # broken by the gable
    x = q[-1][0] if q[-1][1] == FM else q[0][0]
    run("Dressed", q + [(-FA + 2.2, FM)] if x < 0 else [(FA - 2.2, FM)] + q, CORNICE)
    run("Dressed", q, [(-.1, 15.6), (.12, 15.6), (.2, 15.95), (.4, 16.1), (.4, 16.4), (-.1, 16.6)])

# its roof, hipped, with wide eaves
pitch, ridge = .62, 10
lo, hi, y0 = TOP - .1, TOP - .1 + .62 * (ridge - FB + 1.7), FB - 1.7
xo, xi = A + 1.7, A + 1.7 - (ridge - y0)
slope((-xo, y0, lo), (xo, y0, lo), (xi, ridge, hi), (-xi, ridge, hi))
lead((-xi, ridge, hi), (xi, ridge, hi))
rise = [(x * 1.06, TOP + .2 + (z - TOP) * 1.02) for x, z in arc]                     # the round gable runs back into it
p.extrude("Slate", rise, "y", FM + .6, 9.4)
for s in (-1, 1):
    slope((s * xo, y0, lo), (s * xo, 16, lo), (s * xi, 16, hi), (s * xi, ridge, hi))
    lead((s * xo, y0, lo), (s * xi, ridge, hi))
    spike(s * xi, ridge, hi)
    p.box("Dressed", (xo - FA, 1.9, .2), (s * (xo + FA) / 2, FB - .75, TOP - .18), chamfer=False)
    p.box("Iron", (xo - FA, .4, .35), (s * (xo + FA) / 2, FB - 1.75, TOP - .15), chamfer=False)
    p.box("Dressed", (1.9, 17, .2), (s * (A + .75), FB + 8, TOP - .18), chamfer=False)
    chimney(s * (xi - 1.4), ridge + 1.2, hi - 2, hi + 6, 3, 1.8)

for s in (-1, 1):
    # a wing: the wall set back, in front of it an arcade with a balcony on top
    openings = [(s * x, z, 3.6, h, head, s < 0 and head is False and x == 32) for x in (32, 38) for z, h, head in ((3.2, 7.6, True), (15.3, 6.8, False))]
    wall((*sorted((s * A, s * E)), 0, LOW), FW, [(x, z, shape(w, h, head)) for x, z, w, h, head, _ in openings])
    for x, z, w, h, head, light in openings:
        window(x, FW, z, w, h, head, light)
    y, bays = -.9, [A + 1 + 6 * i for i in range(5)]
    outline = [(E, 13.3), (A, 13.3), (A, 8.2)]
    for a, b in zip(bays, bays[1:]):
        outline += [((a + b) / 2 - 2.35 * math.cos(math.pi * i / 10), 8.2 + 2.35 * math.sin(math.pi * i / 10)) for i in range(11)]
        p.hoop("Dressed", 2.35, 2.75, y - .18, y + .1, (s * (a + b) / 2, 8.2), 0, 180, 10)
    outline += [(E, 8.2)]
    wall([(s * x, z) for x, z in outline], y, thick=1)
    for x in bays:
        p.box("Dressed", (1.5, 1.4, .8), (s * x, y + .5, 1.8), chamfer=False)
        p.lathe("Dressed", [(.66, 2.2), (.5, 2.6), (.42, 7.25), (.62, 7.75)], (s * x, y + .5, 0), 7)
        p.box("Dressed", (1.35, 1.35, .45), (s * x, y + .5, 7.98), chamfer=False)
    x = s * (A + E) / 2
    p.box("Dressed", (E - A, FW - y + .5, 1.4), (x, (FW + y) / 2 - .2, .7), chamfer=False)
    p.box("Dressed", (E - A, FW - y + .7, .5), (x, (FW + y) / 2 - .35, 13.45), chamfer=False)
    p.box("Dressed", (E - A, .3, .3), (x, y - .15, 12.9), chamfer=False)
    for z, d, t in ((14, .12, .12), (16.5, .22, .16)):
        p.box("Iron", (E - A, d, t), (x, y + .1, z), chamfer=False)
    for i in range(9):
        a = s * (A + 3 * i)
        p.box("Iron", (.2, .2, 2.8), (a, y + .1, 15.1), chamfer=False)
        if i < 8:
            for k in (.6, 1.2, 1.8, 2.4):
                strip(a + s * k - .04, a + s * k + .04, 14, 16.5, y + .1)
            for k in range(8):                         # a ring under the rail
                t = [math.pi / 4 * (k + j) for j in (0, 1)]
                p.sheet("Iron", [(a + s * 1.5 + r * math.cos(v), y + .06, 16.05 + r * math.sin(v)) for r, v in ((.24, t[0]), (.34, t[0]), (.34, t[1]), (.24, t[1]))], (0, -1, 0))
    p.box("Dressed", (E - A + 1, 1.6, .2), (x, FW - .75, LOW - .08), chamfer=False)                  # the underside of the eaves, a gutter along them
    p.box("Iron", (E - A, .4, .35), (x, FW - 1.6, LOW - .05), chamfer=False)
    # the end of the wing: a gable to the front
    m, half, up = s * (E + C) / 2, (C - E) / 2, 6.2
    wall([(m - half, 0), (m + half, 0), (m + half, LOW), (m, LOW + up), (m - half, LOW)], FE, [(m, 3.4, shape(5, 9.2, True)), (m, 15.6, shape(5, 7.4))])
    window(m, FE, 3.4, 5, 9.2, True, bars=(3, 4))
    window(m, FE, 15.6, 5, 7.4, bars=(3, 4))
    eye(m, FE - .05, LOW + 2.2, .75)
    coping(m, half, LOW, up, FE + .2)
    for x, y0, y1 in ((s * (C - .6), FE + 1.2, 16), (s * (E + .6), FE + 1.2, FW + 1)):
        p.box("Ashlar", (1.2, y1 - y0, LOW), (x, (y0 + y1) / 2, LOW / 2), grain=1, chamfer=False)
    path = [(m - half, 15 if s < 0 else FW), (m - half, FE), (m + half, FE), (m + half, FW if s < 0 else 15)]
    run("Dressed", path, FOOT)
    run("Dressed", path, [(-.1, 13.2), (.12, 13.2), (.35, 13.6), (.35, 13.95), (-.1, 14.1)])
    run("Dressed", [(s * A, FW), (s * E, FW)][::s], EAVES)
    for q in (path[:2], path[2:]):
        run("Dressed", q, EAVES)
    for e in (-1, 1):
        p.box("Dressed", (1.9, .9, 1.2), (m + e * (half - .4), FE - .1, LOW - .3), chamfer=False)       # the stones on which the coping stands
        for i in range(19):
            w = 1.5 if i % 2 else .95
            p.box("Dressed", (w, .3, 1.02), (m + e * (half + .12 - w / 2), FE + .03, 2.7 + i * 1.09), chamfer=False)
    # roofs of the wing and of its end
    g, y0, top = .8, FW - 1.5, 14
    z0, z1 = LOW, LOW + g * (top - FW + 1.5)
    slope((s * (A - 1), y0, z0), (s * (C + 1.2), y0, z0), (s * (C + 1.2 - (top - y0)), top, z1), (s * (A - 1), top, z1))
    slope((s * (C + 1.2), y0, z0), (s * (C + 1.2), 16, z0), (s * (C + 1.2 - (top - y0)), 16, z1), (s * (C + 1.2 - (top - y0)), top, z1))
    lead((s * (A - 1), top, z1), (s * (C + 1.2 - (top - y0)), top, z1))
    for e in (-1, 1):
        slope((m + e * (half + 1), FE + .5, LOW - .9), (m + e * (half + 1), 12, LOW - .9), (m, 12, LOW + up - .05), (m, FE + .5, LOW + up - .05))
        p.box("Dressed", (1.2, 14, .2), (m + e * (half + .4), FE + 7.5, LOW - .95), chamfer=False)
    lead((m, FE + .5, LOW + up), (m, 11, LOW + up))
    chimney(s * 45, top + .3, z1 - 2, z1 + 5.4, 2, 1.7)
    x, y, zd = s * 34, y0 + 3, z0 + g * 3              # a dormer
    p.box("Slate", (2.9, 4, 3.2), (x, y + 2, zd + 1.4), chamfer=False)
    window(x, y - .8, zd + .4, 1.7, 2.3, bars=(1, 2), flat=True)
    p.box("Dressed", (3, .1, 3.5), (x, y + .5, zd + 1.5), chamfer=False)
    p.extrude("Slate", [(x - 1.95, zd + 2.9), (x + 1.95, zd + 2.9), (x, zd + 4.3)], "y", y - 1.1, y + 6)

for x, z, w, high in ((16.2, 3.6, 4, 8), (-53, 3.4, 5, 7)):         # two windows nailed up with boards
    for i in range(4):
        p.m = move(x + rnd.uniform(-.2, .2), (FB if x > 0 else FE) - .32 - .06 * (i % 2), z + 1 + i * high / 4) @ turn("Y", rnd.uniform(-9, 9))
        p.box("Planks", (w + 1.3, .14, .95), (0, 0, 0), chamfer=False)
        p.m = None

# porch: steps, four columns, a balcony on top
for i in range(5):
    d = 6.6 + (5 - i) * 1.1
    p.box("Dressed", (22.6 - i * .3, d, .42), (0, -4 - d / 2, .21 + i * .42), chamfer=False)
for x in (-9.3, -7.5, 7.5, 9.3):
    p.box("Dressed", (1.5, 1.5, .5), (x, -9.6, 2.35), chamfer=False)
    p.lathe("Dressed", [(.7, 2.6), (.74, 2.8), (.56, 3.05), (.56, 6.5), (.47, 12), (.55, 12.1), (.5, 12.25), (.72, 12.7)], (x, -9.6, 0), 9)
    p.box("Dressed", (1.55, 1.55, .35), (x, -9.6, 12.87), chamfer=False)
p.box("Dressed", (20.4, 6.4, .3), (0, -7.2, 13.2), chamfer=False)
run("Dressed", [(-10.2, -4), (-10.2, -10.4), (10.2, -10.4), (10.2, -4)], [(-1.4, 13), (0, 13), (.05, 13.7), (.15, 13.8), (.18, 14.1), (.65, 14.4), (.7, 14.65), (-1.4, 14.75)])
p.extrude("Dressed", [(-10, 14.7), (10, 14.7), (0, 18.3)], "y", -10.2, FM + .2)
coping(0, 10, 14.7, 3.6, -10.2)
p.hoop("Dressed", .75, 1.05, -10.5, -10.1, (0, 16.1), 0, 360, 14)
p.extrude("Slate", [(-10.9, 14.75), (10.9, 14.75), (0, 18.6)], "y", -9.6, FM)

# the front door: a real doorway in the wall, an oak frame, two round-topped leaves half open on darkness
bend = shape(2 * D, SPRING - ground + D, True, 16)
p.rings("Ashlar", [[(a, y, ground + b) for a, b in bend] for y in (FM + 1.1, .7)], 1, (False, False), chamfer=False, inside=True)
p.sheet("Void", [(a, .6, ground + b) for a, b in bend], (0, -1, 0), [(0, 0)] * len(bend))
p.box("Dressed", (2 * D, 4.8, .4), (0, -1.8, 1.95), chamfer=False)
p.hoop("Dressed", D, D + .7, -4.45, -3.9, (0, SPRING), 0, 180, 18)
p.hoop("Dressed", D + .7, D + .95, -4.62, -3.9, (0, SPRING), 0, 180, 18)
p.box("Dressed", (.9, .9, 1.5), (0, -4.4, SPRING + D + .5), chamfer=False)
p.hoop("Wood", D - .3, D + .02, -4.0, -3.5, (0, SPRING), 0, 180, 18)
for s in (-1, 1):
    p.box("Dressed", (.72, .6, SPRING - 2.1), (s * (D + .36), -4.15, (SPRING + 2.1) / 2), chamfer=False)
    p.box("Dressed", (1.1, .85, .9), (s * (D + .42), -4.2, 2.55), chamfer=False)
    p.box("Dressed", (1.1, .85, .35), (s * (D + .42), -4.2, SPRING - .1), chamfer=False)
    p.box("Wood", (.3, .6, SPRING - 2.1), (s * (D - .14), -3.75, (SPRING + 2.1) / 2), chamfer=False)
    L = D - .32
    p.m = move(s * L, -3.4, 0) @ turn("Z", -s * 52)
    q = lambda r, t: (-s * (L - r * math.cos(t)), SPRING + r * math.sin(t))
    turnto = [math.pi / 2 * i / 8 for i in range(9)]
    p.extrude("Wood", [(0, 2.2), *(q(L, t) for t in turnto), (-s * L, 2.2)], "y", -.15, .15)
    for z, h in ((3.75, 2.1), (6.4, 2.7)):             # raised panels, the top one follows the arch
        p.door(L - .5, h, (-s * L / 2, -.15, z))
    for a, b, d in ((.42, .34, .1), (.62, .5, .16)):
        e = math.asin(b / (L - a))
        p.extrude("Wood", [(-s * (L - k * math.cos(t)), SPRING + k * math.sin(t)) for k, t in [(b * 2 ** .5, math.pi / 4)] + [(L - a, e + (math.pi / 2 - 2 * e) * i / 8) for i in range(9)]], "y", -.15 - d, -.1)
    for z in (2.95, 5.05, 7.75):                       # long strap hinges
        p.box("Iron", (2.3, .1, .2), (-s * 1.2, -.22, z), chamfer=False)
    p.box("Brass", (.34, .08, 1.2), (-s * (L - .26), -.24, 5.6), chamfer=False)
    p.tube("Brass", [(-s * (L - .26), y, z) for y, z in ((-.26, 5.3), (-.55, 5.35), (-.6, 5.6), (-.55, 5.85), (-.26, 5.9))], .06, 4)
    p.m = None
    x = s * 6.2                                        # lanterns beside the door, on brackets
    p.box("Iron", (.4, .14, 1.2), (x, -4.1, 10), chamfer=False)
    p.tube("Iron", [(x, -4.1, 10.4), (x, -4.7, 10.8), (x, -5.2, 10.5), (x, -5.2, 10.1)], .06, 3)
    p.lathe("Iron", [(.52, 9.6), (.4, 9.8), (.1, 10.1)], (x, -5.2, 0), 6)
    p.lathe("Iron", [(.06, 8.15), (.24, 8.3), (.36, 8.42)], (x, -5.2, 0), 6, caps=(True, True))
    for k in range(6):
        t = math.pi / 3 * k
        p.tube("Iron", [(x + .33 * math.cos(t), -5.2 + .33 * math.sin(t), 8.4), (x + .44 * math.cos(t), -5.2 + .44 * math.sin(t), 9.62)], .03, 2)
    p.tube("Iron", [(s * (FA + .5), FB - .3, z) for z in (.3, 28)], .15, 4)             # rainwater pipes in the corners
    p.box("Iron", (.7, .6, .8), (s * (FA + .5), FB - .3, 28), chamfer=False)
p.part("Lamps")
for s in (-1, 1):
    p.lathe("Glow", [(.27, 8.44), (.36, 9.58)], (s * 6.2, -5.2, 0), 6)
p.part("MansionFront")

# ivy: stems that climb and fork, thick with leaves at the foot and thin where it still grows
LEAF = [(0, -.1), (.42, -.1), (.36, .3), (0, .78), (-.36, .3), (-.42, -.1)]


def leaf(x, y, z, size):
    m = move(x, y, z) @ turn("X", rnd.uniform(-42, 8)) @ turn("Z", rnd.uniform(-35, 35)) @ turn("Y", 180 + rnd.uniform(-60, 60))
    b = bmesh.new()
    b.faces.new([b.verts.new(m @ Vector((a * size, -.05 * (abs(a) < .1), c * size))) for a, c in LEAF])
    p._add("IvyLeaf", b, chamfer=False, face=(0, -1, 0))


def vine(x, y, z, way, long, thick, lo, hi):
    if long < 2.6:
        return
    P = [(x, y - .1, z)]
    for i in range(int(long / 1.3)):
        way += rnd.uniform(-.42, .42) - way * .12
        x, z = min(hi, max(lo, x + 1.3 * math.sin(way))), z + 1.3 * math.cos(way)
        P.append((x, y - .1, z))
        left = 1 - i * 1.3 / long
        for _ in range(3 + int(5 * left)):
            leaf(min(hi, max(lo, x + rnd.gauss(0, .3 + .75 * left))), y - rnd.uniform(.12, .5), max(1.5, z + rnd.uniform(-.8, .8)), rnd.uniform(.6, 1) * (.7 + .4 * left))
        if thick > .07 and i > 1 and left > .3 and rnd.random() < .3:
            vine(x, y, z, way + rnd.choice((-1, 1)) * rnd.uniform(.6, 1.1), long * rnd.uniform(.3, .5) * left, thick * .5, lo, hi)
    for (x0, _, z0), (x1, _, z1) in zip(P[::2], P[2::2]):      # the stem: one ridge, seen only from the front
        for e in (-1, 1):
            p.sheet("IvyLeaf", [(x0 + e * thick, y, z0), (x0, y - thick, z0), (x1, y - thick, z1), (x1 + e * thick, y, z1)], (0, -1, 0))


for x, y, long, lo, hi in ((-58.8, FE, 24, -59.8, -56.4), (-57.4, FE, 15, -59.8, -56.4), (-20.8, FB, 26, -21.9, -18.9), (-20, FB, 14, -21.9, -18.9), (45.2, -.9, 12, 43.6, 47.6), (47, FE, 21, 46.2, 49.4), (48, FE, 12, 46.2, 49.4), (29, -.9, 11, 28.2, 30), (58.9, FE, 9, 56.6, 59.8)):
    vine(x, y, .2, 0, long, .14, lo, hi)

# somebody stands in the lit window
p.part("Watcher")
man = [(-1.5, 0), (-1.5, 2.6), (-1.35, 3.15), (-.95, 3.42), (-.42, 3.6), (-.3, 3.8), (-.33, 4.02), (-.47, 4.3), (-.52, 4.7), (-.46, 5.05), (-.28, 5.3), (0, 5.38)]
man += [(-x, z) for x, z in man[-2::-1]]
p.sheet("Void", [(-31.8 + x, FW + .98, 15.3 + z) for x, z in man], (0, -1, 0), [(0, 0)] * len(man))
for bm, _ in p.parts.values():                         # nobody ever goes behind the house
    for b in bm.values():
        b.transform(Matrix.Scale(BIG, 4))
        b.normal_update()
        bmesh.ops.delete(b, geom=[f for f in b.faces if f.normal.y > .8 or f.normal.z < -.95 and f.calc_center_median().z < 1], context="FACES")
p.save(pixels=2048)
