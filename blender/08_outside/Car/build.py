"""The car they come and leave in: an old four-door saloon, 15 studs long. Seats and a dashboard inside, since one shot looks out through its windscreen.
Parts: Car (all that is baked), Glass, HeadLights, TailLights, Wheel1..4 (turning round their axles)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Car", tile=3)
AX = (-4.65, 4.55)                                    # the axles; front = -Y
R, TRACK = 1.05, 2.62


def at(y, table):
    return np.interp(y, *zip(*table))


# lower body: half width, sill and shoulder height, height of the lid (bonnet, waist, boot) along the length
WIDE = [(-7.4, 2.55), (-7.1, 2.82), (-6, 2.98), (-3, 3.06), (2, 3.08), (5.5, 2.98), (7, 2.8), (7.35, 2.6)]
SILL = [(-7.4, 1.35), (-7, 1.02), (-6, .9), (6, .9), (7, 1.05), (7.35, 1.35)]
LID = [(-7.4, 2.75), (-7.2, 2.95), (-6.6, 3.05), (-3.0, 3.3), (-2.4, 3.34), (3.4, 3.4), (6.4, 3.3), (7.1, 3.15), (7.35, 2.95)]
rows = []
for y in [-7.4, -7.3, -7.1, -6.6, -6, -5, -4, -3, -2, 0, 2, 3.4, 4.5, 5.5, 6.4, 6.9, 7.2, 7.35]:
    w, lo, hi = at(y, WIDE), at(y, SILL), at(y, LID)
    side = [(w * .88, lo), (w * .97, lo + .14), (w, lo + (hi - lo) * .42), (w * .995, lo + (hi - lo) * .62), (w * .965, hi - .2), (w * .93, hi - .06), (w * .85, hi), (w * .45, hi + .07)]
    rows.append([(x, y, z) for x, z in side] + [(-x, y, z) for x, z in side[::-1]])


def cut(bm, tool):
    """bm minus tool, both closed."""
    objs = []
    for b in (bm, tool):
        bmesh.ops.recalc_face_normals(b, faces=b.faces)
        me = bpy.data.meshes.new("cut")
        b.to_mesh(me)
        b.free()
        o = bpy.data.objects.new("cut", me)
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    m = objs[0].modifiers.new("cut", "BOOLEAN")
    m.object, m.operation, m.solver = objs[1], "DIFFERENCE", "EXACT"
    me = bpy.data.meshes.new_from_object(objs[0].evaluated_get(bpy.context.evaluated_depsgraph_get()))
    for o in objs:
        bpy.data.objects.remove(o)
    out = bmesh.new()
    out.from_mesh(me)
    return out


def solid(rings):
    b = bmesh.new()
    V = [[b.verts.new(q) for q in r] for r in rings]
    n = len(V[0])
    for lo, hi in zip(V, V[1:]):
        for i in range(n):
            b.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
    b.faces.new(V[0][::-1])
    b.faces.new(V[-1])
    return b


def block(x0, x1, y0, y1, z0, z1):
    return solid([[(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)] for z in (z0, z1)])


hull = solid(rows)
hull = cut(hull, block(-2.62, 2.62, -2.3, 3.3, 1.25, 5))          # the cabin's hollow
for y in AX:
    for s in (-1, 1):
        circle = [(math.cos(2 * math.pi * i / 28), math.sin(2 * math.pi * i / 28)) for i in range(28)]
        hull = cut(hull, solid([[(x, y + 1.3 * a, R + 1.3 * b) for a, b in circle] for x in (s * 1.9, s * 3.6)]))
p._add("Paint", hull, chamfer=False)
for y in AX:                                          # inside of the arches
    for s in (-1, 1):
        p.rings("Void", [[(x, y + 1.28 * math.cos(t), R + 1.28 * math.sin(t)) for t in [math.pi * i / 14 - .1 for i in range(15)]] for x in (s * 1.92, s * 2.9)], caps=(False, False), chamfer=False, inside=True) if False else None

# the roof on its pillars. BELT = foot of the glass, TOP = edge of the roof: x, y, z of the four corners each side
belt, top = 3.36, 4.98
F0, F1, B0, B1 = -2.75, -1.35, 4.35, 3.05              # windscreen foot and head, rear window foot and head
bx, tx = 2.72, 2.2
roof = []
for y, k, z in ((F1 - .12, .9, -.05), (F1 + .1, .97, .02), (-.4, 1, .1), (.9, 1, .13), (2.2, 1, .1), (B1 - .1, .97, .03), (B1 + .12, .9, -.05)):
    w = tx * k + .08
    prof = [(w, top + z - .16), (w + .02, top + z - .06), (w * .93, top + z + .04), (w * .6, top + z + .13), (0, top + z + .16)]
    roof.append([(x, y, q) for x, q in prof] + [(-x, y, q) for x, q in prof[-2::-1]])
p.rings("Paint", roof, chamfer=False)


def bar(a, b, w, d=.16, mat="Paint"):
    """A flat pillar from a to b, w wide along Y."""
    a, b = Vector(a), Vector(b)
    for s in (-1, 1):
        p.rings(mat, [[(s * (q.x + dx), q.y + dy, q.z) for dx, dy in ((-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2))] for q in (a, b)], chamfer=False)


bar((bx, F0, belt - .1), (tx, F1, top), .2)
bar((bx + .02, .55, belt - .1), (tx + .02, .6, top), .22)
bar((bx, B0 - .35, belt - .1), (tx, B1 - .2, top), .62)
bar((bx + .1, .55, 1.2), (bx + .1, .55, belt), .2)
for s in (-1, 1):                                     # chrome under the windows, a strip along the flank
    p.box("Steel", (.06, 6.9, .08), (s * 2.86, .85, 3.38))
    p.box("Steel", (.05, 9.6, .09), (s * 3.07, 0.2, 2.2))
    for y, z0, z1 in ((-2.35, 1.15, 3.3), (.56, 1.05, 3.34), (3.28, 2.3, 3.34)):     # the gaps round the doors
        p.box("Void", (.03, .045, z1 - z0), (s * (at(y, WIDE) - .012), y, (z0 + z1) / 2), chamfer=False)
    for y in (0.05, 2.75):
        p.box("Steel", (.09, .55, .1), (s * 3.07, y, 2.85))
    p.box("Paint", (.42, .22, .32), (s * 3.12, -2.05, 3.62))                         # wing mirrors
    p.box("Steel", (.34, .03, .25), (s * 3.12, -1.93, 3.62))
    p.box("Paint", (.3, .08, .08), (s * 2.86, -2.05, 3.5))
p.box("Void", (5.3, .04, .03), (0, -2.98, 3.395), chamfer=False)                      # bonnet and boot lid
p.box("Void", (5.0, .04, .03), (0, 4.62, 3.45), chamfer=False)
p.box("Steel", (.07, 3.9, .07), (0, -4.9, 3.33), rot=(3.2, 0, 0))

# nose: grille between two round lamps, bumper, number plate
p.box("Void", (5.0, .16, .82), (0, -7.38, 2.18))
for i in range(6):
    p.box("Steel", (2.9, .07, .045), (0, -7.5, 1.86 + i * .13))
for x in (-1.5, 0, 1.5):
    p.box("Steel", (.06, .09, .8), (x, -7.5, 2.18))
p.box("Steel", (5.2, .1, .07), (0, -7.46, 2.62))
p.box("Steel", (5.2, .1, .07), (0, -7.46, 1.75))
for s in (-1, 1):
    p.m = move(s * 2.05, -7.42, 2.18) @ turn("X", 90)
    p.lathe("Steel", [(.3, .0), (.43, .02), (.43, .12), (.36, .17), (.35, .05)], (0, 0, 0), 16)
    p.m = None
for y, d in ((-7.62, -1), (7.55, 1)):                  # bumpers with their ends bent round
    path = [(-3.12, y - d * .95, 1.35), (-3.02, y - d * .3, 1.35), (-2.7, y, 1.35), (2.7, y, 1.35), (3.02, y - d * .3, 1.35), (3.12, y - d * .95, 1.35)]
    p.rings("Steel", [[(x, q + d * b, z + a) for a, b in ((-.2, -.08), (-.2, .05), (0, .1), (.2, .05), (.2, -.08))] for x, q, z in path], chamfer=False)
    for s in (-1, 1):
        p.box("Rubber", (.16, .16, .5), (s * 1.5, y + d * .1, 1.36))
    p.box("Enamel", (1.5, .05, .42), (0, y + d * .13, 1.38 if d < 0 else 2.15) if d < 0 else (0, 7.4, 2.2))
p.box("Void", (5.0, .1, .62), (0, 7.3, 2.62))
p.box("Steel", (5.1, .12, .05), (0, 7.33, 2.95))
p.box("Steel", (5.1, .12, .05), (0, 7.33, 2.29))
p.tube("Iron", [(1.7, 6.2, .85), (1.7, 7.6, .8)], .1, 8)
p.box("Void", (4.9, 13.2, .3), (0, 0, .95))             # what is under it

# inside: floor, two rows of seats, dashboard, wheel
p.box("Rag", (5.2, 5.6, .1), (0, .5, 1.3))
for y, xs, w in ((-.45, (-1.22, 1.22), 1.9), (2.35, (0,), 4.7)):
    for x in xs:
        p.box("Leather", (w, 1.6, .5), (x, y, 1.72))
        p.box("Leather", (w, .42, 1.75), (x, y + .85, 2.7), rot=(-10, 0, 0))
p.box("Leather", (5.1, .8, .75), (0, -2.35, 2.95))
p.box("Wood", (5.0, .06, .3), (0, -1.94, 2.95))
p.box("Void", (1.3, .06, .3), (1.22, -1.92, 3.12))
for x in (.95, 1.5):
    p.m = move(x, -1.88, 3.12) @ turn("X", 90)
    p.lathe("Enamel", [(.13, 0), (.13, .02), (.001, .025)], (0, 0, 0), 12)
p.m = move(1.22, -1.5, 2.95) @ turn("X", -62)           # (Blender's +x is the driver's left hand in the game, seen from the seat)
p.hoop("Void", .52, .6, -.04, .04, (0, 0), 0, 360, 28)
p.m = p.m @ turn("X", 0)
p.box("Void", (1.1, .05, .1), (0, 0, 0))
p.box("Void", (.09, .05, .55), (0, 0, -.27))
p.m = None
p.tube("Void", [(1.22, -1.5, 2.95), (1.22, -2.2, 2.6)], .07, 6)
p.box("Void", (.8, .06, .2), (0, -1.55, 4.72))          # the mirror over the windscreen

# the glass: windscreen, rear window, two panes a side
p.part("Glass")
for y0, y1, face in ((F0, F1, (0, -1, .5)), (B0, B1, (0, 1, .5))):
    p.sheet("Glass", [(-bx, y0, belt), (bx, y0, belt), (tx, y1, top), (-tx, y1, top)], face)
for s in (-1, 1):
    for a0, a1, b0, b1 in ((F0 + .12, .45, F1 + .1, .5), (.66, B0 - .65, .7, B1 - .5)):
        p.sheet("Glass", [(s * bx, a0, belt), (s * bx, a1, belt), (s * tx, b1, top - .1), (s * tx, b0, top - .1)], (s, 0, 0))
p.part("HeadLights")
for s in (-1, 1):
    p.m = move(s * 2.05, -7.45, 2.18) @ turn("X", 90)
    p.lathe("Glow", [(.35, .02), (.3, .1), (.16, .15), (.001, .165)], (0, 0, 0), 16)
p.m = None
p.part("TailLights")
for s in (-1, 1):
    p.box("GlowRed", (1.25, .1, .42), (s * 1.85, 7.36, 2.62))

i = 0
for y in AX:
    for s in (-1, 1):
        i += 1
        p.part(f"Wheel{i}", (s * TRACK, y, R))
        p.m = move(s * TRACK, y, R) @ turn("Y", s * 90)
        p.lathe("Rubber", [(.62, -.32), (.9, -.36), (1.0, -.3), (R, -.2), (R, .2), (1.0, .3), (.9, .36), (.62, .32)], (0, 0, 0), 22)
        p.lathe("Steel", [(.64, .3), (.6, .33), (.56, .2), (.44, .22), (.36, .34), (.2, .4), (.001, .42)], (0, 0, 0), 20)
        p.lathe("Void", [(.62, -.3), (.001, -.2)], (0, 0, 0), 14, inside=False)
        for k in range(10):
            t = 2 * math.pi * k / 10
            p.box("Void", (.07, .12, .03), (.5 * math.cos(t), .5 * math.sin(t), .215), rot=(0, 0, math.degrees(t)))
        p.m = None
p.save(pixels=2048)
