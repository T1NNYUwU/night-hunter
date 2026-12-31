"""The car they come and leave in: an old four-door saloon, 15 studs long. Seats and a dashboard inside, since one shot looks out through its windscreen.
Parts: Car (all that is baked), Glass, HeadLights, TailLights, Dials (what glows on the dashboard), Wheel1..4 (turning round their axles)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
import kit
from kit import *

p = kit.Piece("Car", tile=3, fine=.55)
AX = (-4.65, 4.55)                                    # the axles; front = -Y
R, TRACK = 1.05, 2.62


def at(y, table):
    return np.interp(y, *zip(*table))


# lower body: half width, sill and shoulder height, height of the lid (bonnet, waist, boot) along the length
WIDE = [(-7.4, 2.66), (-7.1, 2.86), (-6, 2.98), (-3, 3.06), (2, 3.08), (5.5, 3.02), (7, 2.92), (7.35, 2.84)]
SILL = [(-7.4, 1.35), (-7, 1.02), (-6, .9), (6, .9), (7, 1.05), (7.35, 1.35)]
LID = [(-7.4, 2.8), (-7.3, 2.95), (-7.1, 3.0), (-6.6, 3.06), (-3.0, 3.3), (-2.4, 3.34), (3.4, 3.4), (6.4, 3.32), (7.24, 3.27), (7.33, 3.2), (7.35, 3.1)]
rows = []
for y in [-7.4, -7.3, -7.1, -6.6, -6, -5, -4, -3, -2, 0, 2, 3.4, 4.5, 5.5, 6.4, 6.9, 7.24, 7.33, 7.35]:
    w, lo, hi = at(y, WIDE), at(y, SILL), at(y, LID)
    side = [(w * .9, lo), (w * .985, lo + .12), (w, lo + (hi - lo) * .4), (w * .998, lo + (hi - lo) * .68), (w * .975, lo + (hi - lo) * .74), (w * .95, hi - .06), (w * .93, hi), (w * .45, hi + .05)]
    rows.append([(x, y, z) for x, z in side] + [(-x, y, z) for x, z in side[::-1]])


def skin(y):
    """The flank at y, from the sill up to the lid: x, z."""
    w, lo, hi = at(y, WIDE), at(y, SILL), at(y, LID)
    return [(w * .9, lo), (w * .985, lo + .12), (w, lo + (hi - lo) * .4), (w * .998, lo + (hi - lo) * .68), (w * .975, lo + (hi - lo) * .74), (w * .95, hi - .06), (w * .93, hi), (w * .45, hi + .05)]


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
for y, k, z in ((F1 - .26, .97, -.1), (F1 - .2, .985, -.03), (F1 + .1, 1, .03), (-.4, 1, .07), (.9, 1, .08), (2.2, 1, .07), (B1, 1, .03), (B1 + .24, .985, -.03), (B1 + .3, .97, -.1)):       # wider and longer than the pillars that carry it
    w = (tx + .16) * k
    prof = [(w - .02, top - .1), (w + .03, top - .04), (w, top + z + .02), (w * .9, top + z + .08), (w * .5, top + z + .12), (0, top + z + .13)]
    roof.append([(x, y, max(q, top - .1)) for x, q in prof] + [(-x, y, max(q, top - .1)) for x, q in prof[-2::-1]])
p.rings("Paint", roof, chamfer=False)


def bar(a, b, w, d=.16, mat="Paint"):
    """A flat pillar from a to b, w wide along Y."""
    a, b = Vector(a), Vector(b)
    for s in (-1, 1):
        p.rings(mat, [[(s * (q.x + dx), q.y + dy, q.z) for dx, dy in ((-d / 2, -w / 2), (d / 2, -w / 2), (d / 2, w / 2), (-d / 2, w / 2))] for q in (a, b)], chamfer=False)


bar((bx, F0, belt - .1), (tx, F1, top - .04), .2)
bar((bx + .02, .55, belt - .1), (tx + .02, .6, top - .04), .22)
bar((bx, B0 - .35, belt - .1), (tx, B1 - .2, top - .04), .62)
for s in (-1, 1):
    for y0, y1 in ((-2.32, .53), (.6, 3.22)):          # two doors: pressed panels that stand proud of the body, a dark gap round them
        zs = [1.13] + [q[1] for q in skin((y0 + y1) / 2)[2:5]] + [3.27]
        for mat, more, out in (("Void", .035, .008), ("Paint", 0, .05)):
            rows = []
            for z in [zs[0] - more] + zs[1:-1] + [zs[-1] + more]:
                ys = (y0 - more, y0 - more, y0 - more + .035, (y0 + y1) / 2, y1 + more - .035, y1 + more, y1 + more)
                rows.append([(s * (flank(y, z) + d), y, z) for y, d in zip(ys, (-.05, out * .4, out, out, out, out * .4, -.05))])
            p.rings(mat, rows, chamfer=False)
        y = y1 - .5                                    # the handle over its hollow, a keyhole
        p.box("Void", (.03, .62, .2), (s * (flank(y, 2.95) + .045), y, 2.93), chamfer=False)
        p.box("Steel", (.06, .56, .07), (s * (flank(y, 2.98) + .1), y, 2.98))
        p.ball("Steel", (.03, .08, .08), (s * (flank(y, 2.76) + .055), y + .16, 2.76), 8, 4)
    for y in AX:                                       # lips of the wheel arches
        p.m = move(s * 3.0, y, R) @ turn("Z", 90)
        p.hoop("Paint", 1.28, 1.38, -.1, .1, (0, 0), 2, 178, 18)
        p.m = None
    p.tube("Paint", [(s * (tx + .2), y, z) for y, z in ((F1 - .1, top - .03), (-.4, top + .03), (2.2, top + .03), (B1 + .1, top - .03))], .035, 4)      # rain gutter
    for a0, a1, b0, b1 in ((F0 + .14, .43, F1 + .16, .48), (.68, B0 - .68, .72, B1 - .53)):          # rubber round the side windows
        q = [(s * (bx + .05), a0, belt + .02), (s * (bx + .05), a1, belt + .02), (s * (tx + .06), b1, top - .12), (s * (tx + .06), b0, top - .12)]
        for a, b in zip(q, q[1:] + q[:1]):
            p.tube("Rubber", [a, b], .045, 4)
    p.tube("Rubber", [(s * (bx + .05), -1.55, belt + .02), (s * (tx + .06), F1 + .24, top - .12)], .04, 4)    # the little triangular window
    p.box("Paint", (.42, .22, .32), (s * 3.12, -2.05, 3.62))                         # wing mirrors
    p.box("Steel", (.34, .03, .25), (s * 3.12, -1.93, 3.62))
    p.box("Paint", (.34, .1, .3), (s * 2.86, -2.05, 3.42))


def lid(ys, w0, w1):
    """Bonnet or boot lid: a pressed plate lying on the body with a dark gap round it, two folds along it."""
    for mat, more, up in (("Void", .035, .006), ("Paint", 0, .05)):
        rows = []
        for i, y in enumerate(ys):
            end = i in (0, len(ys) - 1)
            w, y = np.interp(y, (ys[0], ys[-1]), (w0, w1)) + more, y + (more if i else -more) * end
            top_at = lambda x: float(np.interp(x, [q[0] for q in skin(y)[:5:-1]], [q[1] for q in skin(y)[:5:-1]]))
            h, c = up * (.8 if end else 1), at(y, WIDE) * .45
            half = [(w, -.06), (w, h * .4), (w - .035, h), (c + .14, h + (.03 if mat == "Paint" and not end else 0)), (c, h)]
            rows.append([(x, y, top_at(x) + d) for x, d in half] + [(-x, y, top_at(x) + d) for x, d in half[::-1]])
        p.rings(mat, rows, chamfer=False)


lid((-7.12, -7.05, -6.6, -6, -5, -4, -3.05, -3), 2.45, 2.62)
lid((4.62, 4.68, 5.5, 6.4, 6.9, 7.14, 7.2), 2.6, 2.5)
p.box("Void", (4.6, .2, .03), (0, -2.86, at(-2.86, LID) + .06), chamfer=False)       # the air intake under the windscreen
glassy = lambda x, t, off=.05: (x, F0 + (F1 - F0) * t - off * .76, belt + (top - belt) * t + off * .65)
for x in (2.0, -.05):                                  # wipers, at rest
    p.ball("Steel", (.13, .13, .1), (x, F0 - .06, belt + .06), 8, 4)
    p.tube("Steel", [(x, F0 - .06, belt + .1), glassy(x - .5, .1, .1), glassy(x - 1.0, .15, .07)], .025, 4)
    p.tube("Rubber", [glassy(x - .12, .07, .035), glassy(x - 1.0, .13, .035), glassy(x - 1.9, .17, .035)], .03, 4)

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
def cushion(w, d, h, at, tilt=0):
    """A padded block with round corners and a round rim."""
    p.m = move(*at) @ turn("X", tilt)
    rows = []
    r = min(d, h) * .38
    for z, k in ((-h / 2, r), (-h / 2 + r * .3, r * .3), (-h / 2 + r, 0), (h / 2 - r, 0), (h / 2 - r * .3, r * .3), (h / 2, r)):
        a, b, c = w / 2 - k, d / 2 - k, min(d, w) * .3 * (1 - k / d)
        rows.append([(sx * (a - c) + c * math.cos(t), sy * (b - c) + c * math.sin(t), z) for sx, sy, t0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)) for t in [math.radians(t0 + 45 * i) for i in range(3)]])
    p.rings("Leather", rows, caps=(True, True), chamfer=False)
    p.m = None


p.box("Rag", (5.2, 5.6, .1), (0, .5, 1.3))
for y, xs, w in ((-.45, (-1.22, 1.22), 1.9), (2.35, (0,), 4.7)):
    for x in xs:
        cushion(w, 1.7, .55, (x, y, 1.72))
        cushion(w, .46, 1.8, (x, y + .85, 2.7), -10)
    for x in (-1.22, 1.22):                            # a headrest for each of the four, on two steel pins
        cushion(1.05, .34, .58, (x, y + 1.04, 3.88), -10)
        for a in (-.25, .25):
            p.box("Steel", (.05, .05, .3), (x + a, y + 1.0, 3.56), rot=(-10, 0, 0), chamfer=False)
# the dashboard: a padded top, a wooden face that leans back, the clocks in front of the driver, vents, radio, glove box
DRIVER = -1.22                                         # (they drive on the left: the wheel is on the right, which is -x here)
p.extrude("Leather", [(-2.8, 3.34), (-2.4, 3.45), (-2.02, 3.43), (-1.94, 3.37), (-1.98, 3.3), (-2.1, 3.27), (-2.8, 3.27)], "x", -2.62, 2.62)
p.extrude("Wood", [(-2.09, 3.3), (-1.93, 2.72), (-2.5, 2.72), (-2.5, 3.3)], "x", -2.6, 2.6)
p.extrude("Leather", [(-1.9, 2.74), (-1.88, 2.67), (-2.1, 2.48), (-2.8, 2.48), (-2.8, 2.74)], "x", -2.62, 2.62)
p.box("Rag", (5.2, .05, 1.2), (0, -2.3, 1.95), chamfer=False)
FACE = move(0, -2.01, 3.01) @ turn("X", -74.6)         # on the wood: x, down, out


def on(mat, w, h, d, x, up, out=0, turned=0):
    """A box on the face of the dashboard, its back at `out`."""
    p.m = FACE @ move(x, -up, out + d / 2) @ turn("Z", turned)
    p.box(mat, (w, h, d), (0, 0, 0), chamfer=False)
    p.m = None


def dial(x, up, r, ticks, needle, out):
    p.m = FACE @ move(x, -up, out)
    p.lathe("Steel", [(r + .028, 0), (r + .028, .035), (r + .004, .04), (r, .005)], (0, 0, 0), 16)
    p.m = None
    p.part("Dials")
    for i in range(ticks):
        t = math.radians(-210 + 240 * i / (ticks - 1))
        big = i % 2 == 0
        on("Glow", max(r * (.24 if big else .14), .036), max(r * .07, .015), .004, x + r * .8 * math.cos(t), up - r * .8 * math.sin(t), out + .004, math.degrees(t))
    t = math.radians(needle)
    on("Glow", r * .66, max(r * .06, .014), .004, x + r * .3 * math.cos(t), up - r * .3 * math.sin(t), out + .012, needle)
    p.part("Car")


on("Void", 1.46, .5, .05, DRIVER, .02)                   # the clocks under their hood
on("Leather", 1.58, .06, .3, DRIVER, .29)
for e in (-1, 1):
    on("Leather", .06, .54, .2, DRIVER + e * .76, .02)
for x, up, r, n, a in ((-.42, 0, .2, 11, -160), (.42, 0, .2, 11, -120), (0, .12, .085, 4, -60), (0, -.12, .085, 4, -110)):
    dial(DRIVER + x, up, r, n, a, .05)
for x, w in ((-2.3, .4), (-.21, .36), (.21, .36), (2.3, .4)):   # vents
    on("Steel", w + .04, .23, .02, x, .14)
    on("Void", w, .19, .025, x, .14)
    for k in (-.055, 0, .055):
        on("Steel", w, .014, .04, x, .14 + k)
on("Steel", .84, .24, .02, 0, -.13)                      # the radio
on("Void", .8, .2, .035, 0, -.13)
for x in (-.32, .32):
    p.m = FACE @ move(x, .13, .03)
    p.lathe("Steel", [(.06, 0), (.055, .07), (.001, .075)], (0, 0, 0), 10)
    p.m = None
for x in (-.16, -.08, 0, .08, .16):
    on("Enamel", .06, .035, .05, x, -.185)
p.part("Dials")
on("Glow", .4, .045, .004, 0, -.1, .036)
p.part("Car")
on("Void", 1.44, .44, .012, -DRIVER + .02, -.02)         # the glove box
on("Wood", 1.4, .4, .035, -DRIVER + .02, -.02)
on("Steel", .2, .05, .06, -DRIVER + .02, .12)
on("Steel", 5.18, .02, .015, 0, -.275)

p.box("Leather", (.62, .5, 1.25), (0, -2.2, 1.95))       # the middle: a console down to the tunnel, the gear lever, the hand brake
p.box("Leather", (.48, 2.3, .5), (0, -.85, 1.6))
p.lathe("Void", [(.17, 0), (.14, .06), (.05, .22)], (0, -1.35, 1.85), 10)
p.tube("Steel", [(0, -1.35, 2.0), (0, -1.3, 2.3), (0, -1.22, 2.52)], .028, 5)
p.ball("Void", (.15, .15, .17), (0, -1.2, 2.58), 8, 5)
p.tube("Void", [(0, -.35, 1.86), (0, -.75, 2.02), (0, -.98, 2.12)], .045, 6)
for s in (-1, 1):                                        # the inside of the doors
    for y0, y1 in ((-1.85, .85), (1.1, 3.2)):
        p.box("Leather", (.06, y1 - y0, 1.75), (s * 2.56, (y0 + y1) / 2, 2.35), chamfer=False)
        p.box("Leather", (.22, (y1 - y0) * .5, .12), (s * 2.45, (y0 + y1) / 2, 2.55))
        p.box("Steel", (.05, .3, .06), (s * 2.51, y0 + .45, 2.95), chamfer=False)

p.m = move(DRIVER, -1.42, 2.95) @ turn("X", 28)          # the steering wheel, its top away from the driver
p.hoop("Void", .52, .6, -.04, .04, (0, 0), 0, 360, 28)
p.box("Void", (1.08, .04, .1), (0, -.02, 0))
p.box("Void", (.1, .04, .5), (0, -.02, -.28))
p.box("Leather", (.3, .09, .24), (0, 0, -.02))
p.m = None
p.tube("Void", [(DRIVER, -1.44, 2.94), (DRIVER, -2.1, 2.62)], .08, 6)
for e in (-1, 1):
    p.tube("Void", [(DRIVER, -1.62, 2.88), (DRIVER + e * .4, -1.6, 2.98)], .02, 4)
p.box("Void", (.8, .06, .2), (0, -1.55, 4.72))          # the mirror over the windscreen
p.box("Steel", (.74, .01, .15), (0, -1.515, 4.72), chamfer=False)

for y0, y1, d in ((F0, F1, -1), (B0, B1, 1)):          # rubber round the windscreen and the rear window
    q = [(-bx + .1, y0 + d * .03, belt + .03), (bx - .1, y0 + d * .03, belt + .03), (tx - .1, y1 + d * .03, top - .08), (-tx + .1, y1 + d * .03, top - .08)]
    for a, b in zip(q, q[1:] + q[:1]):
        p.tube("Rubber", [a, b], .05, 4)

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
        disc = lambda mat, line, n, caps=(True, True): p.rings(mat, [[(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), z) for k in range(n)] for r, z in line], 2, caps, chamfer=False)
        disc("Rubber", [(.7, -.34), (.95, -.35), (R, -.22), (R, .22), (.95, .35), (.67, .33), (.65, .2)], 28, (True, False))
        disc("Steel", [(.64, -.3), (.65, .3), (.68, .34), (.64, .36), (.6, .3), (.57, .16), (.42, .2), (.36, .24)], 26)       # a pressed rim, closed behind
        disc("Steel", [(.34, .2), (.34, .3), (.3, .36), (.18, .41), (.04, .43)], 16)                                          # the chrome cap
        for k in range(10):
            t = 2 * math.pi * k / 10
            p.box("Void", (.075, .11, .03), (.49 * math.cos(t), .49 * math.sin(t), .182), rot=(0, 0, math.degrees(t)), chamfer=False)
        p.m = None
p.save(pixels=2048)
