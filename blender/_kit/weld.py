"""Makes a scan light without tearing it: welded, thinned to FACES, unwrapped anew, colour, relief and roughness baked from the full scan.
Saves light.glb beside the scan; Adopt then takes that as it is.

blender -b --factory-startup --python-exit-code 1 --python blender/_kit/weld.py -- SCAN.glb FACES [PIXELS] [turned] [only=MATERIAL]
turned: for a barrel, made of loose staves that thinning would tear: the light mesh is one smooth turned skin instead, FACES = its sides.
only: just the meshes with this material.
"""
import math
import os
import sys

import bmesh
import bpy
import numpy as np

def turned(sides, rows=20):
    """One skin round the scan, standing on its axis: the outline is its widest radius at each height, the lids lie as deep as in the scan."""
    V = np.array([v.co for v in full.data.vertices])
    E = np.array([e.vertices[:] for e in full.data.edges])
    P = np.concatenate([V[E[:, 0]] * (1 - t) + V[E[:, 1]] * t for t in np.linspace(0, 1, 25)])    # staves have corners only at their ends
    mid = (P.max(0) + P.min(0)) / 2
    P -= (mid[0], mid[1], 0)
    r, z = np.hypot(P[:, 0], P[:, 1]), P[:, 2]
    lo, hi = z.min(), z.max()
    step = (hi - lo) / rows
    side = [(r[np.abs(z - (lo + i * step)) < step * .75].max(), lo + i * step) for i in range(rows + 1)]
    rim = side[-1][0] * .93
    top, low = z[(r < rim * .6) & (z > (lo + hi) / 2)].max(), z[(r < rim * .6) & (z < (lo + hi) / 2)].min()
    B = bmesh.new()
    uv = B.loops.layers.uv.new("UVMap")
    def skin(outline, place):
        R = [[B.verts.new((mid[0] + q * math.cos(a), mid[1] + q * math.sin(a), h)) for a in [2 * math.pi * k / sides for k in range(sides)]] for q, h in outline]
        for i in range(len(R) - 1):
            for k in range(sides):
                f = B.faces.new((R[i][k], R[i][(k + 1) % sides], R[i + 1][(k + 1) % sides], R[i + 1][k]))
                for c, (a, b) in zip(f.loops, ((i, k), (i, k + 1), (i + 1, k + 1), (i + 1, k))):
                    c[uv].uv = place(a, b, outline)
    skin(side, lambda i, k, o: (.004 + .992 * k / sides, .4 + .595 * i / rows))
    for x, turn, o in ((.2, 1, [(side[-1][0], hi), (rim, hi), (rim * .985, top), (rim * .5, top), (.004, top)]), (.65, -1, [(.004, low), (rim * .5, low), (rim * .985, low), (rim, lo), (side[0][0], lo)])):
        skin(o, lambda i, k, o, x=x, turn=turn: (x + .19 * o[i][0] / side[0][0] * math.cos(2 * math.pi * k / sides), .2 + turn * .19 * o[i][0] / side[0][0] * math.sin(2 * math.pi * k / sides)))
    bmesh.ops.remove_doubles(B, verts=B.verts, dist=1e-5)
    B.to_mesh(light.data)


args = sys.argv[sys.argv.index("--") + 1:]
path, faces, pixels = args[0], int(args[1]), int(args[2]) if len(args) > 2 else 1024
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=path)
only = next((a[5:] for a in args if a.startswith("only=")), None)
objs = [o for o in bpy.data.objects if o.type == "MESH" and (not only or o.data.materials[0].name == only)]
for o in bpy.data.objects:
    o.select_set(False)
for o in objs:
    m = o.matrix_world.copy()
    o.parent = None
    o.matrix_world = m
    o.select_set(True)
bpy.context.view_layer.objects.active = full = objs[0]
if len(objs) > 1:
    bpy.ops.object.join()
bpy.ops.object.transform_apply()
size = max(full.dimensions)
full.data.transform(__import__("mathutils").Matrix.Scale(2 / size, 4))         # baking distances need a known size

light = full.copy()
light.data = full.data.copy()
bpy.context.scene.collection.objects.link(light)
full.select_set(False)
light.select_set(True)
bpy.context.view_layer.objects.active = light
light.data.attributes.remove(light.data.attributes["custom_normal"]) if "custom_normal" in light.data.attributes else None
if "turned" in args:
    turned(faces)
else:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=2e-5)
    bpy.ops.object.mode_set(mode="OBJECT")
    while light.data.uv_layers:                            # old seams would steer the thinning
        light.data.uv_layers.remove(light.data.uv_layers[0])
    mod = light.modifiers.new("Thin", "DECIMATE")
    mod.ratio = min(1, faces / len(light.data.polygons))
    bpy.ops.object.modifier_apply(modifier="Thin")
    light.data.shade_smooth()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=.004)
    bpy.ops.object.mode_set(mode="OBJECT")

light.data.shade_smooth()
light.data.set_sharp_from_angle(angle=math.radians(45))      # as Adopt.save() does, or the baked relief does not fit
mat = bpy.data.materials.new("scan")
mat.use_nodes = True
light.data.materials.clear()
light.data.materials.append(mat)
nt = mat.node_tree
bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
bsdf.inputs["Roughness"].default_value = .8
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 4
b = scene.render.bake
b.use_selected_to_active, b.cage_extrusion, b.max_ray_distance, b.margin = True, .03, .08, 8
b.use_pass_direct = b.use_pass_indirect = False
for m in full.data.materials:                          # a metal shows no colour to the bake
    next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Metallic"].default_value = 0
full.select_set(True)
made = {}
for kind in ("DIFFUSE", "NORMAL", "ROUGHNESS"):
    im = bpy.data.images.new(kind.lower(), pixels, pixels)
    if kind != "DIFFUSE":
        im.colorspace_settings.name = "Non-Color"
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = im
    nt.nodes.active = t
    bpy.ops.object.bake(type=kind)
    im.pack()
    made[kind] = t
nt.links.new(made["DIFFUSE"].outputs[0], bsdf.inputs["Base Color"])
nt.links.new(made["ROUGHNESS"].outputs[0], bsdf.inputs["Roughness"])
n = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(made["NORMAL"].outputs[0], n.inputs["Color"])
nt.links.new(n.outputs[0], bsdf.inputs["Normal"])
full.select_set(False)
bpy.ops.export_scene.gltf(filepath=os.path.join(os.path.dirname(path), "light.glb"), use_selection=True)
print("WELD", len(light.data.polygons), [round(v, 2) for v in light.dimensions])
