"""Gathers the newest version of every piece into blender/_all/mansion_all.blend, next to a 5.2 stud player.

blender -b --factory-startup --python-exit-code 1 --python blender/_kit/collect.py
The file is made again each time: edit the piece's own file, not this one.
"""
import glob
import os

import bpy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

player = bpy.data.collections.new("player_5.2")
scene.collection.children.link(player)
grey = bpy.data.materials.new("player")
for size, at in [((1, 1, 1), (0, 0, 4.7)), ((2, 1, 2.1), (0, 0, 3.15)), ((.9, .95, 2.1), (-.5, 0, 1.05)), ((.9, .95, 2.1), (.5, 0, 1.05)),
                 ((.9, .95, 2.1), (-1.5, 0, 3.15)), ((.9, .95, 2.1), (1.5, 0, 3.15))]:
    bpy.ops.mesh.primitive_cube_add(size=1, location=at)
    o = bpy.context.object
    o.name, o.scale = "Player", size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(grey)
    for c in list(o.users_collection):
        c.objects.unlink(o)
    player.objects.link(o)

count, y = 0, 0
for cat in sorted(glob.glob(os.path.join(ROOT, "0*"))):
    group, x = None, 2.8
    for folder in sorted(glob.glob(os.path.join(cat, "*"))):
        files = sorted(glob.glob(os.path.join(folder, "*_v[0-9][0-9].blend")))
        if not files:
            continue
        with bpy.data.libraries.load(files[-1]) as (src, dst):
            dst.objects = src.objects
        if not group:
            group = bpy.data.collections.new(os.path.basename(cat))
            scene.collection.children.link(group)
        c = bpy.data.collections.new(os.path.basename(files[-1])[:-6])
        group.children.link(c)
        meshes = [o for o in dst.objects if o.type == "MESH"]
        xs = [v.co.x + o.location.x for o in meshes for v in o.data.vertices]
        for o in meshes:        # parts keep their places in the piece
            c.objects.link(o)
            o.location.x += x - min(xs)
            o.location.y += y
        x += max(xs) - min(xs) + 1.2
        count += 1
    if group:
        y += 14
os.makedirs(os.path.join(ROOT, "_all"), exist_ok=True)
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "_all", "mansion_all.blend"), compress=True)
print("COLLECT", count, "pieces")
