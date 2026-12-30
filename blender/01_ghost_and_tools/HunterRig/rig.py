"""The hunter, step 3: bones and movements, and the files for the game.

blender -b blender/_src/ghost/skin.blend --python-exit-code 1 --python rig.py -- 02        writes HunterRig_v02.blend, .fbx (body, bones, movements) and pictures
Hands and feet are led by targets that stay put on the floor while the body passes over them, then every frame is written onto the bones.
Movements, 60 frames a second, on the spot (the game moves the root): Crawl fits 10 studs a second, Charge 15.
The game reads them from src/client/HunterMoves.luau, written here too, so that no Animation has to be uploaded.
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
    """One limb: planted and carried back for `duty` of the round, then torn up, held high and slammed down. (ahead, up, swing 0..1)"""
    t %= 1
    if t < duty:
        return reach * (1 - 2 * t / duty), 0, 0
    u = (t - duty) / (1 - duty)
    k = u * u * (3 - 2 * u)
    h = S(PI * u ** 1.5) ** .8                             # highest late (u = .63), so that it comes down hard
    return reach * (2 * k - 1), lift * h, h


def hit(t, at, soft=.16):
    """The blow of a hand that lands at `at`: there at once, slow to let go."""
    d = (t - at) % 1
    return d / .035 if d < .035 else math.exp(-(d - .035) / soft) * (1 - max(0, d - .8) / .2)


def crawl(t):
    """Prowls at 10 studs a second. Each hand is flung forward and slammed down, and the whole body drops onto it."""
    T, duty = .7, .54
    reach = 10 * T * duty / 2
    for limb, side, at in (("Hand", "L", 0), ("Foot", "R", .12), ("Hand", "R", .5), ("Foot", "L", .62)):
        a, u, w = gait(t + at, reach, {"HandL": 1.35, "HandR": 1.75}.get(limb + side, .6), duty)
        place(limb, side, a * (1 if limb == "Hand" else .95), u, .3 * w, 22 * w if limb == "Hand" else 36 * w)
        if limb == "Hand":
            turn(f"Fingers.{side}", x=-10 * w)             # spread, palm first
    a = 2 * PI * t
    l, r = hit(t, 0), hit(t, .5)
    blow, side = l + r, l - r
    turn("Pelvis", z=8 * S(a), y=6 * C(a), x=-3 * blow, move=(.14 * side, 0, .14 - .34 * blow))
    turn("Spine", z=-7 * S(a), y=-5 * side, x=3 * blow)
    turn("Chest", z=-9 * S(a), y=-13 * side, x=9 * blow - 5)
    turn("Neck", z=5 * S(a), x=11 * (hit(t, .04) + hit(t, .54)) - 6)       # the head is thrown a moment later
    turn("Head", z=5 * S(a), y=10 * (hit(t, .06) - hit(t, .56)), x=13 * (hit(t, .07) + hit(t, .57)) - 10)
    turn("Jaw", x=9 * (hit(t, .05) + hit(t, .55)) - 8)


def charge(t):
    """Gallops at 15 studs a second: both hands hammer down, then both feet; the back folds and stretches."""
    T, duty = 28 / 60, .36
    reach = 15 * T * duty / 2
    for limb, side, at in (("Hand", "L", .05), ("Hand", "R", -.03), ("Foot", "L", .55), ("Foot", "R", .47)):
        a, u, w = gait(t + at, reach, 1.9 if limb == "Hand" else 1.0, duty)
        place(limb, side, a + (.2 if limb == "Hand" else .35), u, .2 * w, (24 if limb == "Hand" else 44) * w)
        if limb == "Hand":
            turn(f"Fingers.{side}", x=-12 * w)
    a = 2 * PI * t
    front, back = hit(t, -.01, .2), hit(t, .49, .16)
    out = C(a + .3)                                        # 1: stretched, the hands reach out; -1: folded, the feet come under
    turn("Pelvis", x=9 * out + 6 * front, y=3 * S(a), move=(0, .1 * out, .12 - .5 * front - .3 * back))
    turn("Spine", x=-12 * out + 4 * front); turn("Chest", x=-9 * out + 14 * front - 3, y=5 * S(a))
    turn("Neck", x=8 * out + 8 * hit(t, .03) - 14); turn("Head", x=8 * out + 12 * hit(t, .05) - 14, y=7 * S(2 * a), z=4 * S(a))
    turn("Jaw", x=14 + 8 * hit(t, .04))


def bump(t, a, b, soft=.05, off=None):
    k = lambda v: max(0, min(1, v)) ** 2 * (3 - 2 * max(0, min(1, v)))
    return k((t - a) / soft) * (1 - k((t - b) / (off or soft)))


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


def sleep(t):
    """Lies folded over its own hands in the lair; slow breath, now and then a finger or the head stirs."""
    b, stir = S(2 * PI * t), bump(t, .62, .7, .03)
    for s, m in (("L", 1), ("R", -1)):
        place("Hand", s, -.15 + .25 * m, .02, -.55, 0)
        place("Foot", s, .35, -.1, .15)
        turn(f"Fingers.{s}", x=-14 * abs(S(t * 45)) * stir if s == "R" else 0)
    turn("Pelvis", x=4, move=(0, -.1, -1.75 + .03 * b))
    turn("Spine", x=9 - 1.2 * b); turn("Chest", x=13 + 2 * b, z=4)
    turn("Neck", x=16 - b, z=10); turn("Head", x=12 - 2 * b, z=16 + 7 * stir, y=22 + 9 * stir)
    turn("Jaw", x=-14 + 2 * b)


def search(t):
    """Seizes the doors of a hiding place, tears them apart and pushes its head in."""
    seize, tear, look = bump(t, .0, .9, .14, .1), bump(t, .3, .9, .045, .1), bump(t, .42, .88, .06, .1)
    for s in "LR":
        place("Hand", s, 1.75 * seize - .55 * tear, 3.0 * seize - .2 * tear, -1.35 * seize + 2.1 * tear, -46 * seize)
        place("Foot", s)
        turn(f"Fingers.{s}", x=30 * seize)
    turn("Pelvis", x=-9 * seize, move=(0, .15 * seize - .5 * look, .1 * seize))
    turn("Spine", x=-9 * seize + 4 * look); turn("Chest", x=-9 * seize + 5 * look)
    turn("Neck", x=8 * seize - 10 * look, z=12 * look * S(t * 26)); turn("Head", x=8 * seize - 6 * look, z=16 * look * S(t * 26), y=14 * look * C(t * 21))
    turn("Jaw", x=-6 + 20 * look)


def catch(t):
    """Gathers itself low, rears up on its legs and falls on you with both hands."""
    crouch, up, down = bump(t, .0, .16, .1, .05), bump(t, .16, .42, .08, .05), bump(t, .43, .8, .05, .2)
    blow = 0 if t < .46 else math.exp(-(t - .46) / .07)
    shake = S(t * 95)
    for s, m in (("L", 1), ("R", -1)):
        place("Hand", s, -.35 * crouch + 2.3 * up + 1.6 * down, 5.2 * up + .75 * down + (.12 * shake * m) * down, .25 * crouch - .1 * up - .8 * down, 14 * up - 20 * down)
        place("Foot", s)
        turn(f"Fingers.{s}", x=-12 * up + 44 * down)
    turn("Pelvis", x=5 * crouch - 20 * up + 7 * down, move=(0, .3 * crouch - .25 * up - .85 * down, -.75 * crouch + .35 * up - .3 * down - .45 * blow))
    turn("Spine", x=5 * crouch - 16 * up + 5 * down); turn("Chest", x=6 * crouch - 24 * up + 6 * down + 12 * blow)
    turn("Neck", x=-10 * crouch + 12 * up - 10 * down); turn("Head", x=-12 * crouch + 18 * up - 14 * down + 16 * blow, y=10 * down * shake, z=7 * down * S(t * 60))
    turn("Jaw", x=-8 * crouch + 16 * up + 22 * down)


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


MOVES = {"Crawl": (crawl, .7, 30), "Charge": (charge, 28 / 60, 30), "Listen": (listen, 5, 15), "Sleep": (sleep, 4, 15), "Search": (search, 1.2, 30), "Catch": (catch, 1.2, 30)}
for n, (pose, seconds, _) in MOVES.items():
    write(n, pose, seconds)


def luau(path):
    """Every movement as turns about the joints, in the axes of the model in Roblox (x, y, z = -x, z, y of Blender)."""
    lines = ["--!strict", "-- Written by blender/01_ghost_and_tools/HunterRig/rig.py: change the movements there, not here.",
             "-- [movement].bones[bone]: per frame the x, y, z of its turn (a quaternion with w >= 0, in thousandths), about its joint and in the model's axes.",
             "-- move: the same for the pelvis, in thousandths of a stud. Crawl fits 10 studs a second, Charge 15.", "return {"]
    for n, (_, seconds, rate) in MOVES.items():
        act, step = bpy.data.actions[n], 60 // rate
        rig.animation_data.action = act
        if act.slots:
            rig.animation_data.action_slot = act.slots[0]
        turns, move = {}, []
        for f in range(0, round(seconds * 60) + 1, step):
            scene.frame_set(f)
            for p in rig.pose.bones:
                if p.name == "Root":
                    continue
                m = rest[p.name].to_quaternion()
                q = m @ p.matrix_basis.to_quaternion() @ m.inverted()
                q = q if q.w >= 0 else -q
                turns.setdefault(p.name, []).extend(round(1000 * v) for v in (-q.x, q.z, q.y))
                if p.name == "Pelvis":
                    v = m @ p.matrix_basis.to_translation()
                    move += [round(1000 * c) for c in (-v.x, v.z, v.y)]
        lines += [f"\t{n} = {{", f"\t\tseconds = {round(seconds, 4)},", f"\t\trate = {rate},", f'\t\tmove = "{" ".join(map(str, move))}",', "\t\tbones = {"]
        lines += [f'\t\t\t["{b}"] = "{" ".join(map(str, v))}",' for b, v in turns.items() if any(v)]
        lines += ["\t\t},", "\t},"]
    open(path, "w", newline="\n").write("\n".join(lines) + "\n}\n")
    print("LUAU", os.path.getsize(path) // 1024, "KB")


def slip(name, speed, limbs):
    """How far a planted hand or foot slides over the floor, and how deep anything goes into it."""
    act = bpy.data.actions[name]
    rig.animation_data.action = act
    if act.slots:
        rig.animation_data.action_slot = act.slots[0]
    far, deep = 0, {}
    track = {q: [] for q in limbs}
    for f in range(0, int(act.frame_range[1]) + 1, 2):
        scene.frame_set(f)
        e = body.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for v in e.data.vertices:
            if v.co.z < -.03:
                n = body.vertex_groups[max(v.groups, key=lambda g: g.weight).group].name
                deep[n] = min(deep.get(n, (0, 0)), (round(v.co.z, 2), f))
        for q in limbs:
            h = rig.pose.bones[q].head
            track[q].append((h.z, h.y - speed * f / 60))
    for q, T in track.items():
        floor = min(z for z, _ in T)
        for (z0, y0), (z1, y1) in zip(T, T[1:]):
            if speed and max(z0, z1) < floor + .02:
                far = max(far, abs(y1 - y0))
    print("FLOOR", name, "slips", round(far, 3), "studs a step, under the floor (depth, frame):", deep)

for p in rig.pose.bones:
    for c in list(p.constraints):
        p.constraints.remove(c)
    p.matrix_basis = Matrix()
for o in goal.values():
    bpy.data.objects.remove(o)
luau(os.path.join(HERE, "..", "..", "..", "src", "client", "HunterMoves.luau"))
for n in MOVES:
    slip(n, {"Crawl": 10, "Charge": 15}.get(n, 0), ("Hand.L", "Hand.R", "Foot.L", "Foot.R"))
for p in rig.pose.bones:
    p.matrix_basis = Matrix()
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
