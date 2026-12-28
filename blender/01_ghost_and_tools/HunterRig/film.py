"""Films a movement: blender -b HunterRig_vNN.blend --python film.py -- OUTDIR MOVEMENT ROUNDS SPEED      30 pictures a second, over a floor, beside a grey player 5.2 studs tall."""
import math
import os
import sys

import bpy
from mathutils import Vector

out, name, rounds, speed = sys.argv[-4], sys.argv[-3], int(sys.argv[-2]), float(sys.argv[-1])
s = bpy.context.scene
rig = s.objects["HunterRig"]
act = bpy.data.actions[name]
rig.animation_data.action = act
if act.slots:
    rig.animation_data.action_slot = act.slots[0]
bpy.ops.mesh.primitive_plane_add(size=80)
floor = bpy.context.object
m = bpy.data.materials.new("floor"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links
b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); b.inputs["Roughness"].default_value = .55
c = N.new("ShaderNodeTexChecker"); c.inputs["Scale"].default_value = 1 / 3; c.inputs[1].default_value, c.inputs[2].default_value = (.035, .024, .02, 1), (.055, .04, .032, 1)
g = N.new("ShaderNodeNewGeometry"); L.new(g.outputs["Position"], c.inputs[0]); L.new(c.outputs[0], b.inputs["Base Color"]); floor.data.materials.append(m)
bpy.ops.mesh.primitive_cylinder_add(radius=.55, depth=5.2, location=(4.6, 1.5, 2.6)); man = bpy.context.object
g = bpy.data.materials.new("man"); g.use_nodes = True; next(n for n in g.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs[0].default_value = (.06, .06, .07, 1); man.data.materials.append(g)
for at, e, col, z in (((-6, -9, 9), 900, (1, .82, .62), 2.5), ((8, -2, 8), 500, (.55, .7, 1), 3), ((0, 9, 7), 500, (.6, .75, 1), 3)):
    d = bpy.data.lights.new("s", "AREA"); d.energy, d.color, d.size = e, col, z
    o = bpy.data.objects.new("s", d); o.location = at; o.rotation_euler = (Vector((0, 0, 3)) - o.location).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o)
s.world = bpy.data.worlds.new("w"); s.world.use_nodes = True
next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.012, .014, .018, 1)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(cam); s.camera = cam; cam.data.lens = 42
cam.location = (9.5, -14, 6); cam.rotation_euler = (Vector((.8, 0, 3.4)) - cam.location).to_track_quat("-Z", "Y").to_euler()
s.render.engine = "BLENDER_EEVEE"; s.eevee.taa_render_samples = 12
s.render.resolution_x, s.render.resolution_y = 720, 540
length = int(act.frame_range[1])
for i in range(length * rounds // 2):
    s.frame_set((i * 2) % length)
    for o in (floor, man):
        o.location.y = (0 if o is floor else 1.5) + (speed * i / 30) % 6     # the floor runs back under it
    s.render.filepath = os.path.join(out, f"{name}_{i:03}.png")
    bpy.ops.render.render(write_still=True)
