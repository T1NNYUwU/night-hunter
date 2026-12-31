"""What the pedlar wears. He is a Roblox R15 character (server: Merchant); every part here has the name of the limb it
goes on and turns round that limb's middle, at a player's size. The head and the hands stay his own. Front -y, his
right hand at -x. The parts are laid out apart, so that none shades another in the picture.
UpperTorso is all that never moves: a very fat man's coat, shirt, neckcloth and trousers as he sits, the middle of his
chest at the origin. It is cloth: cut thin, hung on a body and left to fall by Blender's cloth solver."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from clay import Clay, spline
from kit import *

p = Piece("PedlarWear", tile=1.4)
HEAD, R = 4.0, .601                                     # where the middle of his head is laid out; its radius
rng = random.Random(3)


def on(x, z, out=0.):
    """A point on the face, x measured round it."""
    a = x / R
    return ((R + out) * math.sin(a), -(R + out) * math.cos(a), HEAD + z)


def patch(mat, P, out=.004, thick=.014):
    """A flat shape lying on the round of the face."""
    p.rings(mat, [[on(x, z, o) for x, z in P] for o in (out - .02, out + thick)], 1, (False, True), chamfer=False)


# ---- cloth
def even(b, times=14):
    """Straightens the edges the scissors left, and the cloth beside them."""
    rim = [v for v in b.verts if v.is_boundary and sum(e.is_boundary for e in v.link_edges) == 2]
    near = set(rim)
    for _ in range(3):
        near |= {e.other_vert(v) for v in near for e in v.link_edges}
    near = [v for v in near if not v.is_boundary]
    for _ in range(times):
        to = [(v, sum((e.other_vert(v).co for e in v.link_edges if e.is_boundary), Vector()) / 2) for v in rim]
        to += [(v, sum((e.other_vert(v).co for e in v.link_edges), Vector()) / len(v.link_edges)) for v in near]
        for v, at in to:
            v.co = v.co.lerp(at, .5)


def solid(c, cut=lambda q: False):
    """A body from clay.py as an object; cut leaves out the faces round points for which it is true."""
    P, T, Q = c.skin()
    F = [f[::-1] for f in T.tolist() + Q.tolist()]
    me = bpy.data.meshes.new("form")
    me.from_pydata(P.tolist(), [], [f for f in F if not any(cut(P[i]) for i in f)])
    o = bpy.data.objects.new("form", me)
    bpy.context.scene.collection.objects.link(o)
    b = bmesh.new()
    b.from_mesh(me)
    if b.calc_volume(signed=True) < 0:
        bmesh.ops.reverse_faces(b, faces=b.faces)
    bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context="VERTS")
    even(b)
    b.to_mesh(me)
    b.free()
    return o


def stand(*obs):
    for o in obs:
        if not o.modifiers.get("Hit"):
            o.modifiers.new("Hit", "COLLISION")
        o.collision.thickness_outer, o.collision.cloth_friction, o.collision.damping = .012, 25, .8


def fall(o, pin, frames=36, more=.06, stiff=1., calm=3, cut=None):
    """Lets the cloth fall. pin(q) is true where it is held; more = how much wider it is cut than the form under it."""
    g = o.vertex_groups.new(name="pin")
    g.add([v.index for v in o.data.vertices if pin(v.co)], 1, "REPLACE")
    m = o.modifiers.new("Cloth", "CLOTH")
    q, h = m.settings, m.collision_settings
    q.vertex_group_mass, q.shrink_min, q.quality, q.mass, q.air_damping = "pin", -more, 6, .25, 2
    q.tension_stiffness = q.compression_stiffness = 25 * stiff
    q.shear_stiffness, q.bending_stiffness = 8 * stiff, .8 * stiff
    q.tension_damping = q.compression_damping = q.shear_damping = 12
    if cut:                                             # its shape as the tailor cut it: longer than what it covers
        o.shape_key_add(name="Basis")
        k = o.shape_key_add(name="Cut")
        for a, v in zip(k.data, o.data.vertices):
            a.co = cut(v.co)
        q.rest_shape_key = k
    h.distance_min, h.collision_quality, h.use_self_collision, h.self_distance_min = .012, 3, True, .012
    m.point_cache.frame_start, m.point_cache.frame_end = 1, frames
    s = bpy.context.scene
    for f in range(1, frames + 1):
        s.frame_set(f)
    k = o.modifiers.new("Calm", "SMOOTH")               # only the broad folds stay
    k.factor, k.iterations = .5, calm
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    o.modifiers.clear()
    o.vertex_groups.clear()
    o.data = me
    b = bmesh.new()
    b.from_mesh(me)
    even(b, 8)
    b.to_mesh(me)
    b.free()
    return o


def sew(mat, o, thick=0.):
    """Into the piece, as fine as it fell; thick: its edge is turned in that far."""
    if thick:
        t = o.modifiers.new("Thick", "SOLIDIFY")
        t.thickness, t.offset, t.use_rim_only = thick, -1, True
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    b = bmesh.new()
    b.from_mesh(me)
    print("SCULPT sewn", mat, len(b.faces))
    p._add(mat, b, 2, chamfer=False, known=True)
    o.modifiers.clear()


def sheet_of(rows, mat, pin, up=0, **how):
    """A cloth cut flat: rows of points, fallen; its pattern runs with it. up: its face looks up, not outwards."""
    n = len(rows[0])
    me = bpy.data.meshes.new("sheet")
    me.from_pydata([tuple(v) for r in rows for v in r], [], [(i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j) for i in range(len(rows) - 1) for j in range(n - 1)])
    o = bpy.data.objects.new("sheet", me)
    bpy.context.scene.collection.objects.link(o)
    if sum(f.normal.z if up else f.normal.dot(f.center - Vector((0, 0, f.center.z))) for f in me.polygons) < 0:
        me.flip_normals()
    long = [sum((Vector(b) - Vector(a)).length for a, b in zip(line, line[1:])) / p.tile for line in ([r[n // 2] for r in rows], rows[len(rows) // 2])]
    cloth = [(i / (len(rows) - 1) * long[0], j / (n - 1) * long[1]) for i in range(len(rows)) for j in range(n)]
    if long[0] < long[1] * 3 and not up:               # hanging: its bands lie across
        cloth = [(v, u) for u, v in cloth]
    fall(o, pin, **how)
    for back in (0, 1):
        b = bmesh.new()
        b.from_mesh(o.data)
        if back:
            for v, m in [(v, v.normal.copy()) for v in b.verts]:
                v.co -= m * .016
            bmesh.ops.reverse_faces(b, faces=b.faces)
        b.verts.index_update()
        p._add(mat, b, whole=cloth, chamfer=False, known=True)
    return o


def touch(o, x, z, out=0., y=-4):
    """The point of the cloth that is seen from the front at x, z."""
    ok, at, n, _ = o.ray_cast((x, y, z), (0, 1, 0))
    return at + n * out if ok else Vector((x, 0, z))


def strip(mat, line, half, out=(.004, .024)):
    """A narrow band lying on a cloth: line of (point, side, normal), evened out."""
    for _ in range(4):
        line = [line[0]] + [((a[0] + 2 * b[0] + c[0]) / 4, b[1], b[2]) for a, b, c in zip(line, line[1:], line[2:])] + [line[-1]]
    p.rings(mat, [[q - s * half + n * out[0], q - s * half + n * out[1], q + s * half + n * out[1], q + s * half + n * out[0]] for q, s, n in line], None, chamfer=False)


p.part("Head", (0, 0, HEAD))
# eyes half shut, looking sly
for s in (-1, 1):
    lid = .115 if s < 0 else .1
    patch("Void", [(s * .2 + .062 * math.cos(t), .13 + max(-.115, min(lid - .03, .11 * math.sin(t)))) for t in [2 * math.pi * i / 24 for i in range(24)]])
    patch("Hair", [(s * .2 + x, .13 + z) for x, z in ((-.1, lid - .045), (.1, lid - .045), (.085, lid - .015), (-.085, lid - .015))], .012, .012)
    patch("Enamel", [(s * .2 - .022 + .015 * math.cos(t), .145 + .015 * math.sin(t)) for t in [2 * math.pi * i / 10 for i in range(10)]], .014, .006)
# clean-shaven; a smile that goes up on one side, a fold at each end of it
p.tube("Void", [on(-.17, -.105, -.003), on(-.09, -.137, .0), on(.02, -.145, .0), on(.12, -.12, .0), on(.2, -.065, -.003)], .011, 5)
for x, z, h in ((-.19, -.1, .03), (.225, -.055, .045)):
    s = 1 if x > 0 else -1
    p.tube("Tweed", [on(x - s * .012, z + h, -.004), on(x + s * .006, z, -.002), on(x - s * .008, z - h, -.004)], .006, 4)
# hair cropped short, combed forward from the crown: one smooth cap with low waves in it, the strands in its picture
def low(a):
    """Where it ends (height on the head): a round hairline, corners at the temples, short before the ear, the nape behind."""
    away = abs((a + math.pi) % (2 * math.pi) - math.pi)
    return float(np.interp(away, *HAIRLINE)) + .008 * math.sin(11 * a) + .006 * math.sin(23 * a + 1)
line = spline([(0, .455, 0), (.35, .45, 0), (.66, .4, 0), (.86, .24, 0), (1.0, .08, 0), (1.2, -.02, 0), (1.5, -.01, 0), (1.72, .03, 0), (2.0, -.2, 0), (2.5, -.27, 0), (math.pi, -.28, 0)], 4)
HAIRLINE = [q[0] for q in line], [q[1] for q in line]
EDGE, SIDE, DOME = .875, .3, .52                        # from the crown to where the sides begin; how high that is; how high the dome over it
def scalp(a, far, out=0.):
    """a round the head from the front, far from the crown over the dome and down; out: how far off the skin."""
    if far < EDGE:
        f = far / EDGE * math.pi / 2
        r, z = (.612 + out) * math.sin(f), SIDE + (DOME + out) * math.cos(f)
    else:
        r, z = .612 + out, SIDE - (far - EDGE)
    back = .16 * max(0, 1 - far / EDGE) ** 1.2          # the crown lies towards the back
    return Vector((r * math.sin(a), -r * math.cos(a) + back, HEAD + z))
def ends(a):
    z = low(a) - SIDE
    return EDGE * math.acos(z / DOME) / (math.pi / 2) if z > 0 else EDGE - z
AROUND, DOWN = 64, 12
b = bmesh.new()
grid, cloth = [], []
for i in range(AROUND + 1):
    a = 2 * math.pi * i / AROUND + math.pi
    grid.append([b.verts.new(scalp(a, ends(a) * k / (DOWN - 1) - .015 * (k > 0), 0 if k < DOWN - 1 else -.02)) for k in range(DOWN)])
    cloth += [(i / AROUND * 3, ends(a) * k / (DOWN - 1) * .8) for k in range(DOWN)]
for x, y in zip(grid, grid[1:]):
    for k in range(DOWN - 1):
        b.faces.new((x[k], x[k + 1], y[k + 1], y[k]))
b.normal_update()
b.verts.index_update()
if sum(f.normal.dot(f.calc_center_median() - Vector((0, 0, HEAD))) for f in b.faces) < 0:
    bmesh.ops.reverse_faces(b, faces=b.faces)
p._add("GreyHair", b, whole=cloth, chamfer=False, known=True)
# the rim of an eyeglass, on a chain
eye = on(.2, .125, .05)
ringed = [(eye[0] + .15 * math.cos(t) * .95, eye[1] + .05 * math.cos(t) * .95, eye[2] + .155 * math.sin(t)) for t in [2 * math.pi * i / 28 for i in range(29)]]
p.tube("Brass", ringed, .017, 6, caps=(False, False))
p.tube("Brass", [ringed[0], on(.42, .1, .06), on(.45, -.08, .04), on(.44, -.3, .05), on(.42, -.5, .14)], .008, 3)
p.part("HeadGlass", (0, 0, HEAD))
o = [(q[0], q[1] + .004, q[2]) for q in ringed[:-1]]
p.sheet("Glass", o, (0, -1, 0), [(0, 0)] * len(o))

# the hair itself, hair by hair in three shades: blades of three triangles, too many and too small for a picture
strands = [bmesh.new() for _ in range(3)]
def hair(root, mid, tip, wide, shade):
    b = strands[shade]
    out = (mid - Vector((0, 0, HEAD + .1))).normalized()
    side = (tip - root).cross(out).normalized() * wide / 2
    v = [b.verts.new(q) for q in (root - side, root + side, mid + side * .9, mid - side * .9, tip)]
    for f in ((v[0], v[1], v[2], v[3]), (v[3], v[2], v[4])):
        f = b.faces.new(f)
        f.normal_update()
        if f.normal.dot(out) < 0:
            f.normal_flip()
n = 0
while n < 2900:
    a, far = rng.uniform(-math.pi, math.pi), rng.uniform(.01, 1.5)
    long = rng.uniform(.1, .17)
    if far > ends(a) - .05 or rng.random() > min(1, far / EDGE + .05):       # as many to every bit of skin
        continue
    n += 1
    to = min(far + long, ends(a) + rng.uniform(-.02, .035))
    front = max(0, math.cos(a))
    lean = -math.sin(a) * .1 * min(1, far) + rng.gauss(0, .05)               # forward at the sides, never quite even
    up = rng.uniform(.01, .03) + .02 * front * (far > .4)
    hair(scalp(a, far, .0), scalp(a + lean * .5, (far + to) / 2, up * .8), scalp(a + lean, to, up), rng.uniform(.012, .02), rng.choice((0, 0, 1, 2)))
for s in (-1, 1):                                       # brows: short, thin, drawn down towards the nose
    for i in range(48):
        t = (i + rng.random()) / 48
        x = .075 + .22 * t
        z = .225 + .055 * math.sin(math.pi * min(1, t * .8 + .1)) + (.02 if s < 0 else 0) * t + rng.uniform(-.017, .017) * (1 - .6 * t)
        long = rng.uniform(.045, .075)
        rise = .05 * (1 - 1.7 * t)
        hair(Vector(on(s * x, z, .001)), Vector(on(s * (x + long * .5), z + rise * .7, .012)), Vector(on(s * (x + long), z + rise, .012)), .0075, 1)
for i, b in enumerate(strands):
    p.part(f"HeadHair{i + 1}", (0, 0, HEAD))
    p._add(f"Hair{i + 1}", b, chamfer=False, known=True)

p.part("UpperTorso")
# the man under the clothes: only to hang them on
CLOTH = .105                                            # how fine the cloths are
def flesh(more, legs=True, step=CLOTH):
    c = Clay((-1.75, -2.1, -3.0), (1.75, 1.05, 1.2), step)
    for at, size in (((0, .02, .2), (2.2, 1.45, 1.5)), ((0, -.42, -.4), (2.8, 2.1, 1.75))):
        c.ball(at, [q + 2 * more for q in size], k=.3)
    c.both = True
    c.limb([(.4, .05, .5), (.95, .03, .4)], [.38 + more, .38 + more], k=.25)
    if legs:
        c.limb([(.5, .1, -1.15), (.8, -.7, -1.13), (1.0, -1.35, -1.1)], [.5 + more, .5 + more, .42 + more], k=.12)
        c.limb([(1.0, -1.38, -1.12), (1.02, -1.42, -1.8), (1.02, -1.4, -2.5)], [.42 + more, .38 + more, .3 + more], k=.1)
    c.both = False
    return c


man = solid(flesh(0, step=.05))
stand(man)
# trousers, wide, gathered under the belt and over the boots
def leg_only(q):
    return q[2] > -.6 or q[2] < -2.42
trousers = fall(solid(flesh(.05), leg_only), lambda q: q.z > -.68 or q.z < -2.36, more=.02, cut=lambda q: Vector((q.x, q.y * 1.06, q.z - max(0, -1.2 - q.z) * .22)))
sew("Tweed", trousers)
# shirt, full, tucked in
shirt = fall(solid(flesh(.03, False), lambda q: q[2] > .84 or q[2] < -.8 or q[1] > -.2), lambda q: q.z > .5 or q.z < -.74 or q.y > -.3 or (abs(q.x) < .03 and min(abs(q.z - k) for k in (-.12, -.32, -.52)) < .04), more=.04)
sew("Shirt", shirt)
stand(shirt, trousers)
line = [(touch(shirt, .0, z), Vector((1, 0, 0)), Vector((0, -1, 0))) for z in [-.12 - .06 * i for i in range(11)]]
strip("Shirt", line, .06)
for z in (-.12, -.32, -.52):
    q = touch(shirt, 0, z, .026)
    p.m = move(*q) @ turn("X", 90)
    p.lathe("Enamel", [(.034, -.005), (.036, .008), (.026, .014), (.02, .009), (.001, .009)], (0, 0, 0), 10)
    p.m = None
# belt
waist = solid(flesh(.07, False))
belt = [(touch(waist, x, -.68), Vector((0, 0, 1)), Vector((x * .5, -1, 0)).normalized()) for x in [-1.2 + .1 * i for i in range(25)]]
strip("Leather", belt, .07, (.0, .05))
q = touch(waist, 0, -.68, .06)
for x, z, a, b in ((0, .09, .23, .024), (0, -.09, .23, .024), (.105, 0, .024, .2), (-.105, 0, .024, .2), (.03, 0, .15, .016)):
    p.box("Brass", (a, .026, b), (q.x + x, q.y, q.z + z))

# the coat: one cloth, buttoned over the chest, falling open over the belly
def coat_form():
    c = flesh(.075, False)
    c.ball((0, -.24, -.95), (3.05, 2.7, 1.7), k=.35)
    return c
def opening(z):
    return .02 + (z - .45) * 1.25 if z > .45 else -1 if z > -.08 else (-.08 - z) * .72
def cut_coat(q):
    x, y, z = q
    return z < -1.42 or (z > .72 and x * x + (y - .05) ** 2 < .36) or (abs(x) > 1.28 and z > -.12) or (y < -.1 and abs(x) < opening(z))
BUTTONS = (.34, .15, -.04)
coat = fall(solid(coat_form(), cut_coat), lambda q: q.z > .8 or (abs(q.x) > 1.18 and q.z > -.05) or (q.y < 0 and abs(q.x) < .06 and min(abs(q.z - k) for k in BUTTONS) < .045), frames=40, more=.05, stiff=2.5)
sew("Wool", coat, .03)
stand(coat)
line = [(touch(coat, .07, z), Vector((1, 0, 0)), Vector((0, -.95, .3))) for z in [.46 - .055 * i for i in range(11)]]
strip("Wool", line, .085, (.0, .026))
for z in BUTTONS:                                       # four holes and thread
    q = touch(coat, .07, z, .034)
    p.m = move(*q) @ turn("X", 72)
    p.lathe("Dead", [(.066, -.012), (.07, .006), (.062, .018), (.048, .012), (.001, .01)], (0, 0, 0), 16)
    for a, b in ((-.016, -.016), (.016, -.016), (.016, .016), (-.016, .016)):
        p.box("Void", (.013, .013, .008), (a, b, .011), chamfer=False)
    p.m = None
for s in (-1, 1):                                       # pocket flaps
    line = [(touch(coat, s * (.72 + .05 * i), -.2 - .012 * i), Vector((0, 0, 1)), Vector((s * .35, -1, .1)).normalized()) for i in range(8)]
    strip("Wool", line, .035, (-.01, .02))
# collar and lapels: a strip held at the neck, falling over on the coat
edge = spline([(0, .6, .86), (.36, .54, .88), (.6, .3, .88), (.64, -.05, .86), (.5, -.42, .8), (.3, -.72, .66), (.09, -.93, .47)], 5)
wide = np.interp(np.linspace(0, 1, len(edge)), [0, .35, .7, .88, 1], [.36, .42, .5, .42, .05])
rows = []
full = [(-q[0], q[1], q[2], w) for q, w in zip(edge[::-1], wide[::-1])][:-1] + [(q[0], q[1], q[2], w) for q, w in zip(edge, wide)]
for x, y, z, w in full:
    away = Vector((x, y - .1, 0)).normalized()
    rows.append([Vector((x, y, z + .02)) + away * w * j / 8 + Vector((0, 0, .1 * math.sin(math.pi * j / 8) + .06 * (j > 0))) for j in range(9)])
held = [Vector(r[0]) for r in rows]
collar = sheet_of(rows, "Wool", lambda q: min((q - h).length for h in held) < .07, up=1, frames=30, more=0, stiff=4)

# silk neckcloth: a turn of cloth cut far too wide, so that it crumples, and its two ends hanging from a ring
stand(collar)
c = Clay((-1, -1, .2), (1, 1, 1.6), .05)
c.limb([(0, 0, .5), (0, 0, 1.3)], .57, k=0)
neck = solid(c)
stand(neck)
rows = [[((.66 + .04 * math.sin(math.pi * j / 8)) * math.sin(t), -(.66 + .04 * math.sin(math.pi * j / 8)) * math.cos(t), 1.06 - .4 * j / 8 - .04 * math.cos(t) * (j / 8)) for j in range(9)] for t in [math.pi + 2 * math.pi * i / 48 for i in range(49)]]
wrap = sheet_of(rows, "Silk", lambda q: q.z > 1.05 or (q.y > .6 and q.z < .67) or (q.y < -.6 and q.z < .64), frames=30, more=.1, stiff=.8)
stand(wrap)
for wide, top, end, off, turn_ in ((.28, .72, .22, .1, -.1), (.25, .74, .32, .17, .1)):
    rows = []
    for i in range(15):
        u = i / 14
        r = []
        for j in range(29):
            v = j / 28 * 2 - 1
            w = .1 + (wide - .1) * min(1, u * 2.2) ** .7
            z = top + (end - top) * u
            r.append((v * w + turn_ * u, min(touch(coat, v * w + turn_ * u, min(z, .44), 0).y, -.86) - off - .035 * math.cos(v * math.pi * 3), z - .05 * abs(v)))
        rows.append(r)
    fallen = sheet_of(rows, "Silk", lambda q: q.z > top - .06, frames=24, more=0, stiff=.8)
    stand(fallen)
p.tube("Brass", [(.115 * math.cos(a), -.9 + .06 * math.sin(a), .72 - .01 * math.cos(a)) for a in [2 * math.pi * i / 18 for i in range(19)]], .034, 6, caps=(False, False))
# boots
for s in (-1, 1):
    x = s * 1.02
    p.lathe("Leather", [(.31, -2.3), (.335, -2.34), (.32, -2.42), (.27, -2.6), (.25, -2.68)], (x, -1.4, 0), 18)
    p.rings("Leather", [[(x + w * math.cos(a), y - l * math.sin(a), z) for a in [2 * math.pi * i / 20 for i in range(20)]] for z, w, l, y in ((-2.8, .24, .5, -1.62), (-2.74, .25, .51, -1.62), (-2.72, .23, .48, -1.61), (-2.66, .225, .44, -1.58), (-2.58, .2, .27, -1.46), (-2.5, .21, .22, -1.4))], 2, (True, False), chamfer=False)

# sleeves, cut long so that they crease; the coat's cuff turned back, the shirt's under it. The hands are his own.
for s, side in ((-1, "Right"), (1, "Left")):
    for name, x, z, joints, size, ends in (("UpperArm", 3.4, .169, [(-s * .42, .32), (-s * .12, .3), (0, .0), (0, -.36)], [.34, .4, .41, .38], (.5, -.42)),
                                           ("LowerArm", 3.4, -2.2, [(0, .36), (0, .05), (0, -.42)], [.38, .39, .345], (.42, -.36))):
        x *= s
        p.part(side + name, (x, 0, z))
        def arm(more):
            c = Clay((x - .95, -.65, z - 1), (x + .95, .65, z + 1), .08)
            c.limb([(x + a, 0, z + b) for a, b in joints], [r + more for r in size], k=.05)
            return c
        core = solid(arm(0))
        stand(core)
        low = z + ends[1]
        if name == "UpperArm":
            cut = lambda q: q[2] < low or s * (x - q[0]) > .5
            pin = lambda q: q.z < low + .05 or s * (x - q.x) > .42
        else:
            cut = lambda q: q[2] < low or q[2] > z + .62
            pin = lambda q: q.z < low + .05 or q.z > z + .55
        sleeve = fall(solid(arm(.035), cut), pin, frames=30, more=.03, cut=lambda q: Vector((q.x, q.y, q.z - max(0, z + .1 - q.z) * .35)))
        sew("Wool", sleeve)
        for o in (core, sleeve):
            bpy.data.objects.remove(o)
        if name == "LowerArm":
            p.lathe("Wool", [(.36, -.47), (.43, -.475), (.445, -.46), (.45, -.2), (.435, -.185), (.38, -.19)], (x, 0, z), 26)
            p.lathe("Shirt", [(.37, -.42), (.385, -.55), (.375, -.565), (.33, -.565)], (x, 0, z), 26)
            for j in (0, 1):
                p.m = move(x + s * .2, -.405, z - .28 - j * .1) @ turn("Z", s * 26) @ turn("X", 90)
                p.lathe("Dead", [(.036, -.01), (.038, .012), (.028, .02), (.001, .014)], (0, 0, 0), 10)
                p.m = None
for o in list(bpy.context.scene.objects):
    bpy.data.objects.remove(o)
bpy.context.scene.frame_set(1)
p.save(floor=False, pixels=2048 if os.environ.get("FINE") else 1024)
