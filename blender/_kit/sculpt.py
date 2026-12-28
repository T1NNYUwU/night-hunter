"""Quick look at a piece while it is sculpted: no baking, nothing saved.

blender -b --factory-startup --python-exit-code 1 --python blender/_kit/sculpt.py -- PIECE/build.py OUT.png [front|quarter|side|back|top|low ...] [z0,z1 | x,y,z,size]
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import kit
from mathutils import Vector

args = sys.argv[sys.argv.index("--") + 1:]
VIEW = {"front": (0, 8), "quarter": (38, 10), "left": (-38, 10), "side": (90, 5), "back": (180, 10), "top": (20, 55), "low": (25, -25)}
views = [a for a in args[2:] if a in VIEW] or ["front", "quarter", "side", "back"]
zoom = [tuple(map(float, a.split(","))) for a in args[2:] if a not in VIEW]


def look(self, *a, **k):
    s = bpy.context.scene
    for o in list(s.objects):
        bpy.data.objects.remove(o)
    P, tris = [], 0
    for bm, _ in self.parts.values():
        for mat, b in bm.items():
            m = bpy.data.materials.new(mat)
            m.use_nodes = m.use_backface_culling = True
            n = next(x for x in m.node_tree.nodes if x.type == "BSDF_PRINCIPLED")
            rgb = (kit.MATS.get(mat) or kit.PLAIN[mat])[0]
            n.inputs["Base Color"].default_value = [min(.6, .1 + 1.3 * (c / 255) ** 1.6) for c in rgb] + [1]
            n.inputs["Roughness"].default_value = .55
            me = bpy.data.meshes.new(mat)
            b.to_mesh(me)
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(50))
            me.materials.append(m)
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
            P += [v.co.copy() for v in me.vertices]
            s.collection.objects.link(bpy.data.objects.new(mat, me))
    lo, hi = Vector(min(v[i] for v in P) for i in range(3)), Vector(max(v[i] for v in P) for i in range(3))
    print("SCULPT", self.name, "tris", tris, "size", [round(v, 2) for v in hi - lo], "from", [round(v, 2) for v in lo])
    mid, size = (lo + hi) / 2, max(hi - lo)
    if zoom:
        mid, size = Vector(zoom[0][:3]), zoom[0][3]
    for at, power, colour in (((-1.2, -1.6, 1.6), 55, (1, .9, .8)), ((1.8, -.4, .9), 28, (.6, .75, 1)), ((.4, 1.8, 1.6), 60, (.8, .85, 1))):
        d = bpy.data.lights.new("l", "POINT")
        d.energy, d.color, d.shadow_soft_size = power * size ** 2, colour, .15 * size
        o = bpy.data.objects.new("l", d)
        o.location = mid + Vector(at) * size
        s.collection.objects.link(o)
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    s.world.node_tree.nodes["Background"].inputs[0].default_value = (.09, .1, .12, 1)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", size * 1.08
    s.collection.objects.link(cam)
    s.camera = cam
    s.render.engine, s.render.resolution_x, s.render.resolution_y = "BLENDER_EEVEE", 640, 640
    s.view_settings.view_transform = "Standard"
    out = []
    for i, v in enumerate(views):
        t, e = (math.radians(q) for q in VIEW[v])
        cam.location = mid + 6 * size * Vector((math.sin(t) * math.cos(e), -math.cos(t) * math.cos(e), math.sin(e)))
        cam.rotation_euler = (mid - cam.location).to_track_quat("-Z", "Y").to_euler()
        cam.data.clip_end = 100 * size
        s.render.filepath = f"{os.path.abspath(args[1])[:-4]}_{i}.png"
        bpy.ops.render.render(write_still=True)
        out.append(s.render.filepath)
    import numpy as np
    A = []
    for f in out:
        im = bpy.data.images.load(f)
        A.append(np.array(im.pixels[:], np.float32).reshape(640, 640, 4))
        os.remove(f)
    im = bpy.data.images.new("all", 640 * len(A), 640)
    im.pixels.foreach_set(np.concatenate(A, 1).ravel())
    im.filepath_raw, im.file_format = os.path.abspath(args[1]), "PNG"
    im.save()


kit.Piece.save = look
f = os.path.abspath(args[0])
exec(compile(open(f, encoding="utf-8").read(), f, "exec"), {"__file__": f, "__name__": "__main__"})
