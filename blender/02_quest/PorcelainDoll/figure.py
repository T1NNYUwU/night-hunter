"""The doll, step 1: head and hands of a MakeHuman child (CC0) with a doll's round cheeks, large eyes and small mouth.
Only the shape is MakeHuman's. The glaze is painted here: its skin pictures show a bare body, and Roblox checks the whole picture.

blender -b --python-exit-code 1 --python figure.py     writes blender/_src/doll/flesh.glb, placed as the doll sits (facing -y, studs),
and flesh.txt with the middle of its foot for Adopt.take. Needs the MPFB add-on, so no --factory-startup.
"""
import glob
import importlib
import math
import os

import bpy
import numpy as np
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "_src", "doll")
S = "bl_ext.user_default.mpfb.services."
Human = importlib.import_module(S + "humanservice").HumanService
Target = importlib.import_module(S + "targetservice").TargetService
data = importlib.import_module(S + "locationservice").LocationService.get_user_data()
os.makedirs(OUT, exist_ok=True)
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
macro = Target.get_default_macro_info_dict()
macro.update(gender=0.0, age=.17, muscle=.4, weight=.65, proportions=.8)
macro["race"] = {"asian": .2, "caucasian": .8, "african": 0}
body = Human.create_human(macro_detail_dict=macro, feet_on_ground=True)
shape = {"head-round": .7, "head-fat-incr": .4, "mouth-scale-horiz-decr": .7, "mouth-cupidsbow-incr": .8, "nose-scale-vert-decr": .4, "nose-scale-horiz-decr": .5, "chin-width-decr": .3}
for s in "lr":
    shape.update({s + "-eye-scale-incr": .9, s + "-eye-height2-incr": .35, s + "-eye-height1-incr": .2, s + "-eye-height3-incr": .3, s + "-cheek-volume-incr": .6})
for n, w in shape.items():
    Target.load_target(body, Target.target_full_path(n), weight=w, name=n)
rig = Human.add_builtin_rig(body, "default")
eyes = Human.add_mhclo_asset(glob.glob(os.path.join(data, "eyes", "low-poly", "*.mhclo"))[0], body, asset_type="Eyes", subdiv_levels=0, material_type="MAKESKIN")
J = {b.name: (np.array(rig.matrix_world @ b.head_local), np.array(rig.matrix_world @ b.tail_local)) for b in rig.data.bones}


def flesh(o, level, want):
    """Points, faces, face-corner places on the picture of the part whose bones pass want()."""
    for m in list(o.modifiers):
        if m.type in ("ARMATURE", "SUBSURF"):
            o.modifiers.remove(m)
    if level:
        o.modifiers.new("Fine", "SUBSURF").levels = level
    me = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    M = np.array(o.matrix_world)
    V = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
    names = {g.index: want(g.name) for g in o.vertex_groups if g.name in rig.data.bones}
    w = np.zeros(len(V))
    for v in me.vertices:
        w[v.index] = sum(g.weight for g in v.groups if names.get(g.group)) / max(1e-6, sum(g.weight for g in v.groups if g.group in names))
    F = [tuple(p.vertices) for p in me.polygons if min(w[i] for i in p.vertices) > .5]
    uv = me.uv_layers[0].data
    U = [[tuple(uv[l].uv) for l in p.loop_indices] for p in me.polygons if min(w[i] for i in p.vertices) > .5]
    lip = o.vertex_groups.get("lips")
    red = np.array([sum(g.weight for g in v.groups if lip and g.group == lip.index) for v in me.vertices])
    return V, F, U, red


def glaze(P, F, U, red, eye, r, n=1024):
    """Ivory porcelain with painted lips, cheeks, brows and lids. U is stretched to fill the picture. eye, r: middle and size of the left eyeball."""
    ivory, rose, lips, brown = (np.array(c) / 255 for c in ((226, 217, 200), (205, 142, 126), (140, 42, 44), (58, 36, 28)))
    flat = np.array([c for f in U for c in f])
    lo, span = flat.min(0), np.ptp(flat, 0)
    U = [[tuple(.02 + .96 * (np.array(c) - lo) / span) for c in f] for f in U]
    soft = lambda d, a, b: np.clip((b - d) / (b - a), 0, 1)[..., None]
    pic = np.ones((n, n, 4), np.float32)
    pic[..., :3] = ivory
    for f, u in zip(F, U):
        for k in range(1, len(f) - 1):
            i, q = [f[0], f[k], f[k + 1]], np.array([u[0], u[k], u[k + 1]]) * n - .5
            a, b = np.floor(q.min(0)).astype(int) - 1, np.ceil(q.max(0)).astype(int) + 2
            T = np.array([q[1] - q[0], q[2] - q[0]]).T
            if abs(np.linalg.det(T)) < 1e-9:
                continue
            X, Y = np.meshgrid(np.arange(a[0], b[0]), np.arange(a[1], b[1]))
            w = np.einsum("ij,j...->i...", np.linalg.inv(T), np.array([X - q[0][0], Y - q[0][1]]))
            w = np.stack([1 - w.sum(0), *w], -1)
            e = 1.2 / max(1, min(np.ptp(q, 0)))                          # a little past the edge, so that seams stay closed
            hit = (w > -e).all(-1) & (X >= 0) & (Y >= 0) & (X < n) & (Y < n)
            p, c = w @ P[i], np.broadcast_to(ivory, (*X.shape, 3))
            x, z, front = np.abs(p[..., 0]) - eye[0], p[..., 2] - eye[2], (p[..., 1] < eye[1] + r)[..., None]
            for paint, m in ((rose, .55 * soft(np.hypot(x - .5 * r, z + 2.1 * r), 0, 1.9 * r)),
                             (brown, .8 * soft(np.abs(z - 1.75 * r + .22 * x * x / r), .05 * r, .14 * r) * soft(np.abs(x - .1 * r), .9 * r, 1.4 * r)),
                             (brown, soft(np.linalg.norm(np.stack([x, p[..., 1] - eye[1], z], -1), axis=-1), 1.03 * r, 1.1 * r)),
                             (lips, soft(1 - w @ red[i], .35, .65))):
                m = m * front
                c = c * (1 - m) + paint * m
            pic[Y[hit], X[hit], :3] = c[hit]
    im = bpy.data.images.new("glaze", n, n)
    im.pixels.foreach_set(pic.ravel())
    im.pack()
    return U, im


made = []


def add(tag, skinned, image, M, mat=None):
    V, F, U = skinned[:3]
    if Matrix(M).determinant() < 0:                               # mirrored: turn the faces round again
        F, U = [f[::-1] for f in F], [u[::-1] for u in U]
    used = sorted({i for f in F for i in f})
    at = {q: i for i, q in enumerate(used)}
    me = bpy.data.meshes.new(tag)
    P = (np.c_[V[used], np.ones(len(used))] @ np.array(M).T)[:, :3]
    me.from_pydata(P.tolist(), [], [[at[i] for i in f] for f in F])
    me.uv_layers.new(name="UVMap").data.foreach_set("uv", np.array([c for f in U for c in f], np.float32).ravel())
    mat = bpy.data.materials.new(mat or tag)
    mat.use_nodes = True
    b = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = .3
    t = mat.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = image
    mat.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
    me.materials.append(mat)
    me.shade_smooth()
    o = bpy.data.objects.new(tag, me)
    bpy.context.scene.collection.objects.link(o)
    made.append((o, P))


part = lambda *q: (lambda n: any(n.startswith(k) for k in q))
FACE = ("head", "neck", "jaw", "oris", "oculi", "orbicularis", "levator", "risorius", "tongue", "eye", "special", "temporalis")
hv = flesh(body, 1, part(*FACE))
top = max(hv[0][i][2] for f in hv[1] for i in f)
low = min(hv[0][i][2] for f in hv[1] for i in f)
c = (J["neck02"][0] + J["head"][0]) / 2
M = Matrix.Translation((0, -.03, .66)) @ Matrix.Rotation(math.radians(4), 4, "X") @ Matrix.Scale(.46 / (top - low), 4) @ Matrix.Translation((-c[0], -c[1], -low))
ev = flesh(eyes, 0, lambda n: True)
image = next(n.image for m in eyes.data.materials for n in m.node_tree.nodes if n.type == "TEX_IMAGE" and n.image)
put = lambda V: (np.c_[V, np.ones(len(V))] @ np.array(M).T)[:, :3]
ball = put(ev[0])
ball = ball[ball[:, 0] > 0]
size = np.ptp(ball, 0)[2] / 2
U, skin = glaze(put(hv[0]), hv[1], hv[2], hv[3], (ball.min(0) + ball.max(0)) / 2, size)
add("Face", (hv[0], hv[1], U), skin, M)
add("Eyes", ev, image, M)
gv = flesh(body, 1, lambda n: n.endswith(".L") and (n.startswith("wrist") or n.startswith("finger") or n.startswith("metacarpal")))
gv = (gv[0], gv[1], [[(.004, .004)] * len(f) for f in gv[1]])         # plain ivory: a corner of the face's picture
w, tip = J["wrist.L"][0], J["finger3-3.L"][1]
long = np.linalg.norm(tip - w)
a = (tip - w) / long
side = J["finger2-1.L"][0] - J["finger5-1.L"][0]                # towards the thumb
side -= a * side.dot(a)
side /= np.linalg.norm(side)
back = np.cross(a, side)                                          # a left hand, thumb side x fingers: the back of the hand is up
R = np.stack([-side, -a, -back])                                  # rows: thumb to -x, fingers to -y
if np.linalg.det(R) < 0:
    R[2] *= -1
M = Matrix.Identity(4)
for i in range(3):
    M[i][:3] = R[i] / long
M = M @ Matrix.Translation(-np.array(w))
for s in (1, -1):
    add("Hand", gv, skin, Matrix.Diagonal((s, 1, 1, 1)) @ Matrix.Translation((.175, -.2, .335)) @ Matrix.Rotation(math.radians(-52), 4, "Z") @ Matrix.Rotation(math.radians(30), 4, "X") @ Matrix.Scale(.15, 4) @ M, "Face")
P = np.concatenate([q for _, q in made])
lo, hi = P.min(0), P.max(0)
for o in bpy.data.objects:
    o.select_set(o in [q for q, _ in made])
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "flesh.glb"), use_selection=True, export_apply=True)
open(os.path.join(OUT, "flesh.txt"), "w").write(f"{(lo[0] + hi[0]) / 2} {(lo[1] + hi[1]) / 2} {lo[2]}")
print("DOLL", lo.round(3), hi.round(3))
