"""The hunter, step 2: one light skin for the game, shrunk from the heavy sculpt, with its colour, relief and wetness baked on.

blender -b blender/_src/ghost/flesh.blend --python-exit-code 1 --python skin.py -- [TRIANGLES] [PIXELS]      writes blender/_src/ghost/skin.blend
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.kdtree import KDTree

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
FACES, PIXELS = int(args[0]) if args else 12000, int(args[1]) if len(args) > 1 else 2048
GRAIN = .021                                           # size of a voxel; fingers and strips are at least twice that
OUT = os.path.join(os.path.dirname(bpy.data.filepath), "skin.blend")
scene = bpy.context.scene
full = [o for o in scene.objects if o.type == "MESH"]


def pick(objs):
    for o in scene.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[-1]


copies = []
for o in full:
    c = o.copy(); c.data = o.data.copy(); scene.collection.objects.link(c); copies.append(c)
pick(copies)
bpy.ops.object.join()
light = bpy.context.view_layer.objects.active
light.name = light.data.name = "HunterRig"
m = light.modifiers.new("Fuse", "REMESH"); m.mode, m.voxel_size = "VOXEL", GRAIN
m = light.modifiers.new("Calm", "SMOOTH"); m.factor, m.iterations = .5, 2
dep = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(light.evaluated_get(dep))
light.modifiers.clear(); light.data = me
print("FUSED", len(me.polygons))
import bmesh
bm = bmesh.new(); bm.from_mesh(me)                      # crumbs and hidden bubbles go
seen = set()
for v in list(bm.verts):
    if v in seen:
        continue
    todo, g = [v], []
    seen.add(v)
    while todo:
        q = todo.pop(); g.append(q)
        for e in q.link_edges:
            r = e.other_vert(q)
            if r not in seen:
                seen.add(r); todo.append(r)
    if len(g) < 1500:
        bmesh.ops.delete(bm, geom=g, context="VERTS")
    else:
        print("ISLAND", len(g), sum((q.co for q in g), Vector()) / len(g))
bmesh.ops.triangulate(bm, faces=bm.faces)
bm.to_mesh(me); bm.free()

# points of the sculpt, to take the weights of the bones from
P = [np.array([v.co for v in o.data.vertices]) for o in full]
tree = KDTree(sum(map(len, P)))
start, i = [], 0
for p in P:
    start.append(i)
    for v in p:
        tree.insert(v, i); i += 1
tree.balance()
names = sorted({a.name for o in full for a in o.data.attributes if a.name.startswith("w_")})
W = np.zeros((i, len(names)), np.float32)
for o, s, p in zip(full, start, P):
    for k, n in enumerate(names):
        if n in o.data.attributes:
            a = np.empty(len(p), np.float32); o.data.attributes[n].data.foreach_get("value", a); W[s:s + len(p), k] = a
def bones(me):
    near = np.array([[(q[1], 1 / (q[2] + 1e-3)) for q in tree.find_n(v.co, 4)] for v in me.vertices])
    w = (W[near[:, :, 0].astype(int)] * near[:, :, 1:]).sum(1)
    return w / w.sum(1, keepdims=True)

half = light.modifiers.new("Half", "DECIMATE"); half.ratio = min(1, 90000 / len(me.polygons))
pick([light]); bpy.ops.object.modifier_apply(modifier="Half")
me = light.data
w = bones(me)
face = w[:, [k for k, n in enumerate(names) if n[2:] in ("Head", "Jaw", "Fingers.L", "Fingers.R", "Hand.L", "Hand.R")]].sum(1)
light.vertex_groups.clear()
g = light.vertex_groups.new(name="coarse")
for v, f in enumerate(face):
    g.add([v], float(1 - .75 * f), "REPLACE")
m = light.modifiers.new("Thin", "DECIMATE"); m.ratio, m.vertex_group, m.vertex_group_factor = FACES / len(me.polygons), "coarse", 1.0
bpy.ops.object.modifier_apply(modifier="Thin")
light.vertex_groups.clear()
me = light.data
w = bones(me)
for k, n in enumerate(names):
    vg = light.vertex_groups.new(name=n[2:])
    for v in np.flatnonzero(w[:, k] > .02):
        vg.add([int(v)], float(w[v, k]), "REPLACE")
bpy.ops.object.vertex_group_limit_total(limit=4)
bpy.ops.object.vertex_group_normalize_all(lock_active=False)
head = w[:, [k for k, n in enumerate(names) if n in ("w_Head", "w_Jaw")]].sum(1)
print("LIGHT", len(me.polygons), "head", sum(head[list(p.vertices)].mean() > .5 for p in me.polygons))

while me.uv_layers:
    me.uv_layers.remove(me.uv_layers[0])
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0)
bpy.ops.object.mode_set(mode="OBJECT")
uv = me.uv_layers[0].data                               # the face gets more of the picture
for p in me.polygons:
    if head[list(p.vertices)].mean() > .5:
        for l in p.loop_indices:
            uv[l].uv *= 1.7
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.select_all(action="SELECT")
bpy.ops.uv.pack_islands(margin=.002, rotate=True, scale=True)
bpy.ops.object.mode_set(mode="OBJECT")
for a in [a.name for a in me.color_attributes]:
    me.color_attributes.remove(me.color_attributes[a])
me.shade_smooth()

mat = bpy.data.materials.new("HunterRig"); mat.use_nodes = True
me.materials.clear(); me.materials.append(mat)
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
scene.render.engine = "CYCLES"; scene.cycles.samples = 4
b = scene.render.bake
b.use_selected_to_active, b.cage_extrusion, b.max_ray_distance, b.margin = True, .05, .13, 8
b.use_pass_direct = b.use_pass_indirect = False
made = {}
for kind in ("DIFFUSE", "NORMAL", "ROUGHNESS", "AO"):
    im = bpy.data.images.new("HunterRig_" + kind.lower(), PIXELS, PIXELS)
    if kind != "DIFFUSE":
        im.colorspace_settings.name = "Non-Color"
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = im; nt.nodes.active = t
    pick(full + [light]); scene.cycles.samples = 12 if kind == "AO" else 2
    bpy.ops.object.bake(type=kind)
    made[kind] = t
px = {k: np.empty(PIXELS * PIXELS * 4, np.float32) for k in made}
for k, t in made.items():
    t.image.pixels.foreach_get(px[k])
c, ao = px["DIFFUSE"].reshape(-1, 4), px["AO"].reshape(-1, 4)[:, :1]
c[:, :3] *= .3 + .7 * np.clip(ao * 1.15, 0, 1)          # the game draws no such soft shadow: put half of it in the colour
made["DIFFUSE"].image.pixels.foreach_set(c.ravel())
nt.nodes.remove(made.pop("AO"))
for t in made.values():
    t.image.pack()
nt.links.new(made["DIFFUSE"].outputs[0], bsdf.inputs["Base Color"])
nt.links.new(made["ROUGHNESS"].outputs[0], bsdf.inputs["Roughness"])
n = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(made["NORMAL"].outputs[0], n.inputs["Color"]); nt.links.new(n.outputs[0], bsdf.inputs["Normal"])
for o in full:
    bpy.data.objects.remove(o)
bpy.ops.outliner.orphans_purge(do_recursive=True)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
print("SKIN", len(me.polygons), [round(v, 2) for v in light.dimensions])
