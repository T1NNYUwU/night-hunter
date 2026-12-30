"""Pieces made from ready models with a free licence (CC0, blender/_src): sized for the game, thinned, toned to the house, joined.

a = Adopt("chair")
a.take("gallinera_chair", h=3.5, faces=4000)       size: k = factor, or w / d / h in studs (one of them: the rest follow)
a.save()
The carving stays in the normal map. Glass and lamps become parts of their own. Flames are left out: the game makes them,
and their feet are kept in the object's FlameTips.
"""
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import budget
import kit
from kit import move, turn, ring, arch, curve

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "_src", "polyhaven")
STUD = 3.0                                             # studs in a metre


class Adopt:
    def __init__(self, name):
        self.name, self.meshes, self.tips = name, {}, []       # (part, material name) -> objects
        self.now, self.pivots = name, {name: (0, 0, 0)}
        self.panes = "Glass"                           # name of the see-through part
        self.here = os.path.dirname(os.path.abspath(os.sys.argv[os.sys.argv.index("--python") + 1]))
        bpy.ops.wm.read_factory_settings(use_empty=True)

    def take(self, source, k=None, w=None, d=None, h=None, at=(0, 0, 0), spin=0, tilt=0, roll=0, faces=5000, only=None, skip=(), tone=(.8, .85), cut=None, whole=False, drop=(), lamps=None, swap=None, hinge=None, bare=False, split=None, warp=None, weld=False):
        """at: where the middle of its foot goes. only / skip: parts by name. tone: brightness and saturation. cut: z below which it is taken off (source size, 0 to 1).
        whole: size and place it as if every part of the model were taken. drop: materials left out. lamps(size, faces) picks loose pieces that shine.
        swap: {material: kit picture} puts our own picture there. hinge: the part of the model whose origin becomes the pivot of the open part().
        bare: leaves the model's own candles out and prints where they stood (put the kit's candle there).
        split: (part, pivot, pick) puts the faces whose middle pick() accepts, in their final place, into a part of their own.
        split may go on with seams (bend, axis, where): clean cuts where co[axis] - bend(co) = where. bend must not depend on that axis.
        weld: joins points that a glb keeps apart, or thinning tears the skin.
        warp(co): moves every point, last of all. tone may be a function (colour, occlusion/roughness/metal) -> colour;
        it then gets the sheen of the kit's own brass (full metal is dead in a room lit by candles)."""
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(SRC, source) if source.endswith("glb") else os.path.join(SRC, source, source + ".gltf"))
        new = [o for o in bpy.data.objects if o not in before]
        objs = [o for o in new if o.type == "MESH" and (not only or any(q in o.name for q in only)) and not any(q in o.name for q in skip)]
        pin = next((o.matrix_world.translation.copy() for o in new if hinge and hinge in o.name), None)
        parts, every = [], [o.matrix_world @ v.co for o in new if o.type == "MESH" for v in o.data.vertices] if whole else None
        for o in objs:
            me = o.data.copy()
            me.transform(o.matrix_world)
            for i, m in enumerate(me.materials):
                if any(q in m.name for q in drop):
                    continue
                b = me.copy()
                bm = bmesh.new()
                bm.from_mesh(b)
                bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != i], context="FACES")
                for f in bm.faces:
                    f.material_index = 0
                if weld:
                    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
                if bm.faces:
                    parts.append((m, bm))
        for o in new:
            bpy.data.objects.remove(o)
        way = Matrix.Rotation(math.radians(spin), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X") @ Matrix.Rotation(math.radians(roll), 4, "Y")
        P = np.array([way @ q for q in every] if whole else [way @ v.co for m, bm in parts if "flame" not in m.name for v in bm.verts])
        lo, hi = P.min(0), P.max(0)
        if cut:
            z = lo[2] + (hi[2] - lo[2]) * cut
            for m, bm in parts:
                bm.transform(way)
                g = bm.verts[:] + bm.edges[:] + bm.faces[:]
                bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, z), plane_no=(0, 0, 1), clear_inner=True)
            way = Matrix.Identity(4)
            P = np.array([v.co for m, bm in parts for v in bm.verts])
            lo, hi = P.min(0), P.max(0)
        dims = hi - lo
        want = [v / q if v else None for v, q in zip((w, d, h), dims)]
        one = k or next(v for v in (want[2], want[0], want[1]) if v)
        S = Matrix.Diagonal([v or one for v in want] + [1])
        M = Matrix.Translation(at) @ S @ Matrix.Translation((-(lo[0] + hi[0]) / 2, -(lo[1] + hi[1]) / 2, -lo[2])) @ way
        if pin:
            self.pivots[self.now] = tuple(M @ pin)
        if bare:
            self.snuff([bm for m, bm in parts if "flame" not in m.name], M)
        solid = sum(len(f.verts) - 2 for m, bm in parts if not self.kind(m) for f in bm.faces)
        pieces = []
        for m, bm in parts:
            bm.transform(M)
            if split:
                self.pivots[split[0]] = split[1]
                for bend, axis, where in split[3:]:         # cut along the seam first, so that both sides share a clean edge
                    for v in bm.verts:
                        v.co[axis] -= bend(v.co)
                    n = [0, 0, 0]
                    n[axis] = 1
                    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=[where * q for q in n], plane_no=n)
                    for v in bm.verts:
                        v.co[axis] += bend(v.co)
                other = bm.copy()
                for b, keep in ((bm, False), (other, True)):
                    bmesh.ops.delete(b, geom=[f for f in b.faces if bool(split[2](f.calc_center_median())) != keep], context="FACES")
                print("SPLIT", len(bm.faces), len(other.faces))
                pieces.append((m, other, split[0]))
            pieces.append((m, bm, self.now))
        for m, bm, now in pieces:
            if warp:
                for v in bm.verts:
                    v.co = warp(v.co)
            kind = self.kind(m)
            if kind == "flame":
                seen = set()
                for v in bm.verts:                     # each loose piece is one flame
                    if v in seen:
                        continue
                    todo, group = [v], []
                    seen.add(v)
                    while todo:
                        q = todo.pop()
                        group.append(q.co)
                        for e in q.link_edges:
                            r = e.other_vert(q)
                            if r not in seen:
                                seen.add(r)
                                todo.append(r)
                    c = sum(group, Vector()) / len(group)
                    foot = Vector((c.x, c.y, min(q.z for q in group)))
                    if all((foot - t).length > .1 for t in self.tips):
                        self.tips.append(foot)
                continue
            if lamps:
                self.shine(bm, lamps)
            for key, own in (swap or {}).items():
                if key in m.name:
                    uv = bm.loops.layers.uv.active
                    U = np.array([c[uv].uv for f in bm.faces for c in f.loops])
                    for f in bm.faces:
                        for c in f.loops:
                            c[uv].uv = [(c[uv].uv[q] - U[:, q].min()) / np.ptp(U[:, q]) for q in (0, 1)]
            n = sum(len(f.verts) - 2 for f in bm.faces)
            me = bpy.data.meshes.new(m.name)
            bm.to_mesh(me)
            o = bpy.data.objects.new(m.name, me)
            bpy.context.scene.collection.objects.link(o)
            ratio = min(1, faces / solid) if not kind else min(1, max(.15, 600 / n))
            if split and now == split[0]:
                ratio = min(1, ratio * 3)              # the small part is looked at from close by
            if ratio < 1:
                mod = o.modifiers.new("Thin", "DECIMATE")
                mod.ratio, mod.use_collapse_triangulate = ratio, True
                if split:                              # the seam keeps its points, or the two sides would drift apart
                    edge = {i for e in bm.edges if e.is_boundary for i in (e.verts[0].index, e.verts[1].index)}
                    g = o.vertex_groups.new(name="Free")
                    g.add([v.index for v in me.vertices if v.index not in edge], 1, "REPLACE")
                    mod.vertex_group, mod.vertex_group_factor = g.name, 10
                me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
                o.modifiers.clear()
                o.data = me
            o.data.materials.clear()
            o.data.materials.append({"glass": self.glass, "lamp": self.lamp}[kind]() if kind else next((self.own(v) for q, v in (swap or {}).items() if q in m.name), None) or self.stuff(m, tone))
            self.meshes.setdefault((now, kind or m.name.split(".")[0]), []).append(o)

    def snuff(self, meshes, M):
        """Takes the candles (tall thin loose pieces) and their wicks out."""
        loose = []
        for bm in meshes:
            seen = set()
            for v in bm.verts:
                if v in seen:
                    continue
                todo, group = [v], [v]
                seen.add(v)
                while todo:
                    for e in todo.pop().link_edges:
                        for r in e.verts:
                            if r not in seen:
                                seen.add(r)
                                todo.append(r)
                                group.append(r)
                P = np.array([M @ q.co for q in group])
                loose.append((bm, group, P.min(0), P.max(0)))
        sticks = [(lo, hi) for _, g, lo, hi in loose if len(g) > 60 and hi[2] - lo[2] > 5 * max(hi[:2] - lo[:2])]
        gone = {}
        for bm, g, lo, hi in loose:
            for a, b in sticks:
                if np.linalg.norm((lo + hi - a - b)[:2]) / 2 < max(b[:2] - a[:2]) and lo[2] >= a[2] - 1e-4 and hi[2] > b[2] - .1 * (b[2] - a[2]):
                    gone.setdefault(bm, []).extend(g)
                    break
        for bm, g in gone.items():
            bmesh.ops.delete(bm, geom=list(set(g)), context="VERTS")
        for a, b in sticks:
            print("CANDLE %.3f, %.3f, %.3f, h %.3f r %.3f" % ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, a[2], b[2] - a[2], (b[0] - a[0]) / 2))

    def shine(self, bm, lamps):
        """Moves the loose pieces that lamps() picks into the part that glows."""
        seen, pick = set(), []
        for f in bm.faces:
            if f in seen:
                continue
            todo, group = [f], []
            seen.add(f)
            while todo:
                q = todo.pop()
                group.append(q)
                for v in q.verts:
                    for r in v.link_faces:
                        if r not in seen:
                            seen.add(r)
                            todo.append(r)
            if lamps(np.ptp([v.co for q in group for v in q.verts], 0), len(group)):
                pick += group
        if not pick:
            return
        glow = bm.copy()
        bm.faces.index_update()
        glow.faces.ensure_lookup_table()
        chosen = {f.index for f in pick}
        bmesh.ops.delete(glow, geom=[f for i, f in enumerate(glow.faces) if i not in chosen], context="FACES")
        bmesh.ops.delete(bm, geom=pick, context="FACES")
        me = bpy.data.meshes.new("Bulbs")
        glow.to_mesh(me)
        o = bpy.data.objects.new("Bulbs", me)
        bpy.context.scene.collection.objects.link(o)
        me.materials.clear()
        me.materials.append(self.lamp())
        self.meshes.setdefault((self.now, "lamp"), []).append(o)
        print("shining pieces", len(chosen), "faces")

    def own(self, name):
        m = bpy.data.materials.new(f"{self.name}_{name}")
        m.use_nodes = True
        t = m.node_tree.nodes.new("ShaderNodeTexImage")
        t.image = kit.texture(name)
        m.node_tree.links.new(t.outputs[0], next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"])
        return m

    def kind(self, m):
        n = m.name.lower()
        return "flame" if "flame" in n else "glass" if "glass" in n else "lamp" if n.endswith("_01_lamp") else None

    def glass(self):
        return kit.plain("Glass")

    def lamp(self):
        return kit.plain("Glow")

    def stuff(self, m, tone):
        """The model's own pictures, toned, straight into the material so that FBX carries them."""
        name = m.name.split(".")[0] + ("_own" if callable(tone) else "" if tone == (.8, .85) else "_" + "_".join(f"{t:g}" for t in tone))
        new = bpy.data.materials.get(self.name + "_" + name)
        if new:
            return new
        old = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")

        def source(socket):
            s = old.inputs[socket]
            seen = []
            while s.links:
                n = s.links[0].from_node
                if n.type == "TEX_IMAGE":
                    return n.image
                s = next((i for i in n.inputs if i.links), None)
                if s is None or n in seen:
                    return None
                seen.append(n)

        def picture(image, tag, change):
            a = np.empty(image.size[0] * image.size[1] * 4, np.float32)
            image.pixels.foreach_get(a)
            a = a.reshape(-1, 4)
            a[:, :3] = change(a[:, :3])
            im = bpy.data.images.new(f"{self.name}_{name}_{tag}", *image.size)
            if tag != "color":
                im.colorspace_settings.name = "Non-Color"
            im.pixels.foreach_set(a.ravel())
            im.filepath_raw, im.file_format = os.path.join(self.here, im.name + ".png"), "PNG"
            im.save()
            return im

        new = bpy.data.materials.new(self.name + "_" + name)
        new.use_nodes = True
        nt = new.node_tree
        b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        if callable(tone):
            arm = np.empty(source("Roughness").size[0] ** 2 * 4, np.float32)
            source("Roughness").pixels.foreach_get(arm)
            paint = lambda p: tone(p, arm.reshape(-1, 4)[:, :3])
        else:
            light, sat = tone[:2]
            tint = np.array(tone[2:5] or (1, 1, 1), np.float32)
            paint = lambda p: np.clip(((p @ np.float32([.3, .59, .11]))[:, None] * (1 - sat) + p * sat) * light * tint, 0, 1)

        def tex(image, socket):
            t = nt.nodes.new("ShaderNodeTexImage")
            t.image = image
            nt.links.new(t.outputs[0], socket)

        c = source("Base Color")
        if c:
            tex(picture(c, "color", paint), b.inputs["Base Color"])
        else:
            b.inputs["Base Color"].default_value = [q * light * t for q, t in zip(old.inputs["Base Color"].default_value, tint)] + [1]
        r, mt = source("Roughness"), source("Metallic")
        s = old.inputs["Metallic"]
        if s.links and any(not i.links and i.default_value == 0 for i in s.links[0].from_node.inputs[:2] if s.links[0].from_node.type == "MATH") or not s.links and s.default_value == 0:
            mt = None                                  # the picture is there, but multiplied by nothing
        b.inputs["Roughness"].default_value = old.inputs["Roughness"].default_value
        if r:
            tex(picture(r, "rough", lambda p: np.repeat(p[:, 1:2] * (.75 if callable(tone) else 1), 3, 1)), b.inputs["Roughness"])
        if mt:
            tex(picture(mt, "metal", lambda p: np.repeat(p[:, 2:3] * (.65 if callable(tone) else 1), 3, 1)), b.inputs["Metallic"])
        n = source("Normal")
        if n:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(nm.outputs[0], b.inputs["Normal"])
            tex(picture(n, "normal", lambda p: p), nm.inputs["Color"])
        return new

    def kit(self, piece, pixels=1024):
        """Adds what a kit Piece holds, baked the kit's way. Make the Piece before the Adopt: both start with an empty file."""
        piece.name = piece.name if piece.name != self.name else self.name + "_own"
        for o in piece.finish(os.path.join(self.here, piece.name), pixels):
            at = o.location.copy()
            o.data.transform(Matrix.Translation(at))
            o.location = (0, 0, 0)
            part = o.name if tuple(at) != (0, 0, 0) else self.now
            self.pivots.setdefault(part, tuple(at))
            flat = o.data.materials[0].name if o.data.materials[0].name in kit.PLAIN else None
            self.meshes.setdefault((part, {"Glass": "glass", "Glow": "lamp"}.get(flat, flat or "own_" + piece.name)), []).append(o)

    def part(self, name, pivot=(0, 0, 0)):
        """What follows goes into a part of its own that turns round pivot."""
        self.now = name
        self.pivots[name] = tuple(pivot)

    def save(self, floor=True):
        most = budget.limit(self.name)
        budget.thin([o for objs in self.meshes.values() for o in objs], most)
        n = 1
        while os.path.exists(os.path.join(self.here, f"{self.name}_v{n:02}.blend")):
            n += 1
        if n > 1 and os.environ.get("REDO"):
            n -= 1
        path = os.path.join(self.here, f"{self.name}_v{n:02}")
        out, tris = [], 0
        for (part, key), objs in self.meshes.items():
            for o in bpy.data.objects:
                o.select_set(o in objs)
            bpy.context.view_layer.objects.active = objs[0]
            if len(objs) > 1:
                bpy.ops.object.join()
            o = bpy.context.view_layer.objects.active
            plain = {"glass": self.panes, "lamp": "Bulbs"}.get(key, key if key in kit.PLAIN else "")
            name = (part if part != self.name else "") + plain if plain else part
            o.name = o.data.name = name if name not in bpy.data.objects or o.name == name else f"{name}_{sum(q.name.startswith(name) for q in out) + 1}"
            pivot = Vector(self.pivots[part])
            o.data.transform(Matrix.Translation(-pivot))
            o.location = pivot
            bpy.context.view_layer.update()
            while len(o.data.uv_layers) > 1:
                o.data.uv_layers.remove(o.data.uv_layers[-1])
            o.data.shade_smooth()
            o.data.set_sharp_from_angle(angle=math.radians(45))
            o.data.calc_loop_triangles()
            tris += len(o.data.loop_triangles)
            assert len(o.data.loop_triangles) < 20000, "Roblox takes at most 20,000 triangles a mesh"
            out.append(o)
        P = np.array([o.matrix_world @ v.co for o in out for v in o.data.vertices])
        got = np.ptp(P, 0)[[0, 2, 1]]
        print("PIECE", self.name, "tris", tris, "parts", [o.name for o in out], "size X*Y*Z", np.round(got, 2), "floor", round(float(P[:, 2].min()), 3), "tips", len(self.tips))
        assert tris <= most * 1.05, f"{tris} triangles, at most {most}"
        assert not floor or abs(P[:, 2].min()) < .03, "does not stand on the floor"
        if self.tips:                                  # Blender (x, y, z) is Roblox (-x, z, y)
            tips = ";".join(f"{-t.x:.2f},{t.z:.2f},{t.y:.2f}" for t in self.tips)
            out[0]["FlameTips"] = tips
            print("FlameTips", tips)
        bpy.ops.export_scene.fbx(filepath=path + ".fbx", axis_forward="Z", axis_up="Y", bake_space_transform=True,
                                 path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE", bake_anim=False)
        bpy.ops.outliner.orphans_purge(do_recursive=True)
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=path + ".blend", compress=True)
