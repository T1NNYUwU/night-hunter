"""The hunter, step 1: the heavy sculpt. A starved, blindfolded figure in rags that walks on its hands.

Nothing here bleeds and no flesh lies open: it has to stay under Roblox's "Restricted" label. The dread is in the shape and the pose.
blender -b --python-exit-code 1 --python body.py     writes blender/_src/ghost/flesh.blend (needs the MPFB add-on, so no --factory-startup)
The body, teeth and skin picture come from MakeHuman (CC0). Proportions, pose, rags and colours are ours.
Rest pose: 8 studs tall, facing -y. CRAWL says where each bone goes from there; the crawl is also the bind pose of the rig.
"""
import glob
import importlib
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "..", "_src")
RNG = np.random.default_rng(7)

# bone: rig bones it takes over | first and last of them, for its rest line | crawl head, crawl tail, crawl front | thickness. Left side; the right is mirrored
MIDDLE = {
    "Pelvis": (("root", "pelvis", "spine05"), ("spine05", "spine05"), (0, 2.55, 3.15), (0, 1.95, 3.95), (0, -.6, -1), .84),
    "Spine": (("spine04", "spine03"), ("spine04", "spine03"), (0, 1.95, 3.95), (0, .7, 4.85), (0, -.5, -1), .74),
    "Chest": (("spine02", "spine01", "clavicle", "shoulder01"), ("spine02", "spine01"), (0, .7, 4.85), (0, -.85, 4.95), (0, .05, -1), 1.0),
    "Neck": (("neck01",), ("neck01", "neck03"), (0, -.85, 4.95), (0, -2.0, 4.4), (0, -.35, -1), .8),
    "Head": (("head",), ("head", "head"), (0, -2.0, 4.4), (.14, -1.8, 5.5), (.1, -1, -.12), 1.1),
}
SIDE = {
    "UpperArm": (("upperarm01",), ("upperarm01", "upperarm02"), (.92, -.45, 4.75), (2.2, -.1, 3.8), (-.1, -1.3, -3), .74),
    "Forearm": (("lowerarm01",), ("lowerarm01", "lowerarm02"), (2.2, -.1, 3.8), (1.95, -1.75, .6), (-.1, -1, .5), .84),
    "Hand": (("wrist",), ("wrist", "wrist"), (1.95, -1.75, .6), (2.0, -2.45, .33), (0, .35, 1), 1.4),
    "Fingers": (("finger",), ("finger3-1", "finger3-3"), (2.0, -2.45, .33), (2.0, -3.6, .1), (0, .2, 1), 1.25),
    "Thigh": (("upperleg01",), ("upperleg01", "upperleg02"), (.55, 2.2, 3.35), (1.55, .65, 2.95), (.15, -1.2, 2.3), .8),
    "Shin": (("lowerleg01",), ("lowerleg01", "lowerleg02"), (1.55, .65, 2.95), (1.35, 2.15, .82), (.95, -1.5, -.2), .84),
    "Foot": (("foot",), ("foot", "toe1-1"), (1.35, 2.15, .82), (1.62, .95, .34), (0, .1, 1), 1.15),
}
CRAWL = dict(MIDDLE)
for n, b in SIDE.items():
    for s, m in ((".L", 1), (".R", -1)):
        CRAWL[n + s] = (tuple(q + s for q in b[0]), tuple(q + s for q in b[1])) + tuple(tuple(np.array(v) * (m, 1, 1)) for v in b[2:5]) + b[5:]
NAMES = list(CRAWL)
ALL = NAMES + ["Jaw"]
EXTRA = {"Jaw": ("Head", (0, 0, 0), (0, 0, 0))}


def frame(head, tail, front):
    a = np.array(tail, float) - head
    long = np.linalg.norm(a)
    a /= long
    f = np.array(front, float)
    f -= a * f.dot(a)
    f /= np.linalg.norm(f)
    return np.stack([np.cross(f, a), f, a], 1), long


def way(h0, t0, f0, h1, t1, f1, thick):
    """Affine map (3 x 4) from the rest bone to the crawl bone."""
    A, la = frame(h0, t0, f0)
    C, lc = frame(h1, t1, f1)
    L = C @ np.diag((thick, thick, lc / la)) @ A.T
    return np.concatenate([L, (np.array(h1) - L @ np.array(h0))[:, None]], 1)


def step(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bend(V, W, ways):
    M = np.einsum("vb,bij->vij", W, ways)
    return np.einsum("vij,vj->vi", M[:, :, :3], V) + M[:, :, 3]


def rough(V, scale, seed=0, octaves=3):
    return np.array([noise.fractal(Vector(p) * scale + Vector((seed * 17.3, seed * 5.1, 0)), 1, 2, octaves) for p in V])


rgb = lambda *c: (np.array(c) / 255) ** 2.2
SKIN, DIRT, CLOTH, WORN, BAND, HAIR = rgb(122, 120, 112), rgb(34, 30, 29), rgb(46, 33, 33), rgb(96, 80, 72), rgb(122, 106, 86), rgb(20, 17, 17)
one = lambda n, name: np.eye(len(ALL))[ALL.index(name)][None].repeat(n, 0)


def human():
    """The MakeHuman figure: points, triangles, place on the skin picture, weights of our bones, rest line of each, teeth."""
    S = "bl_ext.user_default.mpfb.services."
    Human = importlib.import_module(S + "humanservice").HumanService
    Target = importlib.import_module(S + "targetservice").TargetService
    data = importlib.import_module(S + "locationservice").LocationService.get_user_data()
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    macro = Target.get_default_macro_info_dict()
    macro.update(gender=1.0, age=.95, muscle=.85, weight=.0, proportions=.35)
    macro["race"] = {"asian": .4, "caucasian": .4, "african": .2}
    body = Human.create_human(macro_detail_dict=macro, feet_on_ground=True)
    shape = {"head-fat-decr": 1, "head-age-incr": .8, "neck-scale-horiz-decr": .5, "neck-scale-vert-incr": .5}
    for s in "lr":
        shape.update({s + "-cheek-volume-decr": 1, s + "-cheek-inner-decr": 1, s + "-cheek-bones-incr": .8, s + "-ear-scale-incr": 1, s + "-ear-scale-vert-incr": .8, s + "-ear-wing-incr": .8, s + "-ear-shape-pointed": .35})
    for n, w in shape.items():
        Target.load_target(body, Target.target_full_path(n), weight=w, name=n)
    rig = Human.add_builtin_rig(body, "default")
    teeth = Human.add_mhclo_asset(glob.glob(os.path.join(data, "teeth", "teeth_base", "*.mhclo"))[0], body, asset_type="Teeth", subdiv_levels=0, material_type="MAKESKIN")
    line = {b.name: (np.array(rig.matrix_world @ b.head_local), np.array(rig.matrix_world @ b.tail_local)) for b in rig.data.bones}
    lead = {m: n for n, b in CRAWL.items() for m in b[0]} | {"jaw": "Jaw"}
    def ours(b):
        while b:
            for s in (b.name, b.name.replace("-", ".").split(".")[0].rstrip("0123456789") + b.name[-2:], b.name.split(".")[0]):
                if s in lead:
                    return lead[s]
            b = b.parent
        return "Pelvis"
    group = {b.name: ALL.index(ours(b)) for b in rig.data.bones}
    print("BONES", {n: [b for b, i in group.items() if i == k][:7] for k, n in enumerate(ALL) if not n.endswith(".R")})
    digit = {f"finger{k}-{j}{s}": i for i, (k, j, s) in enumerate((k, j, s) for s in (".L", ".R") for k in range(1, 6) for j in range(1, 4))}
    out = []
    for o, level in ((body, 2), (teeth, 0)):
        for m in list(o.modifiers):
            if m.type in ("ARMATURE", "SUBSURF"):
                o.modifiers.remove(m)
        if level:
            m = o.modifiers.new("Fine", "SUBSURF"); m.levels = level
        e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()); me = e.to_mesh(); me.calc_loop_triangles()
        M = np.array(o.matrix_world)
        V = np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3]
        F = np.array([t.vertices[:] for t in me.loop_triangles])
        uv = me.uv_layers[0].data
        U = np.array([[uv[l].uv[:] for l in t.loops] for t in me.loop_triangles])
        W, Q = np.zeros((len(V), len(ALL))), np.zeros((len(V), 30))
        single = {g.index: digit[g.name] for g in o.vertex_groups if g.name in digit}
        names = {g.index: group[g.name] for g in o.vertex_groups if g.name in group}
        for v in me.vertices:
            for g in v.groups:
                if g.group in names:
                    W[v.index, names[g.group]] += g.weight
                if g.group in single:
                    Q[v.index, single[g.group]] += g.weight
        W[W.sum(1) == 0, ALL.index("Head")] = 1
        out.append((V, F, U, W / W.sum(1, keepdims=True), Q / W.sum(1, keepdims=True)))
        e.to_mesh_clear()
    k = 8 / out[0][0][:, 2].max()
    for V, *_ in out:
        V *= k
    line = {n: (a * k, b * k) for n, (a, b) in line.items()}
    skin = bpy.data.images.load(glob.glob(os.path.join(data, "skins", "old_caucasian_male", "*.png"))[0])
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    return out, line, skin


def material(name, image=None):
    """The point colour with fine dirt; for the body also the skin picture, drained of its warmth. Dry all over: nothing on it is wet."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    def node(kind, **k):
        n = N.new("ShaderNode" + kind)
        for a, v in k.items():
            setattr(n, a, v)
        return n
    def mix(way, f, a, c):
        n = node("Mix", data_type="RGBA", blend_type=way)
        for i, v in ((0, f), (6, a), (7, c)):
            if hasattr(v, "node"):
                L.new(v, n.inputs[i])
            else:
                n.inputs[i].default_value = v if i == 0 else (*v, 1)
        return n.outputs[2]
    def ramp(source, lo, hi, a, c):
        r = node("ValToRGB"); e = r.color_ramp.elements
        e[0].position, e[1].position, e[0].color, e[1].color = lo, hi, (*a, 1), (*c, 1)
        L.new(source, r.inputs[0])
        return r.outputs[0]
    p = node("TexCoord").outputs["Object"]
    def cloud(scale, detail=6, bent=0.0, stretch=None):
        t = node("TexNoise"); t.inputs["Scale"].default_value, t.inputs["Detail"].default_value, t.inputs["Distortion"].default_value = scale, detail, bent
        if stretch:
            g = node("Mapping"); g.inputs["Scale"].default_value = stretch; L.new(p, g.inputs[0]); L.new(g.outputs[0], t.inputs[0])
        else:
            L.new(p, t.inputs[0])
        return t.outputs[0]
    col = node("VertexColor", layer_name="Col").outputs[0]
    if image:
        h = node("HueSaturation"); h.inputs["Saturation"].default_value, h.inputs["Value"].default_value = .3, 1.25
        L.new(node("TexImage", image=image).outputs[0], h.inputs["Color"])
        col = mix("MULTIPLY", 1, h.outputs[0], col)
        col = mix("MULTIPLY", .8, col, ramp(cloud(1.3, 7), .36, .6, (.36, .33, .35), (1.05, 1.05, 1.0)))
        relief, depth = cloud(26, 5), .012
    else:
        col = mix("MULTIPLY", .8, col, ramp(cloud(3, 8), .35, .62, (.42, .4, .4), (1.2, 1.15, 1.1)))
        relief, depth = cloud(3, 6, .4, (14, 5, 9)), .03
    u = node("Bump"); u.inputs["Strength"].default_value = .5; u.inputs["Distance"].default_value = depth
    L.new(relief, u.inputs["Height"]); L.new(u.outputs[0], b.inputs["Normal"])
    L.new(col, b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = .62 if image else .9
    return mat


def make(name, V, F, C, W, mat, U=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(V.tolist(), [], F.tolist())
    a = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel())
    if U is not None:
        me.uv_layers.new(name="UVMap").data.foreach_set("uv", U.astype(np.float32).ravel())
    me.materials.append(mat)
    me.shade_smooth()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    for i in np.flatnonzero(W.max(0) > .01):
        me.attributes.new("w_" + ALL[i], "FLOAT", "POINT").data.foreach_set("value", W[:, i].astype(np.float32))
    return o


class Soup:
    """Many small made pieces in one mesh: points, triangles, colours, weights."""
    def __init__(self):
        self.V, self.F, self.C, self.W, self.n = [], [], [], [], 0

    def add(self, V, F, C, W):
        V = np.asarray(V, float)
        self.V.append(V); self.F.append(np.asarray(F) + self.n); self.C.append(np.broadcast_to(C, (len(V), 3))); self.W.append(np.broadcast_to(W, (len(V), len(ALL)))); self.n += len(V)

    def tube(self, P, R, C, W, sides=8, flat=1.0):
        """Round the line P with radii R; flat < 1 makes a strip of it. C and W: one, or one for each point of P."""
        P, k = np.asarray(P, float), len(P)
        R = np.broadcast_to(R, k)
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
        a = np.array((.3, .9, .2)); A = np.cross(T, a); A /= np.linalg.norm(A, axis=1)[:, None] + 1e-9; B = np.cross(T, A)
        t = np.linspace(0, 2 * math.pi, sides, endpoint=False)
        V = (P[:, None] + R[:, None, None] * (np.cos(t)[None, :, None] * A[:, None] + flat * np.sin(t)[None, :, None] * B[:, None])).reshape(-1, 3)
        F = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(k - 1) for j in range(sides)]
        F = [q for a, b, c, d in F for q in ((a, b, c), (a, c, d))]
        V = np.concatenate([V, P[[0, -1]]]); e = k * sides
        F += [(e, (j + 1) % sides, j) for j in range(sides)] + [(e + 1, e - sides + j, e - sides + (j + 1) % sides) for j in range(sides)]
        each = lambda q: np.concatenate([np.repeat(q, sides, 0), q[[0, -1]]]) if np.ndim(q) == 2 and len(q) == k else q
        self.add(V, F, each(C), each(W))

    def lump(self, at, r, C, W, seed, squash=(1, 1, 1), bumps=.35):
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
        V = np.array([v.co for v in bm.verts]); F = [[v.index for v in f.verts] for f in bm.faces]; bm.free()
        V = V * (1 + bumps * rough(V, 1.6, seed))[:, None] * squash * r + at
        self.add(V, F, C, W)

    def make(self, name, mat):
        return make(name, np.concatenate(self.V), np.concatenate(self.F), np.concatenate(self.C), np.concatenate(self.W), mat)


def normals(V, F):
    n = np.zeros_like(V)
    f = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for i in range(3):
        np.add.at(n, F[:, i], f)
    return n / (np.linalg.norm(n, axis=1)[:, None] + 1e-12)


def build():
    (body, teeth), line, picture = human()
    V, F, U, W, Q = body
    TEETH = teeth[0][:, 2].mean()
    at = lambda *n: sum(W[:, ALL.index(k)] for k in n)
    # rest line and front of each of our bones
    ways, back_of = [], {}
    for s in ".L", ".R":
        palm = np.cross(line["finger2-1" + s][0] - line["finger5-1" + s][0], line["finger3-1" + s][0] - line["wrist" + s][0]) * (1 if s == ".L" else -1)
        back_of[s] = palm / np.linalg.norm(palm)
        if back_of[s][2] < 0:
            back_of[s] = -back_of[s]
    for n, (_, (a, b), h, t, f, thick) in CRAWL.items():
        front = back_of[n[-2:]] if n[:-2] in ("Forearm", "Hand", "Fingers") else (0, 0, 1) if n[:-2] == "Foot" else (0, -1, 0)
        ways.append(way(line[a][0], line["finger3-1" + n[-2:]][0] if n[:-2] == "Hand" else line[b][1], front, h, t, f, thick))
    head = ways[NAMES.index("Head")]
    # long fingers, arched like the legs of a spider, tips on the floor
    claws = []
    for s, m in ((".L", 1), (".R", -1)):
        hand = ways[NAMES.index("Hand" + s)]
        for k, turn, long in ((1, 42, .75), (2, 13, 1.12), (3, 2, 1.25), (4, -9, 1.15), (5, -22, .95)):
            bones = [line[f"finger{k}-{j}{s}"] for j in (1, 2, 3)]
            a = math.radians(turn) * m
            d = np.array((-math.sin(a), -math.cos(a), 0))
            p = [bones[0][0] @ hand[:, :3].T + hand[:, 3]]
            z = p[0][2]
            for part, h in ((.4, z + .17), (.34, z * .75), (.3, .05)):
                p.append(np.array((*(p[-1] + d * long * part)[:2], h)))
            for (h, t), a, b in zip(bones, p, p[1:]):
                up = np.cross(np.cross(b - a, (0, 0, 1)), b - a)
                claws.append(way(h, t, back_of[s], a, b, up, 1.25))
    ways = np.stack(ways + [head] + claws)
    fine = np.concatenate([W.copy(), Q], 1)
    for i in (NAMES.index("Fingers.L"), NAMES.index("Fingers.R")):
        fine[:, i] = 0
    hinge = line["jaw"][0]
    open_ = np.array(Matrix.Rotation(math.radians(25), 3, "X"))
    def jaw(P, w):
        k = w[:, ALL.index("Jaw")][:, None]
        return P * (1 - k) + ((P - hinge) @ open_.T + hinge) * k
    put = lambda P: np.asarray(P, float) @ head[:, :3].T + head[:, 3]
    EXTRA["Jaw"] = ("Head", tuple(put(hinge)), tuple(put((line["jaw"][1] - hinge) @ open_.T + hinge)))

    # a lower skull; ears that have grown from listening
    x, y, z = V.T
    eye = (line["eye.L"][0] + line["eye.R"][0]) / 2
    V = V.copy()
    V[:, 2] = np.where((z > eye[2]) & (at("Head") > .5), eye[2] + (z - eye[2]) * .8, z)
    crown = (at("Head") > .6) & (V[:, 2] > eye[2] + .22) & (V[:, 2] < eye[2] + .3)
    half = np.abs(V[crown, 0]).max(); middle = (V[crown, 1].max() + V[crown, 1].min()) / 2
    ear = at("Head") * step(np.abs(x), half - .015, half + .05) * step(z, eye[2] - .42, eye[2] - .3) * (z < eye[2] + .3)
    for m in (-1, 1):
        q = np.array((m * half, V[(ear > .5) & (m * x > 0)][:, 1].min(), eye[2] - .1))
        V = V + (V - q) * (.8, .45, .45) * (ear * (m * x > 0))[:, None]

    # starved: ribs and hip bones under the skin, belly fallen in, a row of spine bones
    n = normals(V, F)
    x, y, z = V.T
    trunk = at("Pelvis", "Spine", "Chest")
    z0, z1 = line["spine03"][0][2], line["spine01"][1][2]
    V0 = V
    ribs = trunk * step(z, z0 - .1, z0 + .3) * step(-z, -z1 + .05, -z1 + .5) * step(np.abs(x), .06, .25)
    V = V + n * (ribs * .05 * np.sin((z + .45 * np.abs(x) + np.where(n[:, 1] > 0, .25, 0) * np.abs(x)) * 2 * math.pi / .2))[:, None]
    belly = trunk * np.exp(-((z - z0 + .25) / .42) ** 2) * (n[:, 1] < .2)
    V = V - n * (belly * .13)[:, None]
    for b in ("UpperArm", "Forearm", "Thigh", "Shin", "Neck"):         # sinews stand out along the bones
        for s in (".L", ".R") if b != "Neck" else ("",):
            q = CRAWL[b + s][1]; h, t = line[q[0]][0], line[q[1]][1]
            c, long = frame(h, t, (0, -1, 0)); d = (V - h) @ c
            a = np.arctan2(d[:, 0], d[:, 1])
            V = V + n * (at(b + s) * .02 * np.sin(6 * a + 2.5 * d[:, 2] / long * 3) * np.sin(np.clip(d[:, 2] / long, 0, 1) * math.pi))[:, None]
    knobs = at("Pelvis", "Spine", "Chest", "Neck") * np.exp(-(x / .07) ** 2) * (n[:, 1] > .3)
    V = V + np.array((0, 1, 0)) * (knobs * (.035 + .05 * np.clip(np.sin(z * 2 * math.pi / .24), 0, 1)))[:, None]
    smooth = bend(jaw(V0, W), fine, ways)
    B = bend(jaw(V, W), fine, ways)
    n = normals(smooth, F)
    tips = np.clip(at("Fingers.L", "Fingers.R") * 1.1 + at("Hand.L", "Hand.R") * .55 + at("Foot.L", "Foot.R") * .7, 0, 1)
    dirt = np.clip(tips + .9 * step(-B[:, 2], -.9, -.1) + .4 * np.clip(rough(B, .9, 3), 0, 1), 0, .93)[:, None]
    C = (SKIN * 1.45) * (1 - dirt) + DIRT * dirt
    lips = V[(np.abs(x) < .1) & (at("Jaw") > .3), 1].min()
    maw = (at("Head", "Jaw") > .8) & (np.abs(x) < .115) & (np.abs(z - TEETH) < .15) & (y > lips + .1) & (y < .12)
    C = np.where(maw[:, None], rgb(16, 9, 9), C)
    parts = [make("Body", B, F, C, W, material("skin", picture), U)]
    TV, TF, _, TW, _ = teeth
    cloth = material("made")
    parts.append(make("Teeth", bend(jaw(TV, TW), np.pad(TW, ((0, 0), (0, 30))), ways), TF, np.broadcast_to(rgb(190, 170, 128), (len(TV), 3)), TW, cloth))

    soup = Soup()
    def sheet(mask, off, colour, seed, folds=.035, thick=.03, calm=0):
        """A rag cut from the shape of the body, standing off it."""
        f = F[mask[F].all(1)]
        top = np.arange(len(V))                              # crumbs off: only the large pieces stay
        for _ in range(400):
            q = top.copy(); m = np.minimum.reduce([q[f[:, 0]], q[f[:, 1]], q[f[:, 2]]])
            for i in range(3):
                np.minimum.at(top, f[:, i], m)
            if (q == top).all():
                break
        size = np.bincount(top[f[:, 0]], minlength=len(V))
        f = f[size[top[f[:, 0]]] > 3000]
        used = np.unique(f); new = np.zeros(len(V), int); new[used] = np.arange(len(used)); f = new[f]
        P, N, w = smooth[used], n[used], W[used]
        P = P + N * (off + folds * (1 + np.sin(rough(P, .9, seed) * 9)) * .5)[:, None]
        for _ in range(calm):                                # hangs over the hollows instead of lining them
            q = np.zeros_like(P); k = np.zeros(len(P))
            for i, j in ((0, 1), (1, 2), (2, 0)):
                np.add.at(q, f[:, i], P[f[:, j]]); np.add.at(k, f[:, i], 1)
            q = q / np.maximum(k, 1)[:, None]
            P = np.where((((q - P) * N).sum(1) > 0)[:, None], q, P * .8 + q * .2)
        m = len(P)
        e = {}
        for a, b, c in f:
            for q in ((a, b), (b, c), (c, a)):
                e[q] = 1
        rim = [q for q in e if (q[1], q[0]) not in e]
        G = np.concatenate([f, f[:, ::-1] + m, [(b, a, a + m) for a, b in rim], [(b, a + m, b + m) for a, b in rim]])
        near = np.zeros(m); near[np.unique(rim)] = 1
        for _ in range(4):
            q = near.copy(); np.maximum.at(q, f[:, 0], near[f[:, 1]] * .75); np.maximum.at(q, f[:, 1], near[f[:, 2]] * .75); np.maximum.at(q, f[:, 2], near[f[:, 0]] * .75); near = q
        c = colour * (1 - near[:, None]) + WORN * .7 * near[:, None]
        soup.add(np.concatenate([P, P - N * thick]), G, np.concatenate([c, c * .6]), np.concatenate([w, w]))
        return used[np.unique(rim)]
    r1 = rough(V, 1.6, 12, 5)
    zc, zh = line["spine01"][1][2], line["spine05"][0][2]
    shirt = (trunk + at("UpperArm.L", "UpperArm.R", "Thigh.L", "Thigh.R") > .6) & (z < zc - .02 + .1 * r1) & (z > z0 + .15 + .55 * r1) & ((at("UpperArm.L", "UpperArm.R") < .62 + .5 * r1)) & (r1 < .34)
    breech = (at("Pelvis", "Spine", "Thigh.L", "Thigh.R") > .55) & (z < zh + .5 + .1 * r1) & (z > zh - 1.6 + .5 * r1 + .7 * (x > 0)) & (at("Shin.L", "Shin.R") < .5)
    hems = [sheet(shirt, .075, CLOTH, 4), sheet(breech, .05, CLOTH * .75, 9, .03, calm=60)]
    for rim, count, size in ((hems[0], 46, 1.15), (hems[1], 30, .7)):                 # torn ends hang down
        low = rim[n[rim, 2] < .55]
        for i in RNG.choice(low, min(count, len(low)), replace=False):
            long = RNG.uniform(.3, 1.0) * size
            t = np.linspace(0, 1, 8)[:, None]
            P = B[i] + n[i] * .06 + np.concatenate([t ** 1.5 * RNG.normal(0, .13, 2) * long + .03 * np.sin(t * 8 + i), -t * long], 1)
            soup.tube(P, RNG.uniform(.08, .2) * (1 - .82 * t[:, 0] ** 1.5) * (1 + .1 * np.sin(t[:, 0] * 17 + i)), CLOTH * (1 - .4 * t) + WORN * .25 * t, W[i], 8, .14)

    # the blindfold: strips wound round the head over the eyes, knotted behind
    x, y, z = V.T
    near = (at("Head") > .6) & (np.abs(z - eye[2]) < .5) & (np.abs(x) < half + .01)
    ring = np.linspace(0, 2 * math.pi, 40, endpoint=False)
    def round_(level, lean, lift):
        out = []
        for a in ring:
            d = np.array((math.sin(a), -math.cos(a)))
            h = eye[2] + level + lean * d[0] + .1 * max(0, d[1])
            m = near & (np.abs(z - h) < .05)
            o = V[m][:, :2] - (0, middle)
            s = o @ d
            out.append((*(d * (s.max() + lift) + (0, middle)), h))
        return np.array(out)
    for k, (level, lean, lift) in enumerate(((-.03, .02, .008), (.07, -.05, .016), (.02, .07, .03))):
        R = round_(level, lean, lift)
        R = (R + np.roll(R, 1, 0) + np.roll(R, -1, 0)) / 3
        R = np.concatenate([R, R[:2]])
        m = len(R); up = np.array((0, 0, .075)); q = R[:, :2] - R[:, :2].mean(0); out = np.concatenate([q / np.linalg.norm(q, axis=1)[:, None], np.zeros((m, 1))], 1)
        wave = (.012 * np.sin(np.arange(m) * 1.3 + k))[:, None]
        P = np.concatenate([R + up + wave * up / .075, R + out * .022, R - up + wave * up / .075, R - up - out * .035, R + up - out * .035])
        G = [(j * m + i, ((j + 1) % 5) * m + i, ((j + 1) % 5) * m + i + 1, j * m + i + 1) for j in range(5) for i in range(m - 1)]
        G = [t for a, b, c, d in G for t in ((a, b, c), (a, c, d))]
        soup.add(put(P), G, BAND * (.62 + .1 * k), one(1, "Head")[0])
    knot = R[len(ring) // 2]
    soup.lump(put(knot + (0, .04, 0)), .1, BAND * .7, one(1, "Head")[0], 3, bumps=.25)
    for s in (-1, 1):
        t = np.linspace(0, 1, 9)[:, None]
        soup.tube(put(knot + (0, .05, 0)) + np.concatenate([s * (.05 + .22 * t), .1 * np.sin(t * 5), .05 * np.sin(t * 3) - (.75 + .2 * s) * t ** 1.4], 1), .075 * (1 - .4 * t[:, 0]), BAND * (.75 - .3 * t), one(1, "Head")[0], 8, .25)
    # thin, long hair, hanging straight down as it bows its head
    scalp = np.flatnonzero((at("Head") > .9) & (V[:, 2] > eye[2] + .16) & (V[:, 2] < eye[2] + .5))
    mid = put((0, middle, eye[2] + .05))
    for i in RNG.choice(scalp, 150, replace=False):
        a = math.atan2(V[i, 0], -(V[i, 1] - middle))
        if abs(a) < .8 and not (abs(a) > .55 and RNG.random() < .4):                # the face stays free
            continue
        k, long = 13, RNG.uniform(.8, 2.0) * (.75 if abs(a) < .75 else 1)
        P = [B[i] + n[i] * .01]
        for j in range(1, k):
            q = P[-1] + np.array((RNG.normal(0, .012), RNG.normal(0, .012), -long / (k - 1)))
            o = (q - mid) / (.49, .62, .6); d = np.linalg.norm(o)
            P.append(mid + (q - mid) / d if d < 1 else q)
        t = np.linspace(0, 1, k)
        soup.tube(np.array(P), RNG.uniform(.024, .042) * (1.1 - .75 * t), HAIR * RNG.uniform(.7, 1.8), one(1, "Head")[0], 6, .55)
    # the same strips round the wrists it walks on
    for s in ".L", ".R":
        a, b = (np.array(CRAWL["Forearm" + s][k]) for k in (2, 3))
        c, _ = frame(a, b, CRAWL["Forearm" + s][4])
        for k in range(11 if s == ".L" else 6):
            t = .62 + .024 * k; m = (at("Forearm" + s) > .5) & (np.abs((B - a) @ c[:, 2] / np.linalg.norm(b - a) - t) < .02)
            mid = B[m].mean(0); q = np.linspace(0, 2 * math.pi, 21)
            rad = [(((B[m] - mid) @ (math.cos(w) * c[:, 0] + math.sin(w) * c[:, 1])).max() + .02) for w in q]
            P = mid + np.array([(math.cos(w) * c[:, 0] + math.sin(w) * c[:, 1]) * r + c[:, 2] * .05 * math.sin(w + k * .7) for w, r in zip(q, rad)])
            soup.tube(P, .045, BAND * (.45 + .07 * (k % 3)), W[m][0], 6, .9)
    parts.append(soup.make("Rags", cloth))
    bpy.context.scene["bones"] = __import__("json").dumps({**{n: (("" if n == "Pelvis" else {"Spine": "Pelvis", "Chest": "Spine", "Neck": "Chest", "Head": "Neck", "UpperArm": "Chest", "Forearm": "UpperArm", "Hand": "Forearm", "Fingers": "Hand", "Thigh": "Pelvis", "Shin": "Thigh", "Foot": "Shin"}[n.split(".")[0]] + (n[-2:] if n.split(".")[0] in ("Forearm", "Hand", "Fingers", "Shin", "Foot") else "")), [float(q) for q in b[2]], [float(q) for q in b[3]]) for n, b in CRAWL.items()}, "Jaw": ("Head", *[[float(q) for q in p] for p in EXTRA["Jaw"][1:]])})
    return parts


if __name__ == "__main__":
    parts = build()
    os.makedirs(os.path.join(SRC, "ghost"), exist_ok=True)
    for o in parts:
        V = np.array([v.co for v in o.data.vertices]); print("PART", o.name, len(V), len(o.data.polygons), V.min(0).round(2), V.max(0).round(2))
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "ghost", "flesh.blend"))
