"""What hangs over the mantel and stands on it, room by room. Puts the pieces together in blender/_all/fireplaces.blend and
prints where each goes, in Roblox studs from the fireplace's foot (x, y up, z; the fireplace looks to -z).

blender -b --factory-startup --python-exit-code 1 --python blender/_kit/mantels.py [-- PICTURES_DIR ROOM ...]
"""
import glob
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHELF, OAK, MIDDLE = 7.1, .55, 10.62                    # top of the mantel, front of the oak, middle of the field above it
# room number and name in FurnitureLayout.luau: fireplace, hung over it (size, raised by), on the shelf: piece, x, y, turn, size
ROOMS = {
    "02_library": ("fireplaceOak", ("antlers", 1.25, .45), [("bookPile", -2.4, -.55, 12, 1), ("mantelClock", 0, -.5, 0, 1), ("oilLamp", 2.5, -.55, 0, .9)]),
    "03_dining": ("fireplace", ("painting3", .9), [("Candelabra", -3.1, -.7, 0, 1), ("goblets", 1.2, -.6, 0, 1), ("Candelabra", 3.1, -.7, 0, 1)]),
    "04_study": ("fireplaceOak", ("trophy", 1.2), [("candle", -2.9, -.6, 0, 1), ("candle", -2.45, -.75, 40, .7), ("bookPile", 2.4, -.55, -15, 1)]),
    "13_lady": ("fireplace", ("mirror", 1), [("vase", -2.7, -.6, 0, 1), ("candlesticks", 2.5, -.6, -8, .85)]),
    "15_guest": ("fireplaceGrey", None, [("oilLamp", -2.6, -.6, 0, .9), ("statuette", 0, -.6, 0, 1), ("candle", 2.6, -.6, 0, .8)]),
    "16_master": ("fireplaceBlack", ("painting", 1.12), [("Candelabra", -3.1, -.7, 0, 1), ("bust", 3.1, -.65, -18, 1)]),
}


def piece(name, home):
    f = sorted(glob.glob(os.path.join(ROOT, "0*", name, f"{name}_v[0-9][0-9].blend")))[-1]
    with bpy.data.libraries.load(f) as (a, b):
        b.objects = a.objects
    objs = [o for o in b.objects if o and o.type == "MESH"]
    for o in objs:
        home.objects.link(o)
    return objs


bpy.ops.wm.read_factory_settings(use_empty=True)
places = {}
for i, (room, (fire, hung, shelf)) in enumerate(ROOMS.items()):
    home = bpy.data.collections.new(room)
    bpy.context.scene.collection.children.link(home)
    base = Matrix.Translation((i * 13, 0, 0))
    tris = 0

    def put(name, at, turn=0, size=1, wall=False):
        """at: the foot; for a hung piece its middle, pushed back until it touches the oak."""
        objs = piece(name, home)
        bpy.context.view_layer.update()
        M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Scale(size, 4)
        if wall:
            back = max((M @ o.matrix_world @ Vector(c)).y for o in objs for c in o.bound_box)
            M = Matrix.Translation((0, OAK - back, 0)) @ M
        for o in objs:
            o.matrix_world = base @ M @ o.matrix_world
            o.data.calc_loop_triangles()
        x, y, z = M.translation
        if name != fire:
            print(f"PLACE {room} {name} ({-x:.2f}, {z:.2f}, {y:.2f}) turn {turn} size {size}")
        return sum(len(o.data.loop_triangles) for o in objs)

    tris += put(fire, (0, 0, 0))
    if hung:
        tris += put(hung[0], (0, 0, MIDDLE + (hung[2] if len(hung) > 2 else 0)), 0, hung[1], True)
    for name, x, y, turn, size in shelf:
        tris += put(name, (x, y, SHELF), turn, size)
    places[room] = i * 13
    print("ROOM", room, fire, "tris", tris)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "_all", "fireplaces.blend"), compress=True)

if "--" in sys.argv:
    out, *want = sys.argv[sys.argv.index("--") + 1:]
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    next(n for n in s.world.node_tree.nodes if n.type == "BACKGROUND").inputs[0].default_value = (.02, .022, .028, 1)
    rig = bpy.data.objects.new("rig", None)
    s.collection.objects.link(rig)
    for at, power, colour in (((-14, -16, 17), 9000, (1, .86, .72)), ((14, -9, 15), 5000, (.7, .82, 1)), ((-12, -22, 3), 2500, (1, .92, .85))):
        d = bpy.data.lights.new("s", "AREA")
        d.energy, d.color, d.size = power, colour, 9
        o = bpy.data.objects.new("s", d)
        o.location, o.parent = at, rig
        o.rotation_euler = (Vector((0, 0, 7)) - o.location).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
    cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    cam.data.lens, s.camera, cam.parent = 60, cam, rig
    s.collection.objects.link(cam)
    cam.location = (-7, -29, 9)
    cam.rotation_euler = (Vector((0, 0, 7.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    s.render.engine, s.render.resolution_x, s.render.resolution_y = "BLENDER_EEVEE", 720, 1000
    for c in s.collection.children:
        c.hide_render = True
    for room in want or places:
        rig.location.x = places[room]
        bpy.data.collections[room].hide_render = False
        s.render.filepath = os.path.join(out, room + ".png")
        bpy.ops.render.render(write_still=True)
        bpy.data.collections[room].hide_render = True
