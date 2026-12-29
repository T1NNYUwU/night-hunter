"""Compass rose of the hall floor, 42 wide: one flat disc with the whole inlay in its picture. (Layers a hair apart flickered from afar.)"""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *
from kit import _noise as kit_noise

p = Piece("Floorcompass", tile=8)
N, R = 2048, 21.0
y, x = np.mgrid[0:N, 0:N]
x, y = (x + .5) / N * 2 * R - R, (y + .5) / N * 2 * R - R
r, a = np.hypot(x, y), np.degrees(np.arctan2(x, y)) % 360
def stone(name):                                        # the kit's own picture, one tile to 8 studs
    im = texture(name)
    q = np.empty(im.size[0] * im.size[1] * 4, np.float32)
    im.pixels.foreach_get(q)
    q = q.reshape(im.size[1], im.size[0], 4)[..., :3]
    return q[((y / 8) % 1 * im.size[1]).astype(int) % im.size[1], ((x / 8) % 1 * im.size[0]).astype(int) % im.size[0]]
grain = np.random.default_rng(5)
cloud = sum(kit_noise(grain, k, k, N) / k ** .5 for k in (5, 11, 40, 160))[..., None]
cloud = cloud / np.abs(cloud).max()
pale, dark, brass = np.float32([.43, .39, .35]) * (1 + .3 * cloud), np.float32([.085, .085, .095]) * (1 + .6 * cloud), stone("Brass")
slate, red = stone("Stone") * .6, stone("Cloth") * .9 + pale * .12
img = pale.copy()
def lay(mask, what):
    img[mask] = what[mask]
lay((r > 19.4), dark)
lay((r < 15.2) & (r > 13.8), dark)
tick = np.abs((a + 3.75) % 7.5 - 3.75) * np.pi / 180 * r
lay((tick < .17) & (np.abs(r - 17.3) < np.where(np.abs((a + 15) % 30 - 15) < 3, 1.2, .6)), dark)
def ray(turned, long, wide, one, two):                  # a kite: widest at .22 of its length, one half light, one dark
    t = np.radians(turned)
    u, v = x * np.sin(t) + y * np.cos(t), x * np.cos(t) - y * np.sin(t)
    w = np.where(u < long * .22, u / (long * .22), (long - u) / (long * .78)) * wide
    lay((u > 0) & (v > 0) & (v < w), one)
    lay((u > 0) & (v <= 0) & (-v < w), two)
    lay((u > 0) & (np.abs(np.abs(v) - w) < .05) & (w > 0), brass)
for i in range(8):
    ray(22.5 + i * 45, 11.5, 1.1, slate, dark)
for i in range(4):
    ray(45 + i * 90, 13.6, 1.8, red, slate)
for i in range(4):
    ray(i * 90, 18.6, 2.6, dark, slate)
for q in (19.4, 15.2, 13.8, 6.2, 2.0):
    lay(np.abs(r - q) < .11, brass)
lay(r < 1.9, dark)
im = bpy.data.images.new("Floorcompass_color", N, N)
im.pixels.foreach_set(np.concatenate([np.clip(img, 0, 1), np.ones((N, N, 1), np.float32)], 2).astype(np.float32).ravel())
here = os.path.dirname(os.path.abspath(__file__))
im.filepath_raw, im.file_format = os.path.join(here, "Floorcompass_v03_color.png"), "PNG"
im.save()
me = bpy.data.meshes.new("Floorcompass")
b = bmesh.new()
rim = [b.verts.new((R * math.cos(t), R * math.sin(t), .05)) for t in [2 * math.pi * i / 64 for i in range(64)]]
top = b.faces.new(rim)
foot = [b.verts.new((v.co.x, v.co.y, 0)) for v in rim]
for i in range(64):
    b.faces.new((rim[i], foot[i], foot[(i + 1) % 64], rim[(i + 1) % 64]))
uv = b.loops.layers.uv.new("UVMap")
for f in b.faces:
    for l in f.loops:
        l[uv].uv = (l.vert.co.x / R / 2 * .998 + .5, l.vert.co.y / R / 2 * .998 + .5)
bmesh.ops.triangulate(b, faces=[top])
b.to_mesh(me)
m = bpy.data.materials.new("Floorcompass")
m.use_nodes = m.use_backface_culling = True
t = m.node_tree.nodes.new("ShaderNodeTexImage")
t.image = im
s = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
m.node_tree.links.new(t.outputs[0], s.inputs["Base Color"])
s.inputs["Roughness"].default_value = .45
me.materials.append(m)
o = bpy.data.objects.new("Floorcompass", me)
bpy.context.scene.collection.objects.link(o)
print("PIECE Floorcompass tris", sum(len(f.vertices) - 2 for f in me.polygons), "up", min(f.normal.z for f in me.polygons if abs(f.normal.z) > .5))
path = os.path.join(here, "Floorcompass_v03")
bpy.ops.export_scene.fbx(filepath=path + ".fbx", axis_forward="Z", axis_up="Y", bake_space_transform=True, path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE", bake_anim=False)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=path + ".blend", compress=True)
