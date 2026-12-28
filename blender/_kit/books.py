"""Two rows of book spines for the shelves, photographed from Poly Haven's book_encyclopedia_set_01 (CC0), each book in its own faded cover."""
import os, random
import bpy
from mathutils import Vector
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "_src", "polyhaven", "book_encyclopedia_set_01", "book_encyclopedia_set_01.gltf"))
s, r = bpy.context.scene, random.Random(4)
books = [o for o in s.objects if o.type == "MESH"]
P = [o.matrix_world @ Vector(c) for o in books for c in o.bound_box]
x0, x1, z1 = min(p.x for p in P), max(p.x for p in P), max(p.z for p in P)
wide = x1 - x0
tints = [(.42, .1, .08), (.2, .24, .16), (.34, .24, .14), (.13, .16, .25), (.24, .13, .09), (.1, .1, .1)]


def paint(o, tint):
    for slot in o.material_slots:
        old = slot.material
        im = next(n.image for n in old.node_tree.nodes if n.type == "TEX_IMAGE" and any(k in n.image.name for k in ("diff", "color")))
        m = bpy.data.materials.new("spine")
        m.use_nodes = True
        nt = m.node_tree
        nt.nodes.clear()
        def node(kind, **k):
            n = nt.nodes.new("ShaderNode" + kind)
            for a, b in k.items():
                setattr(n, a, b)
            return n
        t, g, mul, mul2, w = node("TexImage", image=im), node("RGBToBW"), node("MixRGB", blend_type="MULTIPLY"), node("MixRGB", blend_type="MULTIPLY"), node("LayerWeight")
        inv, e, out = node("Math", operation="SUBTRACT"), node("Emission"), node("OutputMaterial")
        mul.inputs[0].default_value = mul2.inputs[0].default_value = 1
        nt.links.new(t.outputs[0], g.inputs[0]); nt.links.new(g.outputs[0], mul.inputs[1])
        mul.inputs[2].default_value = (*[c * 1.15 + .03 for c in (tint if "cover" in old.name else (.3, .25, .18))], 1)
        inv.inputs[0].default_value = 1.05
        nt.links.new(w.outputs["Facing"], inv.inputs[1]); nt.links.new(mul.outputs[0], mul2.inputs[1]); nt.links.new(inv.outputs[0], mul2.inputs[2])
        nt.links.new(mul2.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], out.inputs[0])
        slot.material = m


row = wide / 2
for k in range(2):
    order = sorted(books, key=lambda o: o.location.x)
    for o in order:
        c = o.copy()
        c.data = o.data.copy()
        s.collection.objects.link(c)
        paint(c, r.choice(tints))
        h = r.uniform(.8, .98) * row / z1
        c.scale = (1, 1, h)
        c.location.z = o.location.z * h + (k - 1) * row
for o in books:
    o.hide_render = True
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
cam.data.type, cam.data.ortho_scale = "ORTHO", wide
cam.location, cam.rotation_euler, s.camera = ((x0 + x1) / 2, -3, 0), (1.5708, 0, 0), cam
s.world = bpy.data.worlds.new("w")
s.world.use_nodes = True
next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.004, .003, .003, 1)
s.render.engine, s.render.resolution_x, s.render.resolution_y = "BLENDER_EEVEE", 1024, 1024
s.view_settings.view_transform = "Standard"
s.render.filepath = os.path.join(ROOT, "_kit", "textures", "Books.png")
bpy.ops.render.render(write_still=True)
print("BOOKS ok")
