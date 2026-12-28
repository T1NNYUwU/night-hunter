"""Victorian rocking horse: flying gallop on bow rockers, with saddle, bridle, stirrups and a handle for the child.

Head and neck: Poly Haven horse_head (CC0), melted into a body sculpted here. Built looking to -Y, turned to -X at the end.
"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *
from clay import Clay
import openvdb

LO, HI, VOX = (-.62, -1.7, .4), (.62, 1.75, 3.45), .014
SCALE, SHIFT = 4.6, Vector((0, -.49, 1.35))              # where the sculpted head goes
SIDEWAYS = turn("Z", -90)

p = Piece("rockingHorse", tile=2)
bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, "..", "polyhaven", "horse_head", "horse_head.gltf"))
o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
b = bmesh.new()
b.from_mesh(o.data)
b.transform(o.matrix_world)
bmesh.ops.remove_doubles(b, verts=b.verts, dist=1e-5)
todo = set(b.verts)
while todo:                                              # the plinth goes
    group, stack = set(), [todo.pop()]
    while stack:
        v = stack.pop()
        group.add(v)
        for e in v.link_edges:
            w = e.other_vert(v)
            if w in todo:
                todo.discard(w)
                stack.append(w)
    if max(v.co.z for v in group) < .1:
        bmesh.ops.delete(b, geom=list(group), context="VERTS")
holes = [e for e in b.edges if e.is_boundary]
if holes:
    bmesh.ops.holes_fill(b, edges=holes)
bmesh.ops.triangulate(b, faces=b.faces)
b.verts.index_update()
P = np.array([v.co * SCALE + SHIFT for v in b.verts], np.float32)
T = np.array([[v.index for v in f.verts] for f in b.faces], np.uint32)
b.free()
bpy.data.objects.remove(o)

c = Clay(LO, HI, VOX)
g = openvdb.FloatGrid.createLevelSetFromPolygons(((P - c.lo) / VOX).astype(np.float32), triangles=T, halfWidth=12)
a = np.empty(c.d.shape, np.float32)
g.copyToArray(a)
head = a * VOX
print("HEAD holes", len(holes), "inside", float((head < 0).mean()))

# barrel, chest and rump
c.limb([(0, -.5, 1.72), (0, -.1, 1.75), (0, .35, 1.74), (0, .75, 1.79)], [.36, .385, .38, .37], k=.1)
c.ball((0, -.6, 1.72), (.7, .66, .72), k=.12)
c.ball((0, .78, 1.8), (.76, .66, .72), k=.12)
c.limb([(0, -.62, 1.85), (0, -.3, 2.0), (0, .05, 2.0)], [.33, .27, .16], k=.15)  # shoulders up into the neck
c._join(tuple(slice(None) for _ in range(3)), head, .2, False)
for f in (-1, 1):
    # fore legs reach forward, hind legs push back; both end on the crossbars
    c.limb([(f * .2, -.55, 1.62), (f * .25, -.78, 1.42), (f * .27, -1.1, 1.1), (f * .275, -1.3, .84), (f * .28, -1.42, .7)], [.2, .145, .085, .058, .066], k=.08)
    c.ball((f * .27, -1.1, 1.1), (.17, .17, .19), k=.04)                    # knee
    c.ball((f * .278, -1.34, .8), (.14, .14, .14), k=.03)                   # fetlock
    c.limb([(f * .19, .78, 1.75), (f * .25, .84, 1.42), (f * .27, 1.14, 1.12), (f * .275, 1.28, .85), (f * .28, 1.42, .7)], [.29, .19, .085, .06, .066], k=.08)
    c.limb([(f * .27, 1.1, 1.2), (f * .27, 1.2, 1.12)], [.06, .055], k=.05)  # point of the hock
    c.ball((f * .278, 1.33, .79), (.14, .14, .14), k=.03)
body = c.d.copy()
X, Y, Z = np.meshgrid(*[c.lo[i] + VOX * np.arange(c.d.shape[i]) for i in range(3)], indexing="ij", sparse=True)


def skin(mat, d, faces, split=None):
    """Volume d as a mesh of this many triangles. split = (other material, test(point))."""
    c.d = d.astype(np.float32)
    old, p.bm = p.bm, {}
    p.m = None
    p.clay(mat, c, faces)
    b, p.bm = p.bm[mat], old
    for m, want in ((mat, False), (split[0], True)) if split else ((mat, None),):
        q = b.copy()
        if split:
            bmesh.ops.delete(q, geom=[f for f in q.faces if split[1](f.calc_center_median()) != want], context="FACES")
        bmesh.ops.transform(q, matrix=SIDEWAYS, verts=q.verts)
        me = bpy.data.meshes.new("part")
        q.to_mesh(me)
        q.free()
        p.bm.setdefault(m, bmesh.new()).from_mesh(me)
    b.free()


def shell(mat, thick, where, faces):
    """A layer lying on the horse where the volume `where` is below 0: leather, cloth."""
    skin(mat, np.maximum(np.maximum(body - thick, -(body + .02)), where), faces)


def slab(at, normal, half):
    n = Vector(normal).normalized()
    return np.abs((X - at[0]) * n.x + (Y - at[1]) * n.y + (Z - at[2]) * n.z) - half


def own(q):                                              # a point of the head as it was sculpted
    return (q - SHIFT) / SCALE


def mane(q):
    h = own(q)
    if h.z > .37 and -.1 < h.y < -.03 and abs(h.x) < .017:                 # forelock
        return True
    if h.z < .17 or h.y < -.06 or q.y > .12:
        return False
    crest = np.interp(h.z, [.17, .22, .28, .33, .37, .42], [.075, .066, .046, .01, -.026, -.045])
    return h.y > crest


skin("Enamel", body, 4300, ("Hair", mane))

# saddle: cloth, then the leather seat with a raised front and back, girth, bridle
shell("Cloth", .022, np.maximum(np.maximum(np.abs(Y - .3) - .41, 1.52 - Z), Z - 2.2), 420)
seat = Clay(LO, HI, VOX)
seat.d = np.maximum(np.maximum(body - .055, -(body + .02)), (np.sqrt(((Y - .28) / .36) ** 2 + ((Z - 2.13) / .5) ** 2) - 1) * .3).astype(np.float32)
seat.limb([(-.17, .0, 2.12), (0, -.03, 2.24), (.17, .0, 2.12)], [.05, .06, .05], k=.08)
seat.limb([(-.21, .56, 2.13), (0, .6, 2.25), (.21, .56, 2.13)], [.05, .065, .05], k=.08)
skin("Leather", seat.d, 700)
shell("Leather", .03, np.maximum(slab((0, .18, 0), (0, 1, 0), .05), Z - 1.75), 160)
nose, poll = Vector((0, -.165, .318)) * SCALE + SHIFT, Vector((0, -.07, .36)) * SCALE + SHIFT
along = poll - nose
front = np.where(Y < -.62, -1., 1.) + np.where(Z > 2.35, -1., 1.) + 1     # only on the head
shell("Leather", .016, np.maximum(slab(nose + along * .12, along, .028), front), 200)
shell("Leather", .016, np.maximum(slab(poll + along * .1, along + Vector((0, .25, -.1)), .028), front), 260)

p.m = SIDEWAYS
for f in (-1, 1):
    p.ball("Brass", (.05, .1, .1), (f * .21, nose.y + along.y * .12, nose.z + along.z * .12 - .1), 6, 4)
    p.tube("Leather", [(f * .21, nose.y + along.y * .12, nose.z - .06), (f * .3, -.95, 2.42), (f * .33, -.62, 2.36), (f * .2, -.2, 2.24), (0, -.02, 2.27)], .018, 3)
    # stirrup
    p.box("Leather", (.03, .06, .62), (f * .425, .2, 1.72), (0, f * 2, 0))
    p.tube("Brass", [(f * .44 + .13 * math.sin(t) * 0, .2 + .12 * math.sin(t), 1.31 + .13 * math.cos(t)) for t in [math.radians(q) for q in range(-130, 131, 26)]], .017, 3)
    p.box("Brass", (.12, .2, .03), (f * .44, .2, 1.23))
    # hooves on the bars
    for s in (-1, 1):
        p.rings("Iron", [[(f * .28 + x * r, s * (1.42 + .1 * k) + y * r * 1.1, z) for x, y in ring(1, 6)] for z, r, k in ((.72, .078, 0), (.6, .1, .5), (.53, .112, .8))], 2)
    # bow rockers
    R, arc = 2.9, range(-44, 45, 4)
    p.rings("Wood", [[(f * .46 + dx, (R - .1 + dz) * math.sin(math.radians(t)), R - (R - .1 + dz) * math.cos(math.radians(t)))
                      for dx, dz in ((-.06, -.1), (.06, -.1), (.06, .1), (-.06, .1))] for t in arc], 1)
p.tube("Wood", [(-.42, -.5, 2.62), (.42, -.5, 2.62)], .042, 6)                # the handle, through the neck
for f in (-1, 1):
    p.ball("Wood", (.12, .12, .12), (f * .43, -.5, 2.62), 7, 5)
for s in (-1, 1):
    p.box("Wood", (.84, .34, .08), (0, s * 1.5, .53), (s * 32, 0, 0))
p.box("Wood", (1.06, .22, .08), (0, 0, .24))

# tail
c = Clay(LO, HI, VOX)
rng = random.Random(4)
for i in range(9):
    x, y = rng.uniform(-.07, .07), rng.uniform(-.05, .05)
    c.limb([(0, 1.03, 2.0), (x * .5, 1.24 + y * .5, 2.03), (x, 1.42 + y, 1.82), (x * 1.5, 1.44 + y * 1.6, 1.5), (x * 1.1, 1.36 + y * 2 + .04, 1.2 + rng.uniform(-.1, .08))], [.055, .06, .055, .045, .008], k=.015)
skin("Hair", c.d, 600)
p.save()
