"""Shared helpers for the mansion models. 1 Blender unit = 1 stud. Front = -Y, origin on the floor.

blender -b --factory-startup --python-exit-code 1 --python blender/04_furniture/chair/build.py
Each build.py makes a Piece, adds shapes to it by material, then calls save().
Every part of a piece shares one baked texture (tiling pattern, shadow in the corners, worn edges, dust).
Round things are really round: the side counts in build.py are the coarse ones, smooth() and curve() make them fine,
and _add() softens every hard edge. Roblox takes at most 20,000 triangles a mesh; save() stops far below that.
"""
import math
import os
import random

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

import budget

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")

# base colour, roughness. Colours follow docs/theme.md: near-black wood, black iron, tarnished brass, dried-blood red.
MATS = {
    "Wood": ((31, 21, 17), 0.5),
    "Planks": ((41, 30, 25), 0.7),
    "Cloth": ((56, 13, 16), 0.95),
    "Iron": ((27, 27, 30), 0.6),
    "Brass": ((86, 73, 50), 0.55),
    "Marble": ((142, 130, 121), 0.4),
    "BlackMarble": ((25, 25, 28), 0.35),
    "OldMarble": ((128, 118, 106), 0.45),   # real veins (Marble and BlackMarble are drawn)
    "NightMarble": ((27, 27, 31), 0.35),
    "Stone": ((82, 81, 80), 0.9),
    "Brick": ((40, 28, 25), 0.95),        # sooty, inside a hearth
    "Enamel": ((134, 131, 122), 0.4),     # old white enamel and porcelain
    "Linen": ((108, 102, 91), 0.95),
    "Rag": ((33, 30, 31), 1.0),
    "Leather": ((35, 22, 18), 0.6),
    "Skin": ((122, 119, 114), 0.7),
    "Hair": ((15, 13, 14), 0.8),
    "Wax": ((156, 147, 126), 0.6),
    "Steel": ((98, 99, 101), 0.45),
    "Copper": ((66, 42, 32), 0.55),
    "Rust": ((52, 37, 31), 0.95),
    "Card": ((70, 59, 47), 0.95),
    "Dead": ((41, 36, 30), 0.95),         # dry twigs
    "Void": ((9, 7, 7), 1.0),
    "Books": ((44, 30, 26), 0.85),
    "PortraitMan": ((58, 45, 35), 0.6),   # these fill the whole face they are put on, see picture(). People: portraits.py
    "PortraitLady": ((58, 45, 35), 0.6),
    "PortraitFamily": ((58, 45, 35), 0.6),
    "Photo": ((104, 90, 69), 0.8),
    "PhotoLocket": ((104, 90, 69), 0.6),
    "Dial": ((132, 123, 102), 0.6),
    "Rug": ((56, 13, 16), 1.0),
    "Wool": ((37, 43, 42), 1.0),          # the pedlar's coat and trousers
    "Tweed": ((56, 43, 34), 1.0),
    "Shirt": ((112, 105, 92), 0.95),
    "Silk": ((92, 66, 40), 0.7),          # his neckcloth
    "Paint": ((40, 52, 47), 0.32),         # an old family car, bottle green
    "Rubber": ((17, 17, 18), 0.9),
    "Needles": ((38, 50, 43), 1.0),       # pines at night
    "Forest": ((36, 33, 29), 0.95),       # dead leaves on mud, beside the road
    "Road": ((40, 41, 44), 0.75),         # wet in patches, see material()
    "Slate": ((40, 43, 48), 0.7),
    "Ashlar": ((94, 91, 85), 0.95),        # a big house from outside: squared stone, and the dressed stone round its openings
    "Dressed": ((112, 108, 99), 0.9),
    "IvyLeaf": ((34, 43, 28), 0.8),
    "Turf": ((52, 58, 32), 1.0),
    "Gravel": ((60, 58, 53), 0.95),
    "Grille": ((104, 78, 46), 0.95),      # gold-brown weave before a loudspeaker
    "GreyHair": ((112, 96, 75), 0.85),   # the skin under his cropped hair
}
# real surfaces (Poly Haven, CC0), toned to the colours above: folder, contrast, how much of their own colour stays
SRC = os.path.join(HERE, "..", "_src", "textures")
SURFACE = {
    "Slate": ("roof_slates_03", 1.3, .3), "IvyLeaf": ("brown_mud_leaves_01", 1.1, .3), "Turf": ("leafy_grass", 1.7, .6), "Gravel": ("gravel_floor", 1.3, .4),
    "Wood": ("dark_wood", .8, .35), "Planks": ("dark_wooden_planks", 1, .5), "Cloth": ("floral_jacquard", 2.2, 0),
    "Iron": ("rust_coarse_01", .9, .25), "Brass": ("rust_coarse_01", 1, .3), "Steel": ("rust_coarse_01", .7, .1),
    "Copper": ("rust_coarse_01", 1, .6), "Rust": ("rust_coarse_01", 1.2, .9), "Stone": ("grey_plaster_02", 1, .5),
    "OldMarble": ("marble_01", 1.6, .5), "NightMarble": ("marble_01", 2.6, .2),
    "Linen": ("rough_linen", 1.5, 0), "Shirt": ("rough_linen", 1, 0), "Rag": ("hessian_230", .8, .2), "Leather": ("brown_leather", 1.2, .4), "Wool": ("hessian_230", .8, .05), "Tweed": ("hessian_230", .9, .05),
    "Grille": ("hessian_230", 1.2, .1), "Forest": ("brown_mud_leaves_01", 1.1, .5), "Road": ("asphalt_02", 1.2, .2), "Dead": ("bark_brown_02", 1, .4), "Brick": ("dark_brick_wall", .8, .12),
}
METAL = {"Paint": .3, "Iron": .5, "Brass": .75, "Steel": .75, "Copper": .75}
# never baked: see-through or shining, always in a part of their own. colour, roughness, opacity, glow
PLAIN = {
    "Hair1": ((134, 115, 90), .7, 1, 0), "Hair2": ((78, 62, 46), .75, 1, 0), "Hair3": ((160, 142, 116), .65, 1, 0),   # the pedlar's: ash blond going grey
    "Meadow": ((255, 255, 255), .9, 1, 0),        # the same picture with a whole row of grass in place of the bough, see meadow()
    "Leaves": ((255, 255, 255), .9, 1, 0),        # cut out of a picture, see leaves() and Piece.card()
    "Glass": ((120, 140, 150), 0.02, 0.12, 0),
    "Mirror": ((70, 78, 82), 0.05, 1, 0),
    "Glow": ((255, 190, 110), 0.5, 1, 4),
    "GlowRed": ((255, 40, 30), 0.5, 1, 3),
    "Moon": ((28, 40, 72), 0.2, 0.6, 0.6),
    "NightPane": ((40, 50, 58), 0.03, 0.3, 0),    # windows of a house where nobody is: glass, the dark room is built behind it
    "Ivy": ((36, 46, 34), .9, 1, 0),
    "Blood": ((110, 10, 14), 0.2, 0.9, 0),
}


def _noise(rng, fx, fy, n):
    """Smooth noise that tiles: a sum of random waves with whole numbers of turns."""
    if fx == fy and fx > 10:                       # fine grain: blurred static, since that many waves look woven
        f = np.fft.fftfreq(n, 1 / n)
        out = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-(f ** 2 + f[:, None] ** 2) / fx ** 2)).real
        return out / out.std() * .7
    y, x = np.mgrid[0:n, 0:n] / n
    out = np.zeros((n, n))
    for _ in range(24):
        a, b = rng.integers(-fx, fx + 1), rng.integers(-fy, fy + 1)
        out += np.sin(2 * np.pi * (a * x + b * y) + rng.uniform(0, 6.3))
    return out / 24 ** 0.5


def texture(name):
    path = os.path.join(TEX, name + ".png")
    if name in SURFACE and not os.path.exists(path):
        os.makedirs(TEX, exist_ok=True)
        folder, contrast, own = SURFACE[name]
        im = bpy.data.images.load(os.path.join(SRC, folder, "color.jpg"))
        px = np.empty(im.size[0] * im.size[1] * 4, np.float32)
        im.pixels.foreach_get(px)
        px = px.reshape(-1, 4)
        grey = px[:, :3] @ np.float32([.3, .59, .11])
        hue = px[:, :3] / np.maximum(grey[:, None], .02)
        hue = hue / hue.mean(0) * own + 1 - own
        px[:, :3] = np.clip(np.array(MATS[name][0]) / 255 * np.clip(grey / grey.mean(), .05, 4)[:, None] ** contrast * hue, 0, 1)
        im.pixels.foreach_set(px.ravel())
        im.filepath_raw, im.file_format = path, "PNG"
        im.save()
        bpy.data.images.remove(im)
    if not os.path.exists(path):
        os.makedirs(TEX, exist_ok=True)
        n, rng = 512, np.random.default_rng(7)
        y, x = np.mgrid[0:n, 0:n] / n
        if name in ("Wood", "Planks"):
            rings = np.sin(2 * np.pi * 9 * y + 1.6 * _noise(rng, 2, 4, n))
            v = 1 + 0.13 * rings + 0.12 * _noise(rng, 3, 70, n) + 0.12 * _noise(rng, 3, 3, n)
            if name == "Planks":  # six boards to a tile, a dark gap between them, each its own shade
                board = y * 6
                v *= rng.uniform(0.8, 1.15, 6)[board.astype(int)]
                v[np.abs(board - np.round(board)) < 0.045] *= 0.25
        elif name == "Cloth":  # damask: ogee lattice with a flower in each cell
            u, w = x * 10, y * 7
            lattice = np.abs(np.cos(np.pi * u) + np.cos(2 * np.pi * w)) < 0.22
            cu, cw = (u + 0.5) % 1 - 0.5, (w * 2 + 0.5) % 1 - 0.5
            cell = (np.floor(u + 0.5) + np.floor(w * 2 + 0.5)) % 2 == 0
            flower = cell & (np.hypot(cu, cw) < 0.2 + 0.1 * np.cos(6 * np.arctan2(cw, cu)))
            v = 1 - 0.38 * (lattice | flower) + 0.13 * _noise(rng, 4, 4, n) + 0.05 * _noise(rng, 90, 90, n)
        elif name == "Books":  # two shelves of spines to a tile
            v = np.ones((n, n))
            tint = np.ones((n, n, 3))
            for row in range(2):
                at = 0
                while at < n:
                    w = int(rng.integers(12, 34))
                    tall = int(256 * rng.uniform(0.74, 0.97))
                    r = slice(row * 256, row * 256 + tall)
                    c = slice(at, min(n, at + w))
                    round_ = np.sin(np.linspace(0.25, np.pi - 0.25, w))[:c.stop - at]
                    v[r, c] = rng.uniform(0.6, 1.25) * round_
                    tint[r, c] = [(1.25, 0.6, 0.6), (0.7, 0.85, 0.7), (1, 0.9, 0.8), (0.65, 0.75, 1)][rng.integers(4)]
                    for band in (0.12, 0.2, 0.8):
                        k = row * 256 + int(tall * band)
                        v[k:k + 4, c] *= 1.9
                    v[row * 256 + tall:(row + 1) * 256, c] = 0.12
                    at += w
            v = v[..., None] * tint
        elif name == "Dial":
            u, w = x - 0.5, y - 0.5
            r, t = np.hypot(u, w), np.arctan2(u, w)
            v = 1 + 0.1 * _noise(rng, 3, 3, n) - 0.6 * np.clip(r - 0.4, 0, 1) * 4
            v[(r > 0.33) & (r < 0.43) & (np.abs((t / (np.pi / 6) + 0.5) % 1 - 0.5) < 0.05)] = 0.12
            v[(r > 0.44) & (r < 0.465) & (np.abs((t / (np.pi / 30) + 0.5) % 1 - 0.5) < 0.12) | (np.abs(r - 0.47) < 0.003) | (np.abs(r - 0.32) < 0.002)] = 0.2
            for turn, length, wide in ((0.2, 0.3, 0.011), (-1.15, 0.2, 0.016)):
                along, off = u * np.sin(turn) + w * np.cos(turn), u * np.cos(turn) - w * np.sin(turn)
                v[(along > -0.04) & (along < length) & (np.abs(off) < wide)] = 0.08
            v[r < 0.025] = 0.08
        elif name == "Rug":
            e = np.minimum(np.minimum(x, 1 - x), np.minimum(y, 1 - y))
            u, w = np.abs(x - 0.5), np.abs(y - 0.5)
            v = 1 - 0.3 * (np.abs(np.cos(np.pi * x * 12) + np.cos(np.pi * y * 12)) < 0.2)
            v[(e > 0.03) & (e < 0.045) | (e > 0.12) & (e < 0.13)] = 2.0
            v[(e > 0.045) & (e < 0.12)] = 0.5
            v[(e > 0.045) & (e < 0.12) & (np.cos(np.pi * (x + y) * 24) > 0.5)] = 1.3
            star = u + w + 0.05 * np.cos(8 * np.arctan2(w, u))
            v[star < 0.24] = 0.45
            v[(star > 0.22) & (star < 0.24) | (star < 0.07)] = 1.7
            v = v * (1 + 0.16 * _noise(rng, 4, 4, n)) * (1 + 0.1 * _noise(rng, 90, 90, n))
        elif name == "Silk":                          # dull ochre, wine-red bands with small flowers between them
            band = np.abs(y * 6 % 1 - .5)
            cu, cw = x * 12 % 1 - .5, (y * 12 - .5) % 1 - .5
            flower = np.hypot(cu, cw) < .19 + .08 * np.cos(5 * np.arctan2(cw, cu))
            v = (1 + .08 * _noise(rng, 4, 4, n) + .05 * _noise(rng, 90, 6, n))[..., None] * np.ones(3)
            v[band < .16] *= (.62, .3, .36)
            v[flower & (band >= .2)] *= (.45, .55, .8)
            v[(band > .16) & (band < .19)] *= .45
        elif name == "GreyHair":                      # strands, running up the picture
            v = 1 + .3 * _noise(rng, 44, 5, n) + .22 * _noise(rng, 110, 9, n) + .12 * _noise(rng, 9, 3, n)
        elif name in ("Marble", "BlackMarble"):
            veins = np.abs(np.sin(2 * np.pi * (x + 2 * y) + 2.4 * _noise(rng, 3, 3, n)))
            v = 1 + 0.1 * _noise(rng, 4, 4, n) + (-0.35 if name == "Marble" else 1.2) * np.clip(1 - veins * 9, 0, 1)
        elif name in ("Skin", "Rust", "Stone", "Rag", "Linen", "Dead", "Copper"):
            v = 1 + 0.1 * _noise(rng, 3, 3, n) + 0.1 * _noise(rng, 24, 24, n) + 0.08 * _noise(rng, 100, 100, n)
        elif name == "Enamel":                        # smooth, only a little yellowed and stained
            v = 1 + 0.07 * _noise(rng, 3, 3, n) + 0.015 * _noise(rng, 90, 90, n)
        elif name == "Ashlar":                        # smooth squared blocks, eight courses of four, thin joints: clean, only a little uneven
            row = (y * 8).astype(int)
            u, w = (x * 4 + .5 * (row % 2)) % 4, y * 8 % 1
            v = 1 + rng.uniform(-.035, .035, (8, 4))[row, u.astype(int)] + .025 * _noise(rng, 90, 90, n)
            v[(np.minimum(u % 1, 1 - u % 1) < .008) | (np.minimum(w, 1 - w) < .016)] *= .6
        elif name == "Dressed":
            v = 1 + .025 * _noise(rng, 90, 90, n)
        elif name == "Paint":
            v = 1 + 0.012 * _noise(rng, 2, 2, n) + 0.01 * _noise(rng, 90, 90, n)
        else:
            v = 1 + 0.08 * _noise(rng, 4, 4, n) + 0.09 * _noise(rng, 40, 40, n)
        px = np.ones((n, n, 4), np.float32)
        px[..., :3] = np.clip(np.array(MATS[name][0]) / 255 * (v if v.ndim == 3 else v[..., None]), 0, 1)
        im = bpy.data.images.new(name, n, n)
        im.pixels.foreach_set(px.ravel())
        im.filepath_raw, im.file_format = path, "PNG"
        im.save()
        bpy.data.images.remove(im)
    return bpy.data.images.load(path, check_existing=True)


WEATHER = ("Slate", "Ashlar", "Dressed", "Brick")           # outside for a hundred years: rain streaks, soot, moss at the foot
WORN = ("Wool", "Tweed", "Shirt", "Silk", "GreyHair")      # on a living man: no dust, no worn edges


GROWN = None                                           # Gravel only: (picture, studs across): red = how much grass, green = dead leaves


def material(name, big):
    """Bake source, one output for each picture. color: pattern x corner shadow + worn edges + dust, sent out as light."""
    m = bpy.data.materials.new("bake_" + name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    def node(kind, inputs=(), **props):
        n = nt.nodes.new("ShaderNode" + kind)
        for k, v in props.items():
            setattr(n, k, v)
        for i, v in enumerate(inputs):
            if hasattr(v, "node"):
                nt.links.new(v, n.inputs[i])
            elif v is not None:
                n.inputs[i].default_value = v
        return n

    def out(kind, op, *inputs):
        return node(kind, inputs, operation=op).outputs[0]

    uv = node("UVMap", uv_map="Tile").outputs[0]
    pattern = node("TexImage", [uv], image=texture(name)).outputs[0]
    ao = node("AmbientOcclusion", samples=16)
    ao.inputs["Distance"].default_value = 3.0 if big > 40 and name in WEATHER else min(1.2, max(0.05, big * 0.12))
    shade = out("Math", "MULTIPLY_ADD", ao.outputs["AO"], 0.8, 0.2)
    geo = node("NewGeometry")
    soft = node("Bevel", [min(0.07, max(0.006, big * 0.009))], samples=16).outputs[0]
    dot = node("VectorMath", [soft, geo.outputs["Normal"]], operation="DOT_PRODUCT").outputs["Value"]
    edge = out("Math", "MINIMUM", out("Math", "MULTIPLY", out("Math", "SUBTRACT", 1.0, dot), 5.0), 1.0)
    noise = node("TexNoise", [None, None, 5 / min(big, 5)]).outputs[0]
    edge = out("Math", "MULTIPLY", edge, noise)
    up = node("SeparateXYZ", [geo.outputs["Normal"]]).outputs[2]
    dust = out("Math", "MULTIPLY", out("Math", "MAXIMUM", out("Math", "SUBTRACT", up, 0.6), 0.0), out("Math", "MULTIPLY", noise, 0.45))
    if name in WORN or name == "Paint" or name in WEATHER and big > 40:
        dust = out("Math", "MULTIPLY", dust, 0.0)
    gain = out("Math", "MULTIPLY", shade, out("Math", "MULTIPLY_ADD", edge, 0.3 if name == "Cloth" else 0.0 if name in WORN else .2 if big > 40 else 1.6, 1.0))
    lit = node("VectorMath", [pattern], operation="SCALE")
    nt.links.new(gain, lit.inputs["Scale"])
    dusty = node("MixRGB", [dust, lit.outputs[0], (0.16, 0.14, 0.12, 1)]).outputs[0]
    if name in WEATHER and big > 40:
        def cloud(scale, low, gain):
            at = node("VectorMath", [geo.outputs["Position"], scale], operation="MULTIPLY").outputs[0]
            v = node("TexNoise", [at, None, 1.0, 5.0]).outputs[0]
            return out("Math", "MINIMUM", out("Math", "MAXIMUM", out("Math", "MULTIPLY", out("Math", "SUBTRACT", v, low), gain), 0.0), 1.0)
        def mix(k, colour):
            return node("MixRGB", [k, dusty, colour + (1,)]).outputs[0]

        def part(*fs):
            v = fs[0]
            for f in fs[1:]:
                v = out("Math", "MULTIPLY", v, f)
            return v
        lines = cloud((.75, .75, .035), .4, 3.2)       # what runs down a wall: upright, never in spots
        dusty = mix(part(cloud((.045, .045, .06), .4, 2.5), .3), (.06, .054, .044))                 # yellowed, over whole stretches of wall
        sky = node("AmbientOcclusion", [None, 7.0, (0, 0, 1)], samples=16).outputs["AO"]            # under sills and cornices the soot is never washed off
        under = out("Math", "MINIMUM", out("Math", "MAXIMUM", out("Math", "MULTIPLY", out("Math", "SUBTRACT", .62, sky), 4.0), 0.0), 1.0)
        dusty = mix(part(under, out("Math", "MULTIPLY_ADD", lines, .7, .3), .8), (.012, .011, .01))
        dusty = mix(part(lines, .5), (.016, .015, .014))
        if name in ("Ashlar", "Dressed"):              # a few long cracks, where the ground gave way
            at = node("VectorMath", [geo.outputs["Position"], node("VectorMath", [node("TexNoise", [geo.outputs["Position"], None, .7, 4.0]).outputs[1], None, None, 1.6], operation="SCALE").outputs[0]], operation="ADD").outputs[0]
            gap = node("TexVoronoi", [at, None, .1], feature="DISTANCE_TO_EDGE").outputs[0]
            crack = out("Math", "MAXIMUM", out("Math", "SUBTRACT", 1.0, out("Math", "MULTIPLY", gap, 110.0)), 0.0)
            dusty = mix(part(crack, cloud((.05, .05, .04), .52, 12.0), .9), (.004, .004, .004))
        foot = out("Math", "MULTIPLY_ADD", node("SeparateXYZ", [geo.outputs["Position"]]).outputs[2], -.13, .75)
        foot = out("Math", "ADD", foot, out("Math", "MULTIPLY", cloud((.3, .3, .06), .3, 2.5), .7))     # damp and moss climb from the ground, higher here and there
        if name != "Slate":
            dusty = mix(part(out("Math", "MINIMUM", out("Math", "MAXIMUM", foot, 0.0), 1.0), .72), (.016, .024, .011))
        else:
            dusty = mix(part(cloud((.12, .03, .03), .48, 4.0), .4), (.02, .028, .012))
    rough, bump = MATS[name][1], node("BsdfPrincipled")
    if name in SURFACE:
        def picture(kind):
            im = bpy.data.images.load(os.path.join(SRC, SURFACE[name][0], kind + ".jpg"), check_existing=True)
            im.colorspace_settings.name = "Non-Color"
            return node("TexImage", [uv], image=im).outputs[0]
        rough = out("Math", "MULTIPLY_ADD", picture("rough"), .5, rough - .3)
        normal = node("NormalMap", [None, picture("normal")], uv_map="Tile")
        nt.links.new(normal.outputs[0], bump.inputs["Normal"])
    if name == "Road":                             # water stands in the hollows: dark and smooth there
        where = node("TexCoord").outputs["Object"]
        pool = node("TexNoise", [where, None, .16, 3.0]).outputs[0]
        pool = out("Math", "MINIMUM", out("Math", "MAXIMUM", out("Math", "MULTIPLY", out("Math", "SUBTRACT", pool, .5), 9.0), 0.0), 1.0)
        rough = node("MixRGB", [pool, rough, (.07, .07, .07, 1)]).outputs[0]
        dusty = node("MixRGB", [pool, dusty, (.006, .007, .008, 1)]).outputs[0]
    if name == "Gravel" and GROWN:                 # the grass creeps in blade by blade: no outline anywhere
        at = node("VectorMath", [geo.outputs["Position"], (1 / GROWN[1],) * 3, (.5, .5, 0)], operation="MULTIPLY_ADD").outputs[0]
        much = node("SeparateColor", [node("TexImage", [at], image=GROWN[0], extension="EXTEND").outputs[0]]).outputs
        fine = out("Math", "ADD", out("Math", "MULTIPLY", node("TexNoise", [geo.outputs["Position"], None, 1.1, 6.0, .7]).outputs[0], 1.1), out("Math", "MULTIPLY", node("TexNoise", [geo.outputs["Position"], None, 9.0, 3.0]).outputs[0], .5))
        for k, other in ((much[1], "Forest"), (much[0], "Turf")):
            k = out("Math", "MULTIPLY", out("Math", "ADD", out("Math", "SUBTRACT", fine, 1.3), k), 2.6)
            k = out("Math", "MINIMUM", out("Math", "MAXIMUM", k, 0.0), 1.0)
            there = node("VectorMath", [node("TexImage", [uv], image=texture(other)).outputs[0]], operation="SCALE")
            nt.links.new(gain, there.inputs["Scale"])
            dusty = node("MixRGB", [k, dusty, there.outputs[0]]).outputs[0]
    if name == "Gravel":                           # lumps, ruts and pebbles too small for the mesh
        at = geo.outputs["Position"]
        lump = out("Math", "ADD", node("TexNoise", [at, None, .75, 4.0]).outputs[0], out("Math", "MULTIPLY", node("TexNoise", [at, None, 4.0, 3.0]).outputs[0], .3))
        peb = out("Math", "MAXIMUM", out("Math", "SUBTRACT", .32, node("TexVoronoi", [at, None, 1.5]).outputs[0]), 0.0)
        lump = out("Math", "ADD", lump, peb)
        relief = node("Bump")
        relief.inputs["Strength"].default_value, relief.inputs["Distance"].default_value = 1, .28
        nt.links.new(lump, relief.inputs["Height"])
        nt.links.new(normal.outputs[0], relief.inputs["Normal"])
        nt.links.new(relief.outputs[0], bump.inputs["Normal"])
        dark = node("VectorMath", [dusty], operation="SCALE")
        nt.links.new(out("Math", "MULTIPLY_ADD", lump, 1.7, -.1), dark.inputs["Scale"])
        dusty = dark.outputs[0]
    ends = {"color": node("Emission", [dusty]), "normal": bump}
    for kind, v in (("rough", out("Math", "MAXIMUM", rough, out("Math", "MULTIPLY", dust, 2.0))), ("metal", out("Math", "MULTIPLY", 1.0, METAL.get(name, 0.0)))):
        ends[kind] = node("Emission")
        nt.links.new(v, ends[kind].inputs[0])
    end = node("OutputMaterial")
    m["ends"] = {k: v.name for k, v in ends.items()}
    m["end"] = end.name
    return m


def leaves():
    """One picture, 2048 wide: the upper half a bough of a pine, growing to the right; below left dry grass, below right a dead bush."""
    path = os.path.join(TEX, "Leaves.png")
    if not os.path.exists(path):
        os.makedirs(TEX, exist_ok=True)
        n, rng = 2048, np.random.default_rng(5)
        px, hit = np.zeros((n, n, 3), np.float32), np.zeros((n, n), np.float32)

        def stroke(a, b, w0, w1, colour, box):
            a, b = np.array(a, float), np.array(b, float)
            k = int(np.hypot(*(b - a))) * 2 + 2
            t = np.linspace(0, 1, k)[:, None]
            c, side = a + (b - a) * t, np.array([-(b - a)[1], (b - a)[0]]) / (np.hypot(*(b - a)) + 1e-6)
            for q in np.arange(-w0, w0 + .1, .5):
                on = np.abs(q) <= (w0 + (w1 - w0) * t[:, 0])
                x, y = (c[on] + side * q).astype(int).T
                ok = (x >= box[0]) & (x < box[2]) & (y >= box[1]) & (y < box[3])
                px[y[ok], x[ok]] = np.array(colour) * (1 - .25 * abs(q) / w0) * (.7 + .5 * t[on][ok])
                hit[y[ok], x[ok]] = 1

        def needles(a, b, long, box):                  # a twig with needles on both sides, the far ones first
            a, b = np.array(a, float), np.array(b, float)
            d = (b - a) / np.hypot(*(b - a))
            stroke(a, b, 3, 1.5, (.10, .075, .055), box)
            for s in np.arange(0, np.hypot(*(b - a)), 2.6):
                for side in (-1, 1):
                    t = side * rng.uniform(.5, 1.05)
                    way = np.array([d[0] * np.cos(t) - d[1] * np.sin(t), d[0] * np.sin(t) + d[1] * np.cos(t)])
                    g = rng.uniform(.55, 1.25)
                    q = a + d * s
                    stroke(q, q + way * long * rng.uniform(.7, 1.1), 1.6, .5, (.115 * g, .165 * g, .125 * g), box)

        box = (0, 1024, 2048, 2048)
        spine = lambda u: np.array([20 + 1990 * u, 1536 + 50 * np.sin(u * 3)])
        for u in np.linspace(.05, .95, 26):
            for side in (-1, 1):
                a = spine(u + rng.uniform(-.015, .015))
                long, t = 430 * (1 - u) ** .7 * min(1, .45 + u * 3) + 60, side * rng.uniform(.75, 1.0)
                b = a + long * np.array([np.cos(t), np.sin(t)])
                for v in (.3, .5, .7):                 # side twigs
                    for w in (-1, 1):
                        c, t2 = a + (b - a) * v, t + w * .7
                        needles(c, c + long * .33 * (1.15 - v) * np.array([np.cos(t2), np.sin(t2)]), 26, box)
                needles(a, b, 30, box)
        for u in np.linspace(0, .97, 30):
            needles(spine(u), spine(u + .03), 30, box)
            stroke(spine(u), spine(u + .035), 9 - 7 * u, 8 - 7 * u, (.11, .08, .06), box)
        box = (0, 0, 1024, 1000)
        for q in range(430):                           # grass: a ragged tuft, green blades among dry ones, a few stalks gone to seed
            stalk = q > 412
            o = np.clip(rng.normal() * .5, -1, 1)
            x, high = 512 + o * 330 + rng.normal() * 20, (rng.uniform(.8, .97) if stalk else rng.uniform(.25, .85)) * 990 * (1 - .4 * abs(o))
            lean = o * 60 + rng.normal() * (60 if stalk else 110)
            g, dry = rng.uniform(.5, 1.15), rng.random() < .4
            tone = (.25 * g, .215 * g, .135 * g) if dry or stalk else (.135 * g, .165 * g, .085 * g)
            P = [np.array([x + lean * t * t, high * (t - .25 * t * t * min(1, abs(lean) / 160))]) for t in np.linspace(0, 1, 9)]
            for i in range(8):
                w = 2.6 if stalk else 6.2 * (1 - i / 8) ** .7
                stroke(P[i], P[i + 1], w, w if stalk else max(.8, 6.2 * (1 - (i + 1) / 8) ** .7), tone, box)
            if stalk:
                for t in np.linspace(.72, 1, 26):
                    c = P[0] * 0 + np.array([np.interp(t, np.linspace(0, 1, 9), [v[k] for v in P]) for k in (0, 1)])
                    stroke(c, c + np.array([rng.normal() * 13, 24]), 2.6, 1, (.27 * g, .22 * g, .15 * g), box)
        box = (1024, 0, 2048, 1000)

        def twig(a, t, long, w, deep):
            for i in range(4):
                b = a + long / 4 * np.array([np.cos(t), np.sin(t)])
                stroke(a, b, w, w * .85, (.12, .1, .085), box)
                a, t, w = b, t + rng.normal() * .22, w * .85
                if deep < 4 and i:
                    twig(a, t + rng.choice((-1, 1)) * rng.uniform(.4, .8), long * rng.uniform(.5, .75), max(.8, w * .7), deep + 1)
        for _ in range(9):
            twig(np.array([1536 + rng.normal() * 40, 0.]), np.pi / 2 + rng.uniform(-.8, .8), rng.uniform(400, 560), 6, 0)
        small = lambda q: q.reshape(n // 2, 2, n // 2, 2, -1).mean((1, 3))
        alpha = small(hit)[..., 0]
        rgb = small(px) / np.maximum(alpha, 1e-3)[..., None]
        for y, x in ((slice(512, 1024), slice(0, 1024)), (slice(0, 512), slice(0, 512)), (slice(0, 512), slice(512, 1024))):
            a, c = alpha[y, x], rgb[y, x]              # nothing pale may show at the rims
            c[a < .02] = c[a > .5].mean(0) * .8
            rgb[y, x] = c
        out = np.concatenate([np.clip(rgb, 0, 1) ** (1 / 1.35), np.clip(alpha * 1.7, 0, 1)[..., None]], 2).astype(np.float32)
        im = bpy.data.images.new("Leaves", n // 2, n // 2, alpha=True)
        im.pixels.foreach_set(out.ravel())
        im.filepath_raw, im.file_format = path, "PNG"
        im.save()
        bpy.data.images.remove(im)
    im = bpy.data.images.load(path, check_existing=True)
    im.alpha_mode = "CHANNEL_PACKED"
    return im


def meadow():
    """leaves() again, but its upper half is a long row of many tufts: one strip of it stands for a dozen cards."""
    path = os.path.join(TEX, "Meadow.png")
    if not os.path.exists(path):
        old = leaves()
        n, rng = old.size[0], np.random.default_rng(3)
        px = np.array(old.pixels[:], np.float32).reshape(n, n, 4)
        tuft, row = px[:n // 2 - 12, :n // 2], np.zeros((n // 2, n, 4), np.float32)
        row[..., :3] = tuft[tuft[..., 3] > .5][:, :3].mean(0) * .8
        for i in range(26):                            # the tall ones behind, the short ones before them
            high, wide = int(n * .49 * (1 - .6 * i / 26) * rng.uniform(.8, 1)), int(n * rng.uniform(.16, .26))
            y, x = np.arange(high) * tuft.shape[0] // high, np.arange(wide) * tuft.shape[1] // wide
            bit, at = tuft[y][:, x[::rng.choice((-1, 1))]], (np.arange(wide) + rng.integers(n)) % n
            a = bit[..., 3:]
            under = row[:high][:, at]
            row[np.ix_(range(high), at)] = np.concatenate([np.where(a > .3, bit[..., :3] * rng.uniform(.8, 1.1), under[..., :3]), np.maximum(a, under[..., 3:])], 2)
        px[n // 2:] = row
        px[n // 2:n // 2 + 6, :, 3] = 0
        for low, left, right in ((n // 2, 0, n), (0, 0, n // 2)):     # the blades begin at different heights: no straight line where the ground cuts them
            x = left
            while x < right:
                wide = int(rng.integers(3, 9))
                bare = int(n * .5 * (.05 + .3 * rng.random() ** 1.6))
                px[low:low + bare, x:min(right, x + wide), 3] = 0
                x += wide
        im = bpy.data.images.new("Meadow", n, n, alpha=True)
        im.pixels.foreach_set(np.clip(px, 0, 1).ravel())
        im.filepath_raw, im.file_format = path, "PNG"
        im.save()
        bpy.data.images.remove(im)
    im = bpy.data.images.load(path, check_existing=True)
    im.alpha_mode = "CHANNEL_PACKED"
    return im


def plain(name):
    m = bpy.data.materials.get(name)
    if not m:
        colour, rough, alpha, glow = PLAIN[name]
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        m.use_backface_culling = name not in ("Leaves", "Meadow")     # (MeshPart.DoubleSided in the game)
        b = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
        rgb = [(c / 255) ** 2.2 for c in colour] + [1]
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Alpha"].default_value = rgb, rough, alpha
        b.inputs["Emission Color"].default_value, b.inputs["Emission Strength"].default_value = rgb, glow
        if name in ("Leaves", "Meadow"):
            t = m.node_tree.nodes.new("ShaderNodeTexImage")
            t.image = leaves() if name == "Leaves" else meadow()
            m.node_tree.links.new(t.outputs[0], b.inputs["Base Color"])
            m.node_tree.links.new(t.outputs[1], b.inputs["Alpha"])
            b.inputs["Specular IOR Level"].default_value = .1
        if name in ("Glass", "NightPane"):             # clear in front, a mirror at a slant
            t = m.node_tree
            clear, gloss, mix, fres, end = [t.nodes.new("ShaderNode" + k) for k in ("BsdfTransparent", "BsdfGlossy", "MixShader", "Fresnel", "OutputMaterial")]
            clear.inputs[0].default_value = [1 - alpha + alpha * c for c in rgb[:3]] + [1]
            gloss.inputs["Roughness"].default_value, fres.inputs[0].default_value = rough, 1.75
            for a, i in ((fres, 0), (clear, 1), (gloss, 2)):
                t.links.new(a.outputs[0], mix.inputs[i])
            for n in t.nodes:
                n.select = False
                if n.type == "OUTPUT_MATERIAL":
                    n.is_active_output = n == end
            t.links.new(mix.outputs[0], end.inputs[0])
            m.surface_render_method = "BLENDED"
        if name == "Mirror":
            b.inputs["Metallic"].default_value = 1
    return m


def move(x, y, z):
    return Matrix.Translation((x, y, z))


def turn(axis, deg):
    return Matrix.Rotation(math.radians(deg), 4, axis)


def smooth(n):
    """Side count to use for a coarse one."""
    return n if n >= 24 else 2 * n + 4


def curve(P, steps=2):
    """More points on a line: gentle bends become curves, bends over 70 degrees stay corners."""
    P = [Vector(q) for q in P]
    if len(P) < 3:
        return P
    soft = [False] + [(b - a).length > 1e-6 and (c - b).length > 1e-6 and (b - a).angle(c - b) < 1.22 for a, b, c in zip(P, P[1:], P[2:])] + [False]
    out = [P[0]]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]
        d = b - a
        if soft[i] or soft[i + 1]:
            along = lambda j: (P[j + 1] - P[j - 1]).normalized() * d.length if soft[j] else d
            u, v = along(i), along(i + 1)
            for t in [(k + 1) / (steps + 1) for k in range(steps)]:
                out.append(a * (2 * t ** 3 - 3 * t * t + 1) + u * (t ** 3 - 2 * t * t + t) + b * (3 * t * t - 2 * t ** 3) + v * (t ** 3 - t * t))
        out.append(b)
    return out


def spiral(cx, cz, r, start, turns, n=16):
    """Scroll of ironwork: points from the outer end (at angle start) to the eye."""
    return [(cx + r * (1 - .8 * i / n) * math.cos(math.radians(start + 360 * turns * i / n)), cz + r * (1 - .8 * i / n) * math.sin(math.radians(start + 360 * turns * i / n))) for i in range(n + 1)]


def ring(r, n=8, start=0.0, ry=None):
    """Points round a circle or an ellipse."""
    n = smooth(n)
    return [(r * math.cos(start + 2 * math.pi * i / n), (ry or r) * math.sin(start + 2 * math.pi * i / n)) for i in range(n)]


def arch(w, low, spring, n=8, rise=None):
    """Outline of an opening or panel with a round head."""
    h, n = w / 2, smooth(n)
    return [(-h, low), (h, low)] + [(h * math.cos(math.pi * i / n), spring + (rise or h) * math.sin(math.pi * i / n)) for i in range(n + 1)]


class Piece:
    def __init__(self, name, tile=3.0, fine=1.0):
        """tile = studs that one texture covers: smaller for small things. fine: below 1 for things repeated many times in a piece."""
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.name, self.rng, self.tile = name, random.Random(name), tile
        self.fine = fine
        self.lit = lambda co: (0, 0, 1)                # which way leaves take their light from
        self.m = None                                  # set to a Matrix to turn or move what is added next
        self.parts = {}
        self.sheets = None                             # lists of part names that get a set of pictures of their own; None = one set for all
        self.part(name)

    def part(self, name, pivot=(0, 0, 0)):
        """What is added next goes into an object of its own, turning round pivot."""
        self.bm, self.pivot = self.parts.setdefault(name, ({}, pivot))

    def _add(self, mat, part, grain=None, whole=None, chamfer=True, face=None, inside=False, known=False):
        """Texture coordinates by flat projection, grain along the longest side, then into the material's mesh."""
        if chamfer and not whole:                                  # a small chamfer on every hard edge; upholstery gets a rounder one
            part.normal_update()
            hard = [e for e in part.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .8]
            thin = min(max(v.co[i] for v in part.verts) - min(v.co[i] for v in part.verts) for i in range(3))
            fluffy = mat in ("Cloth", "Linen", "Leather", "Rag")
            if hard and thin > 1e-4:
                bmesh.ops.bevel(part, geom=hard, offset=min(thin * .2, self.tile * (.03 if fluffy else .009)), segments=2 if fluffy and thin > self.tile * .05 else 1,
                                affect="EDGES", clamp_overlap=True)
        if self.m:
            bmesh.ops.transform(part, matrix=self.m, verts=part.verts)
        if not known:
            bmesh.ops.recalc_face_normals(part, faces=part.faces)
        part.normal_update()
        if face and part.faces[:][0].normal.dot((self.m.to_3x3() if self.m else Matrix.Identity(3)) @ Vector(face)) < 0:
            inside = True
        if inside:                                     # Roblox draws only the side a face looks to
            bmesh.ops.reverse_faces(part, faces=part.faces)
        P = np.array([v.co for v in part.verts])
        g = int(np.argmax(np.ptp(P, 0))) if grain is None else grain
        du, dv = self.rng.random(), self.rng.random()
        part.verts.index_update()
        uv = part.loops.layers.uv.new("Tile")
        for f in part.faces:
            k = max(range(3), key=lambda i: abs(f.normal[i]))
            a, b = [i for i in range(3) if i != k]
            if b == g:
                a, b = b, a
            for l in f.loops:
                l[uv].uv = whole[l.vert.index] if whole else (l.vert.co[a] / self.tile + du, l.vert.co[b] / self.tile + dv)
        me = bpy.data.meshes.new("part")
        part.to_mesh(me)
        part.free()
        self.bm.setdefault(mat, bmesh.new()).from_mesh(me)
        bpy.data.meshes.remove(me)

    def box(self, mat, size, at, rot=(0, 0, 0), grain=None, chamfer=True):
        b = bmesh.new()
        bmesh.ops.create_cube(b, size=1)
        for v in b.verts:
            v.co = Vector(v.co[i] * size[i] for i in range(3))
        x, y, z = (math.radians(a) for a in rot)
        m = Matrix.Translation(at) @ Matrix.Rotation(z, 4, "Z") @ Matrix.Rotation(y, 4, "Y") @ Matrix.Rotation(x, 4, "X")
        bmesh.ops.transform(b, matrix=m, verts=b.verts)
        self._add(mat, b, grain, chamfer=chamfer)

    def rings(self, mat, rings, grain=None, caps=(True, True), chamfer=True, inside=False):
        """Skin over rings of points (all the same count). caps: close the first and last end; leave open what is hidden. inside: seen from within."""
        b = bmesh.new()
        R = [[b.verts.new(p) for p in r] for r in rings]
        n = len(R[0])
        Q = [[Vector(p) for p in r] for r in rings]     # which way is out: the sign of the volume, open ends closed in thought
        mid = sum((q for r in Q for q in r), Vector()) / (n * len(Q))
        vol = lambda a, b, c: (a - mid).dot((b - mid).cross(c - mid))
        v = sum(vol(lo[i], lo[(i + 1) % n], hi[(i + 1) % n]) + vol(lo[i], hi[(i + 1) % n], hi[i]) for lo, hi in zip(Q, Q[1:]) for i in range(n))
        v += sum(vol(Q[-1][0], Q[-1][i], Q[-1][i + 1]) - vol(Q[0][0], Q[0][i], Q[0][i + 1]) for i in range(1, n - 1))
        if not caps[0]:                                 # a nearly flat lid or floor looks up, whichever way it dips
            flat = [(hi[(i + 1) % n] - lo[i]).cross(hi[i] - lo[(i + 1) % n]) for lo, hi in zip(Q, Q[1:]) for i in range(n)]
            if abs(up := sum(f.z for f in flat)) > .9 * sum(f.length for f in flat):
                v = up
        for lo, hi in zip(R, R[1:]):
            for i in range(n):
                b.faces.new((lo[i], lo[(i + 1) % n], hi[(i + 1) % n], hi[i]))
        if caps[0]:
            b.faces.new(R[0][::-1])
        if caps[1]:
            b.faces.new(R[-1])
        self._add(mat, b, grain, chamfer=chamfer, inside=inside != (v < 0), known=True)

    def lathe(self, mat, outline, at, sides=6, caps=(False, False), inside=False):
        """outline = [(radius, height), ...] turned round the vertical line through at."""
        thick = max(r for r, _ in outline) / self.tile
        sides = max(6, round(self.fine * (sides + 2 if thick < .02 else sides + 6 if thick < .05 else smooth(sides) if thick < .25 else smooth(sides) + 12)))
        outline = [(max(q.x, .001), q.y) for q in curve([(r, z, 0) for r, z in outline], 1 if thick < .05 else 2)]
        turn = [2 * math.pi * i / sides for i in range(sides)]
        self.rings(mat, [[(at[0] + r * math.cos(t), at[1] + r * math.sin(t), at[2] + z) for t in turn] for r, z in outline], 2, caps, inside=inside)

    def extrude(self, mat, outline, axis, lo, hi, caps=(True, True)):
        """Flat outline pushed along an axis. Outline points are (y, z) for x, (x, z) for y, (x, y) for z."""
        put = {"x": lambda a, b, c: (c, a, b), "y": lambda a, b, c: (a, c, b), "z": lambda a, b, c: (a, b, c)}[axis]
        self.rings(mat, [[put(a, b, c) for a, b in outline] for c in (lo, hi)], "xyz".index(axis), caps)

    def tube(self, mat, path, r, sides=5, end=None, caps=(True, True)):
        """Round bar along points; r may run out to end."""
        P = curve(path, 0 if len(path) > 8 else 1 if r < self.tile * .02 else 2)
        turn = [2 * math.pi * i / k for k in [3 if sides < 3 else max(5, round(self.fine * (sides + 2 if r < self.tile * .02 else 2 * sides)))] for i in range(k)]
        rings, side = [], None
        for i, q in enumerate(P):
            d = (P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]).normalized()
            if side is None:
                side = d.cross((0, 0, 1) if abs(d.z) < 0.9 else (1, 0, 0))
            side = (side - d * side.dot(d)).normalized()
            up = d.cross(side)
            k = r if end is None else r + (end - r) * i / (len(P) - 1)
            rings.append([q + side * a + up * b for a, b in ((k * math.cos(t), k * math.sin(t)) for t in turn)])
        self.rings(mat, rings, None, caps, False)

    def ball(self, mat, size, at, sides=8, rows=5):
        """Egg shape of this size."""
        if max(size) > self.tile * .06:
            rows = round(rows * 2 * self.fine)
        else:
            sides = max(5, sides - 2) // 2 - 1             # ring() makes it 2n + 4
        z = [-math.cos(math.pi * (i + 0.35) / (rows - 0.3)) for i in range(rows)]
        self.rings(mat, [[(at[0] + a * size[0] / 2, at[1] + b * size[1] / 2, at[2] + h * size[2] / 2) for a, b in ring((1 - h * h) ** 0.5, sides)] for h in z], 2, chamfer=False)

    def leaf(self, mat, path, widths, thick, side):
        """Flat leaf along points, as wide as widths says at each; side = the direction of its width."""
        s = Vector(side).normalized()
        rows = []
        for i, q in enumerate(path):
            d = Vector(path[min(i + 1, len(path) - 1)]) - Vector(path[max(i - 1, 0)])
            up = d.cross(s).normalized() * thick / 2
            q, w = Vector(q), widths[i] / 2
            rows.append([q - s * w, q - up, q + s * w, q + up])
        self.rings(mat, rows, chamfer=False)

    def picture(self, mat, w, h, at, sides=0):
        """Upright sheet facing the front, filled by one whole texture. sides: an oval with this many corners instead."""
        x, y, z = at
        if sides:
            o = ring(.5, max(sides, 40))
            return self.sheet(mat, [(x + a * w, y, z + b * h) for a, b in o], (0, -1, 0), [(a + .5, b + .5) for a, b in o])
        self.sheet(mat, [(x - w / 2, y, z - h / 2), (x + w / 2, y, z - h / 2), (x + w / 2, y, z + h / 2), (x - w / 2, y, z + h / 2)], (0, -1, 0))

    def sheet(self, mat, corners, face, uv=((0, 0), (1, 0), (1, 1), (0, 1))):
        b = bmesh.new()
        b.faces.new([b.verts.new(c) for c in corners])
        self._add(mat, b, None, uv, face=face)

    def card(self, rows, spot, mat="Leaves"):
        """Leaves on a strip. rows: (left, right) from root to tip. spot: "bough", "grass" or "bush". One-sided: in the game its part is DoubleSided."""
        u0, v0, u1, v1 = {"bough": (0, .5, 1, 1), "grass": (0, 0, .5, .49), "bush": (.5, 0, 1, .49)}[spot]
        b, whole, n = bmesh.new(), [], len(rows) - 1
        V = []
        for i, row in enumerate(rows):
            V.append([b.verts.new(q) for q in row])
            t = i / n
            whole += [(u0 + (u1 - u0) * t, v0), (u0 + (u1 - u0) * t, v1)] if spot == "bough" else [(u0, v0 + (v1 - v0) * t), (u1, v0 + (v1 - v0) * t)]
        for lo, hi in zip(V, V[1:]):
            b.faces.new((lo[0], hi[0], hi[1], lo[1]))  # a bough's upper side
        self._add(mat, b, None, whole, chamfer=False, known=True)

    def hedge(self, feet, h, lean):
        """A row of grass along the points feet, h high."""
        b, whole, V = bmesh.new(), [], []
        long = sum((q - p).length for p, q in zip(feet, feet[1:]))
        span = min(1, long / (4 * h))
        u0 = self.rng.uniform(0, 1 - span)
        for i, q in enumerate(feet):
            u = u0 + span * i / (len(feet) - 1)
            k = self.rng.uniform(.2, .4) if i in (0, len(feet) - 1) else 1      # both ends run out low, no cut edge
            V.append((b.verts.new(q), b.verts.new(q + (lean + Vector((0, 0, h))) * k)))
            whole += [(u, .51), (u, .88)]
        for p, q in zip(V, V[1:]):
            b.faces.new((p[0], q[0], q[1], p[1]))
        self._add("Meadow", b, None, whole, chamfer=False, known=True)

    def hoop(self, mat, r0, r1, y0, y1, at=(0, 0), a0=0, a1=180, n=24):
        """Flat band bent round a centre (x, z), standing up and facing the front: an archivolt, or a ring with 0 to 360."""
        turn = [math.radians(a0 + (a1 - a0) * i / n) for i in range(n + 1)]
        self.rings(mat, [[(at[0] + r * math.cos(t), y, at[1] + r * math.sin(t)) for r, y in ((r0, y0), (r1, y0), (r1, y1), (r0, y1))] for t in turn], 1)

    def flutes(self, mat, r, z0, z1, at, n=14, top=None):
        """Fluted column shaft."""
        rows = []
        for z, k in ((z0, r), (z1, top or r)):
            rows.append([(at[0] + q * k * math.cos(t), at[1] + q * k * math.sin(t), z) for i in range(n) for t, q in ((2 * math.pi * (i + f) / n, q) for f, q in ((0, 1), (.3, 1), (.45, .92), (.65, .885), (.85, .92)))])
        self.rings(mat, rows, 2, (False, False), False)

    def clay(self, mat, c, faces):
        """A sculpted body from clay.py, thinned to this many triangles."""
        P, T, Q = c.skin()
        me = bpy.data.meshes.new("clay")
        me.from_pydata(P.tolist(), [], [f[::-1] for f in T.tolist() + Q.tolist()])
        o = bpy.data.objects.new("clay", me)
        bpy.context.scene.collection.objects.link(o)
        o.modifiers.new("Relax", "SMOOTH").iterations = 2
        o.modifiers["Relax"].factor = .4
        d = o.modifiers.new("Thin", "DECIMATE")
        d.ratio, d.use_collapse_triangulate = min(1, faces / max(1, len(T) + 2 * len(Q))), True
        thin = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        bpy.data.objects.remove(o)
        b = bmesh.new()
        b.from_mesh(thin)
        self._add(mat, b, chamfer=False, known=True, inside=b.calc_volume(signed=True) < 0)

    def candle(self, x, y, z, h, r):
        """Half-burnt candle with runs of wax. The game lights it: the wick ends at z + h."""
        t = z + h - r * .7
        self.lathe("Wax", [(r * 1.15, z), (r * 1.02, z + h * .15), (r, t - r * .5), (r * .9, t), (r * .6, t - r * .1), (r * .2, t - r * .25)], (x, y, 0), 7, (False, True))
        for i in range(4):
            a, k = self.rng.uniform(0, 6.3), self.rng.uniform(.25, .7)
            self.tube("Wax", [(x + math.cos(a) * r * .9, y + math.sin(a) * r * .9, t), (x + math.cos(a) * r, y + math.sin(a) * r, t - h * k * .5), (x + math.cos(a) * r * 1.02, y + math.sin(a) * r * 1.02, t - h * k)], r * .16, 3, r * .24)
        self.tube("Void", [(x, y, t - r * .3), (x + r * .1, y, z + h)], r * .1, 3)

    def leg(self, x, y, h, w=.2, mat="Wood"):
        """The mansion's furniture leg: foot, block, vase, block. Its top block ends at h."""
        k = w / .2
        a, b = min(.27 * k, h * .19), min(.47 * k, h * .33)
        self.lathe(mat, [(.06 * k, 0), (.112 * k, a * .3), (.105 * k, a * .6), (.055 * k, a * .82), (.085 * k, a)], (x, y, 0), caps=(True, False))
        self.box(mat, (w, w, b - a), (x, y, (a + b) / 2))
        t = h - min(.34 * k, h * .24)
        self.lathe(mat, [(q * k, b + (t - b) * u) for q, u in ((.09, 0), (.09, .06), (.055, .1), (.1, .3), (.122, .46), (.075, .72), (.052, .86), (.088, .9), (.088, .95), (.06, 1))], (x, y, 0))
        self.box(mat, (w * 1.2, w * 1.2, h - t), (x, y, (h + t) / 2))
        return (a + b) / 2                             # height of the lower block, where stretchers go

    def case(self, w, d, z0, z1, mat="Wood", foot=.3, top=.22, y=0):
        """Carcass of a cupboard: plinth, body, stepped cornice. w and d are the widest; returns body width, depth, bottom, top."""
        self.box(mat, (w - .06, d - .03, foot), (0, y, z0 + foot / 2))
        self.box(mat, (w - .22, d - .16, z1 - z0 - foot - top), (0, y + .05, (z0 + foot + z1 - top) / 2))
        self.box(mat, (w - .1, d - .06, top * .5), (0, y, z1 - top * .75))
        self.box(mat, (w, d, top * .5), (0, y, z1 - top * .25))
        self.box(mat, (w - .14, d - .1, .06), (0, y + .02, z0 + foot + .02))
        n = max(5, int(w / .22))                       # dentils under the cornice, a turned column up each front corner
        for i in range(n):
            self.box(mat, (.1, .08, .1), ((i - (n - 1) / 2) * (w - .3) / n, y - d / 2 + .1, z1 - top - .05))
        for s in (-1, 1):
            low, high = z0 + foot + .05, z1 - top - .02
            self.lathe(mat, [(.09, low), (.09, low + .1), (.05, low + .14), (.062, (low + high) / 2), (.05, high - .14), (.09, high - .1), (.09, high)], (s * (w / 2 - .12), y - d / 2 + .14, 0))
        return w - .22, y - d / 2 + .13, z0 + foot, z1 - top

    def door(self, w, h, at, knob=0, mat="Wood", field="Wood", thick=.07):
        """Panelled door lying on a front at y = at[1]. knob: -1 left, 1 right, 0 none."""
        x, y, z = at
        self.box(mat, (w, thick, h), (x, y - thick / 2, z))
        s = min(w, h) * .16
        self.rings(field, [[(x + a * (w / 2 - k), y - q, z + b * (h / 2 - k)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                           for k, q in ((s * .8, thick), (s * .9, thick + .03), (s * 1.1, thick + .03), (s * 1.25, thick + .006), (s * 1.5, thick + .006), (s * 2.1, thick + .04))], 2 if h > w else 0, caps=(False, True))
        if knob:
            kx = x + knob * (w / 2 - s * .4)
            self.box("Brass", (.1, .03, .36), (kx, y - thick - .01, z))
            self.ball("Brass", (.1, .1, .1), (kx, y - thick - .07, z + .06))
            self.box("Void", (.025, .02, .06), (kx, y - thick - .022, z - .09))

    def finish(self, path, pixels=1024):
        """The parts as objects in the open scene, sharing one set of baked pictures."""
        scene = bpy.context.scene
        used = [k for bm, _ in self.parts.values() for k in bm]
        P = np.array([v.co for bm, _ in self.parts.values() for b in bm.values() for v in b.verts])
        big = float(np.ptp(P, 0).max())
        slots = {k: material(k, big) for k in dict.fromkeys(used) if k in MATS}
        objs, baked = [], []
        for name, (bm, pivot) in self.parts.items():
            if not bm:
                continue
            me = bpy.data.meshes.new(name)
            whole = bmesh.new()
            for i, (mat, b) in enumerate(bm.items()):
                for f in b.faces:
                    f.material_index = i
                part = bpy.data.meshes.new("part")
                b.to_mesh(part)
                b.free()
                whole.from_mesh(part)
                me.materials.append(plain(mat) if mat in PLAIN else slots[mat])
            whole.to_mesh(me)
            me.transform(Matrix.Translation(-Vector(pivot)))
            o = bpy.data.objects.new(name, me)
            o.location = pivot
            scene.collection.objects.link(o)
            me.shade_smooth()
            me.set_sharp_from_angle(angle=math.radians(50))
            o.modifiers.new("Normals", "WEIGHTED_NORMAL").keep_sharp = True   # flat faces stay flat beside their chamfers
            bpy.context.view_layer.update()
            me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
            o.modifiers.clear()
            o.data = me
            if "Leaves" in bm:                         # lit as one soft mass, not as single flat cards
                me.normals_split_custom_set_from_vertices([Vector(self.lit(v.co)).normalized() for v in me.vertices])
            me.calc_loop_triangles()
            objs.append(o)
            flat = [k in PLAIN for k in bm]
            assert all(flat) or not any(flat), f"{name}: glass and glowing things need a part of their own"
            if not any(flat):
                baked.append(o)

        bpy.context.view_layer.update()
        budget.thin(objs, budget.limit(self.name))
        for group in [[o for o in baked if o.name in names] for names in self.sheets] if self.sheets else [baked]:
            tag = "" if group[0] is baked[0] else "_" + group[0].name
            for o in group:
                o.select_set(True)
                o.data.uv_layers.active = o.data.uv_layers.new(name="UVMap")
            bpy.context.view_layer.objects.active = group[0]
            bpy.ops.object.mode_set(mode="EDIT")           # all parts share one picture
            bpy.ops.mesh.select_all(action="SELECT")
            bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=6 / pixels)
            bpy.ops.object.mode_set(mode="OBJECT")
            bpy.ops.object.duplicate()                     # baked as one mesh: part by part, each one's margin would run over the others
            if len(group) > 1:
                bpy.ops.object.join()
            whole = bpy.context.view_layer.objects.active
            for o in objs:                                 # two skins in one place would shade each other in blotches
                o.hide_render = o in group or o not in baked
            scene.render.engine, scene.cycles.samples, scene.cycles.device = "CYCLES", 16, "CPU"
            look = bpy.data.materials.new(self.name + tag)       # the finished look: one material, one set of pictures and coordinates
            look.use_nodes = look.use_backface_culling = True
            nt = look.node_tree
            b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
            for kind, socket in (("color", "Base Color"), ("rough", "Roughness"), ("metal", "Metallic"), ("normal", "Normal")):
                im = bpy.data.images.new(f"{self.name}{tag}_{kind}", pixels, pixels)
                if kind != "color":
                    im.colorspace_settings.name = "Non-Color"
                for m in slots.values():
                    n = m.node_tree.nodes
                    t = n.get("target") or n.new("ShaderNodeTexImage")
                    t.name, t.image, n.active = "target", im, t
                    m.node_tree.links.new(n[m["ends"][kind]].outputs[0], n[m["end"]].inputs[0])
                scene.cycles.samples = 16 if kind == "color" else 4
                bpy.ops.object.bake(type="NORMAL" if kind == "normal" else "EMIT", margin=6)
                if kind == "normal":                       # a stray pixel that leans flat over shows as a black dot: its neighbours' instead
                    px = np.array(im.pixels[:]).reshape(pixels, pixels, 4)
                    near = np.stack([np.roll(px, (y, x), (0, 1)) for y in (-2, 0, 2) for x in (-2, 0, 2) if x or y])
                    stray = (px[..., 2] < .62) & (np.median(near[..., 2], 0) > .75)
                    px[stray] = np.median(near, 0)[stray]
                    im.pixels[:] = px.ravel()
                im.filepath_raw, im.file_format = f"{path}{tag}_{kind}.png", "PNG"
                im.save()
                t = nt.nodes.new("ShaderNodeTexImage")
                t.image = im
                if kind == "normal":
                    nm = nt.nodes.new("ShaderNodeNormalMap")
                    nt.links.new(t.outputs[0], nm.inputs["Color"])
                    t = nm
                nt.links.new(t.outputs[0], b.inputs[socket])
            bpy.data.objects.remove(whole)
            for o in objs:
                o.hide_render = False
            for o in group:
                for f in o.data.polygons:
                    f.material_index = 0
                o.data.materials.clear()
                o.data.materials.append(look)
                o.data.uv_layers.remove(o.data.uv_layers["Tile"])
                o.select_set(False)
        return objs

    def save(self, size=None, pixels=1024, floor=True):
        here = os.path.dirname(os.path.abspath(os.sys.argv[os.sys.argv.index("--python") + 1]))
        n = 1
        while os.path.exists(os.path.join(here, f"{self.name}_v{n:02}.blend")):
            n += 1
        if n > 1 and os.environ.get("REDO"):           # make the newest version again instead of a new one
            n -= 1
        path = os.path.join(here, f"{self.name}_v{n:02}")
        objs = self.finish(path, pixels)
        P = np.array([o.matrix_world @ v.co for o in objs for v in o.data.vertices])
        tris = sum(len(p.vertices) - 2 for o in objs for p in o.data.polygons)
        got = np.ptp(P, 0)[[0, 2, 1]]
        print("PIECE", self.name, "tris", tris, "parts", len(objs), "size X*Y*Z", np.round(got, 2), "floor", round(P[:, 2].min(), 3))
        assert tris <= budget.limit(self.name) * 1.05, f"{tris} triangles, at most {budget.limit(self.name)}"
        assert not floor or abs(P[:, 2].min()) < 0.03, f"does not stand on the floor: {P[:, 2].min()}"
        assert size is None or all(abs(a - b) <= max(.06, b * .04) for a, b in zip(got, size)), f"size {got}, wanted {size}"

        # axis_forward Z: Blender's -Y (our front) becomes Roblox's -Z
        bpy.ops.export_scene.fbx(filepath=path + ".fbx", axis_forward="Z", axis_up="Y", bake_space_transform=True,
                                 path_mode="COPY", embed_textures=True, mesh_smooth_type="FACE", bake_anim=False)
        bpy.ops.file.pack_all()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=path + ".blend", compress=True)
