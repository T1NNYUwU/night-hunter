"""Picture of a piece as it would look in the mansion: dark room, candle from one side, moon from the other. Front, quarter, back.

blender -b PIECE.blend --python-exit-code 1 --python blender/_kit/preview.py -- OUT.png
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

s = bpy.context.scene
piece = [o for o in s.objects if o.type == "MESH"]
corners = [o.matrix_world @ Vector(c) for o in piece for c in o.bound_box]
lo, top = Vector(min(c[i] for c in corners) for i in range(3)), Vector(max(c[i] for c in corners) for i in range(3))
mid, dims = (lo + top) / 2, top - lo
high, size, wide = dims.z, max(dims), max(dims.x, dims.y)
gap = max(wide * 1.55, high * .5)
for i, angle in enumerate((0, -38, 150)):
    place = Matrix.Translation(((i - 1) * gap, 0, 0)) @ Matrix.Rotation(math.radians(angle), 4, "Z") @ Matrix.Translation((-mid.x, -mid.y, -lo.z))
    for o in piece:
        c = o.copy()
        s.collection.objects.link(c)
        c.matrix_world = place @ o.matrix_world
for o in piece:
    o.hide_render = True


def lamp(kind, at, power, colour, radius):
    d = bpy.data.lights.new("lamp", kind)
    d.energy, d.color = power * size ** 2, colour
    d.shadow_soft_size = radius
    o = bpy.data.objects.new("lamp", d)
    o.location = Vector(at) * size
    s.collection.objects.link(o)


lamp("POINT", (-1.5, -1.6, 1.5), 42, (1, .74, .5), .15)
lamp("POINT", (1.9, 1.1, 2.0), 150, (.45, .65, 1), .3)
lamp("POINT", (1.2, -2.4, 1.4), 75, (.6, .75, 1), .6)
bpy.ops.mesh.primitive_plane_add(size=size * 30)
m = bpy.data.materials.new("floor")
m.use_nodes = True
b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (.05, .055, .06, 1), .4
bpy.context.object.data.materials.append(m)
s.world = bpy.data.worlds.new("dark")
s.world.use_nodes = True
next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.004, .005, .007, 1)
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
s.collection.objects.link(cam)
far = max(size * 3.4, wide * 5.6)
cam.location = (0, -far, high * .5 + far * .2)
cam.rotation_euler = (Vector((0, 0, high * .46)) - cam.location).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 42
s.camera = cam
s.render.engine, s.render.resolution_x, s.render.resolution_y = "BLENDER_EEVEE", 1500, 800
s.render.filepath = os.path.abspath(sys.argv[-1])
bpy.ops.render.render(write_still=True)
print("PREVIEW ok")
