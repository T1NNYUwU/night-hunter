"""The hunter, step 3: bones and movements, and the files for the game.

blender -b blender/_src/ghost/skin.blend --python-exit-code 1 --python rig.py -- 02        writes HunterRig_v02.blend, .fbx (body, bones, movements) and pictures
Hands and feet are led by targets that stay put on the floor while the body passes over them, then every frame is written onto the bones.
Movements, 60 frames a second, on the spot (the game moves the root): Crawl fits 10 studs a second, Charge 15.
"""
import json
import math
import os
import sys

import bpy
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
NAME = "HunterRig_v" + sys.argv[-1]
scene = bpy.context.scene
scene.render.fps = 60
body = scene.objects["HunterRig"]
body.name = body.data.name = "Body"
bones = json.loads(scene["bones"])

rig = bpy.data.objects.new("HunterRig", bpy.data.armatures.new("HunterRig"))
scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
root = rig.data.edit_bones.new("Root"); root.head, root.tail = (0, 0, 0), (0, -1, 0)
for n, (up, a, b) in bones.items():
    e = rig.data.edit_bones.new(n); e.head, e.tail = a, b
    e.align_roll((0, 0, 1) if abs((Vector(b) - Vector(a)).normalized().z) < .8 else (0, -1, 0))
for n, (up, *_) in bones.items():
    rig.data.edit_bones[n].parent = rig.data.edit_bones[up or "Root"]
bpy.ops.object.mode_set(mode="OBJECT")
body.parent = rig
body.modifiers.new("Bones", "ARMATURE").object = rig

rest = {b.name: b.matrix_local.copy() for b in rig.data.bones}
ends = {("Hand", s): ("Forearm", s) for s in "LR"} | {("Foot", s): ("Shin", s) for s in "LR"}
goal = {}
for (e, s), (low, _) in ends.items():
    t = goal[e, s] = bpy.data.objects.new(f"{e}{s}", None); scene.collection.objects.link(t)
    t.matrix_world = rest[f"{e}.{s}"]
    pole = goal[e, s, "pole"] = bpy.data.objects.new(f"{e}{s}pole", None); scene.collection.objects.link(pole)
    knee, a, c = rest[f"{low}.{s}"].translation, rest[("UpperArm" if e == "Hand" else "Thigh") + "." + s].translation, rest[f"{e}.{s}"].translation
    out = knee - (a + (c - a) * ((knee - a).dot(c - a) / (c - a).length_squared))
    pole.location = knee + out.normalized() * 3
    k = rig.pose.bones[f"{low}.{s}"].constraints.new("IK")
    k.target, k.chain_count, k.pole_target = t, 2, pole
    best = None                                            # the pole angle that leaves the rest pose alone
    for g in range(-180, 180, 5):
        k.pole_angle = math.radians(g); bpy.context.view_layer.update()
        d = (rig.pose.bones[f"{low}.{s}"].matrix.translation - knee).length
        best = min(best or (9, 0), (d, g))
    k.pole_angle = math.radians(best[1])
    print("POLE", e, s, best)
    c = rig.pose.bones[f"{e}.{s}"].constraints.new("COPY_ROTATION"); c.target = t


def turn(bone, x=0, y=0, z=0, move=(0, 0, 0)):
    """Turn a bone about the world's axes (degrees; x > 0 lowers what lies ahead), and move it."""
    m = rest[bone].to_3x3()
    p = rig.pose.bones[bone]
    p.rotation_mode = "QUATERNION"
    p.rotation_quaternion = (m.inverted() @ Euler([math.radians(q) for q in (x, y, z)]).to_matrix() @ m).to_quaternion()
    p.location = m.inverted() @ Vector(move)


S, C, PI = math.sin, math.cos, math.pi


def place(limb, side, ahead=0, up=0, out=0, tilt=0):
    m = rest[f"{limb}.{side}"]
    goal[limb, side].matrix_world = Matrix.Translation(m.translation + Vector((out * (1 if side == "L" else -1), -ahead, up))) @ (Matrix.Rotation(math.radians(tilt), 3, "X") @ m.to_3x3()).to_4x4()


def gait(t, reach, lift, duty):
    """One limb: planted and carried back for `duty` of the round, then swung forward. (ahead, up, swing 0..1)"""
    t %= 1
    if t < duty:
        return reach * (1 - 2 * t / duty), 0, 0
    u = (t - duty) / (1 - duty)
    k = u * u * (3 - 2 * u)
    return reach * (2 * k - 1), lift * S(PI * u), S(PI * u)


def crawl(t, speed=10, T=.4, lift=.75, duty=.58, low=0, wild=1):
    reach = speed * T * duty / 2
    for limb, side, at in (("Hand", "L", 0), ("Foot", "R", .06), ("Hand", "R", .5), ("Foot", "L", .56)):
        r = reach * (1 if limb == "Hand" else .92)
        a, u, w = gait(t + at, reach, lift if limb == "Hand" else lift * .6, duty)
        place(limb, side, a, u, .12 * w, (28 if limb == "Hand" else 34) * w)
        if limb == "Hand":
            turn(f"Fingers.{side}", x=38 * w)
    a = 2 * PI * t
    turn("Pelvis", z=7 * S(a) * wild, y=5 * C(a), x=2 * S(2 * a), move=(.1 * S(a), 0, -.12 - low + .09 * C(2 * a)))
    turn("Spine", z=-6 * S(a) * wild, y=-3 * C(a))
    turn("Chest", z=-8 * S(a) * wild, y=-8 * C(a), x=3 * C(2 * a) + 4 * low)
    turn("Neck", z=5 * S(a), x=-6 * low + 3 * S(2 * a))
    turn("Head", z=5 * S(a), y=9 * S(a + 1), x=-3 * C(2 * a) - 5 * low)
    turn("Jaw", x=3 * S(2 * a))


def charge(t):
    crawl(t, 15, .3, 1.0, .5, .3, 1.35)
    turn("Jaw", x=11 + 3 * S(4 * PI * t))


def bump(t, a, b, soft=.05):
    k = lambda v: max(0, min(1, v)) ** 2 * (3 - 2 * max(0, min(1, v)))
    return k((t - a) / soft) * (1 - k((t - b) / soft))


def listen(t):
    """Stands still, breathing; the head jerks from one side to the other, one hand feels forward."""
    b = S(2 * PI * t * 3)
    left, right, deep = bump(t, .12, .34, .025), bump(t, .5, .8, .02), bump(t, .62, .74, .015)
    feel = bump(t, .3, .6, .12)
    place("Hand", "L"); place("Foot", "L"); place("Foot", "R")
    place("Hand", "R", .55 * feel, .5 * S(PI * feel) * .6 + .28 * feel, 0, -14 * feel)
    turn("Fingers.R", x=(18 * S(2 * PI * t * 6)) * feel)
    turn("Fingers.L", x=5 * max(0, S(2 * PI * t * 4)))
    turn("Pelvis", move=(.05 * S(2 * PI * t), 0, .035 * b))
    turn("Spine", x=-1.2 * b); turn("Chest", x=1.8 * b, z=6 * left - 7 * right)
    turn("Neck", z=20 * left - 24 * right, x=-4 * deep)
    turn("Head", z=26 * left - 30 * right, y=16 * left - 34 * right - 8 * deep, x=-5 * right)
    turn("Jaw", x=-9 + 3 * b)


def catch(t):
    """Rears up on its legs and falls on you with both hands."""
    up, down = bump(t, .02, .42, .2), bump(t, .46, .97, .1)
    for s in "LR":
        place("Hand", s, 2.3 * up + 1.5 * down, 5.2 * up + 1.1 * down, -.2 * up - .75 * down, 12 * up - 20 * down)
        place("Foot", s)
        turn(f"Fingers.{s}", x=34 * up + 42 * down)
    turn("Pelvis", x=-20 * up + 6 * down, move=(0, -.25 * up - .75 * down, .3 * up - .1 * down))
    turn("Spine", x=-16 * up + 4 * down); turn("Chest", x=-20 * up + 5 * down)
    turn("Neck", x=12 * up - 8 * down); turn("Head", x=14 * up - 14 * down, y=12 * down * S(t * 60))
    turn("Jaw", x=14 * up + 20 * down)


def write(name, pose, seconds):
    """Works out every other frame, then puts it on the bones as one movement."""
    count = round(seconds * 60)
    order = [b.name for b in rig.data.bones]
    shots = []
    for f in range(0, count + 1, 2):
        pose(f / count)
        bpy.context.view_layer.update()
        shots.append((f, {n: rig.pose.bones[n].matrix.copy() for n in order}))
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    rig.animation_data_create().action = act
    drift, back = 0, {}
    for f, shot in shots:
        for n in order:
            p = rig.pose.bones[n]; up = p.parent
            m = (rest[up.name].inverted() @ rest[n]).inverted() @ shot[up.name].inverted() @ shot[n] if up else rest[n].inverted() @ shot[n]
            l, q, _ = m.decompose()
            if n in back:
                q.make_compatible(back[n])
            back[n] = q
            p.location, p.rotation_quaternion, p.rotation_mode, p.scale = l if n in ("Root", "Pelvis") else (0, 0, 0), q, "QUATERNION", (1, 1, 1)
            p.keyframe_insert("rotation_quaternion", frame=f, group=n)
            if n in ("Root", "Pelvis"):
                p.keyframe_insert("location", frame=f, group=n)
    rig.animation_data.action = None
    low = min(v for f, shot in shots for v in (shot["Hand.L"].translation.z, shot["Hand.R"].translation.z))
    gap = max((shot[f"{e}.{s}"].translation - (shot[f"{l}.{s}"] @ Vector((0, rig.data.bones[f"{l}.{s}"].length, 0)))).length for f, shot in shots for (e, s), (l, _) in ends.items())
    print("MOVE", name, count, "frames, wrist never under", round(low, 2), "joints open at most", round(gap, 4))
    return act


acts = [write("Crawl", crawl, .4), write("Charge", charge, .3), write("Listen", listen, 5), write("Catch", catch, 1.2)]
for p in rig.pose.bones:
    for c in list(p.constraints):
        p.constraints.remove(c)
    p.matrix_basis = Matrix()
for o in goal.values():
    bpy.data.objects.remove(o)
out = os.path.join(HERE, NAME)
for i in bpy.data.images:
    if i.name.startswith("HunterRig_"):
        i.filepath_raw = f"{out}_{i.name.split('_')[1].replace('diffuse', 'color')}.png"; i.file_format = "PNG"; i.save(); i.pack()
rig.animation_data.action = None
scene.frame_start, scene.frame_end = 0, 24
bpy.ops.wm.save_as_mainfile(filepath=out + ".blend", compress=True)
for o in scene.objects:
    o.select_set(o in (rig, body))
bpy.ops.export_scene.fbx(filepath=out + ".fbx", use_selection=True, object_types={"ARMATURE", "MESH"}, apply_scale_options="FBX_SCALE_ALL", axis_forward="Z", axis_up="Y",
                         add_leaf_bones=False, bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False, bake_anim_simplify_factor=0, path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE")
print("SAVED", NAME, len(body.data.polygons), "triangles", len(rig.data.bones), "bones", os.path.getsize(out + ".fbx") // 1024, "KB")
