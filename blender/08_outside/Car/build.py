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


def skin(y):
    """The flank at y, from the sill up to the lid: x, z."""
    w, lo, hi = at(y, WIDE), at(y, SILL), at(y, LID)
    return [(w * .88, lo), (w * .97, lo + .14), (w, lo + (hi - lo) * .42), (w * .995, lo + (hi - lo) * .62), (w * .965, hi - .2), (w * .93, hi - .06), (w * .85, hi), (w * .45, hi + .07)]


def flank(y, z):
    """How far out the flank is at this height."""
    return float(np.interp(z, [q[1] for q in skin(y)[:6]], [q[0] for q in skin(y)[:6]]))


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


def letters(text, high, z):
    """Flat black letters on a number plate, the middle of the line at this height."""
    c = bpy.data.curves.new("text", "FONT")
    c.body, c.align_x, c.align_y, c.size, c.offset, c.resolution_u, c.space_character = text, "CENTER", "CENTER", high * 1.35, high * .02, 3, 1.12
    o = bpy.data.objects.new("text", c)
    bpy.context.scene.collection.objects.link(o)
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    me.transform(move(0, -.031, z) @ turn("X", 90))
    while me.uv_layers:                                # text brings a map of its own, which would be taken for the baked one
        me.uv_layers.remove(me.uv_layers[0])
    b = bmesh.new()
    b.from_mesh(me)
    bpy.data.objects.remove(o)
    p._add("Void", b, chamfer=False, face=(0, -1, 0), known=True)


hull = solid(rows)
hull = cut(hull, block(-2.62, 2.62, -2.3, 3.3, 1.25, 5))          # the cabin's hollow
for y in AX:
    for s in (-1, 1):
        circle = [(math.cos(2 * math.pi * i / 28), math.sin(2 * math.pi * i / 28)) for i in range(28)]
        hull = cut(hull, solid([[(x, y + 1.3 * a, R + 1.3 * b) for a, b in circle] for x in (s * 1.9, s * 3.6)]))
p._add("Paint", hull, chamfer=False)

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
    for y0, y1, z, r in ((-2.5, 3.9, lambda y: at(y, LID) - .13, .04), (-3.3, 3.2, lambda y: 2.2, .045)):       # both lie on the metal, between the wheel arches
        ys = np.linspace(y0, y1, 9)
        p.rings("Steel", [[(s * (flank(y, z(y)) + a), y, z(y) + b) for a, b in ((-.03, -r), (.025, -r), (.025, r), (-.03, r))] for y in ys], chamfer=False)
    for y, z0, z1 in ((-2.35, 1.15, 3.3), (.56, 1.05, 3.34), (3.28, 2.3, 3.34)):     # the gaps round the doors
        p.rings("Void", [[(s * (flank(y, z) + a), y + b, z) for a, b in ((-.03, -.022), (.006, -.022), (.006, .022), (-.03, .022))] for z in [z0] + [q[1] for q in skin(y) if z0 < q[1] < z1] + [z1]], chamfer=False)
    for y in (0.05, 2.75):
        p.box("Steel", (.09, .55, .1), (s * (flank(y, 2.85) + .03), y, 2.85))
    p.box("Paint", (.42, .22, .32), (s * 3.12, -2.05, 3.62))                         # wing mirrors
    p.box("Steel", (.34, .03, .25), (s * 3.12, -1.93, 3.62))
    p.box("Paint", (.34, .1, .34), (s * 2.82, -2.05, 3.42))
for y in (-2.98, 4.62):                               # bonnet and boot lid
    over = skin(y)[5:]
    p.rings("Void", [[(x, y + b, z + c) for b, c in ((-.02, -.03), (.02, -.03), (.02, .006), (-.02, .006))] for x, z in [(-x, z) for x, z in over] + over[::-1]], chamfer=False)
p.rings("Steel", [[(a, y, at(y, LID) + .07 + b) for a, b in ((-.035, -.03), (.035, -.03), (.02, .025), (-.02, .025))] for y in (-7.05, -6.6, -6, -5, -4, -3.05)], chamfer=False)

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
    p.m = move(0, -7.87, 1.32) if d < 0 else move(0, 7.44, 1.93) @ turn("Z", 180)
    p.box("Void", (1.78, .05, .7), (0, .03, 0), chamfer=False)
    p.box("Enamel", (1.72, .05, .64), (0, 0, 0), chamfer=False)
    letters("7NH", .44, .04)
    letters("THAILAND", .135, -.235)
    p.m = None
p.box("Void", (5.0, .1, .62), (0, 7.3, 2.62))
p.box("Steel", (5.1, .12, .05), (0, 7.33, 2.95))
p.box("Steel", (5.1, .12, .05), (0, 7.33, 2.29))
p.tube("Iron", [(1.7, 6.2, .85), (1.7, 7.6, .8)], .1, 8)
p.box("Void", (4.3, 12, .24), (0, 0, 1.0))             # what is under it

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
        disc = lambda mat, line, n: p.rings(mat, [[(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)] for r, z in line], 2, (True, True), chamfer=False)
        disc("Steel", [(.64, -.3), (.65, .3), (.68, .34), (.64, .36), (.6, .3), (.57, .16), (.42, .2), (.36, .24)], 32)       # a pressed rim, closed behind
        disc("Steel", [(.34, .2), (.34, .3), (.3, .36), (.18, .41), (.04, .43)], 24)                                          # the chrome cap
        for k in range(10):
            t = 2 * math.pi * k / 10
            p.box("Void", (.075, .11, .03), (.49 * math.cos(t), .49 * math.sin(t), .182), rot=(0, 0, math.degrees(t)), chamfer=False)
        p.m = None
p.save(pixels=2048)
