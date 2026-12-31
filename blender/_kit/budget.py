"""How many triangles a piece may have: the more often it stands in the house, the lighter it must be.

Roblox takes 20,000 a mesh at most; what the players' computers feel is copies x triangles, so one kind of thing
may cost the house about 30,000 in all, and a single piece 6,000. The fine carving is in the normal map.
"""
import math

# copies in the house: docs/blender-models.md, and a guess for the pieces the house is built from
COPIES = {
    "Crate": 8, "FuseBox": 4, "HideWardrobe": 21, "HideTable": 6,
    "bed": 2, "fourPoster": 2, "ironBed": 2, "childBed": 2, "dressingTable": 3, "chair": 29, "gothicChair": 4, "armchair": 5, "gardenBench": 2,
    "smallTable": 8, "workbench": 3, "shelf": 14, "shelfEmpty": 6, "cabinet": 14, "drawer": 10, "displayCase": 2, "wineRack": 9, "counter": 4,
    "bathtub": 2, "barrel": 23, "wineCask": 2, "boxPile": 9, "clothesline": 2, "washtub": 3, "meatRack": 2, "coffin": 8, "sarcophagus": 4, "mourner": 5,
    "fireplace": 2, "fireplaceOak": 2, "fireplaceBlack": 1, "fireplaceGrey": 1, "trophy": 1, "bookPile": 2, "vase": 1, "goblets": 1, "clock": 8, "pedestal": 21, "statuette": 11, "bust": 5, "planter": 10, "painting": 21, "painting2": 20, "painting3": 20, "mirror": 7, "rug": 17, "toyBlocks": 2,
    "candle": 11, "Candelabra": 14, "standingCandelabra": 11, "Wallsconce": 30, "Chandelier": 4, "Asset_CeilingLight": 16, "oilLamp": 4, "Cobwebs": 30,
    "Pine": 340, "DeadTree": 25, "Verge": 60, "Road": 30, "Pole": 16, "Lawn": 62, "Gravel": 6, "GravelSide": 6, "GravelCorner": 6, "GravelDrive": 6,
    "Leaf": 20, "Doorway": 20, "Archway": 3, "ArchwayNarrow": 4, "Window": 24, "Curtain": 24, "WindowBoards": 8, "Asset_Baluster": 120, "Asset_Newel": 12,
    "Asset_IronPanel": 12, "Handrail": 20, "Gallerypost": 14, "Landingpost": 2, "Galleryarch": 12, "StairCurved": 1, "StairStraight": 3, "OfferingStand": 4, "HallPlant": 4,
}
MORE = {"Car": 2.1, "Pine": 1.6, "Verge": 3.4, "Lawn": 2.9, "MansionFront": 4, "HideWardrobe": 2, "Radio": 1.4, "PedlarDrapes": 3.2, "PedlarWear": 6.4, "PedlarTable": 2, "chair": 1.6, "Candelabra": 1.8, "standingCandelabra": 1.2, "barrel": 1.9, "Chandelier": 1.5, "LionHead": 1.3, "MusicBox": 1.4, "fireplace": 1.4, "fireplaceOak": 1.4, "fireplaceBlack": 1.4, "fireplaceGrey": 1.4, "fireplace_own": 1.2, "fireplaceOak_own": 1.2, "fireplaceBlack_own": 1.2, "fireplaceGrey_own": 1.2, "trophy": 1.2, "rockingHorse": 1.4, "SilverLocket": 1.6, "Altar": 1.3, "HunterRig": 2, "Leaf": 1.6, "Doorway": 2.6, "Gallerypost": 1.5, "Asset_Baluster": 1.6, "Asset_Newel": 1.3, "StairCurved": 3.5, "StairStraight": 1.4, "StairWalls": 3, "LionGate": 3, "gate": 1.5, "FrontDoor": 2.4, "DoorFrame": 2.1, "PorcelainDoll": 1.5, "PorcelainDoll_own": 1}      # looked at from close by


def limit(name):
    return int(min(max(30000 / COPIES.get(name, 1), 500), 6000) * MORE.get(name, 1))


MESH = 19900                                            # Roblox refuses a mesh over 20,000


def thin(objs, most):
    """Brings the objects (Blender meshes) under the limit together: flat areas lose their needless edges first, then the rest thins out."""
    import bpy

    def change(o, **k):
        mod = o.modifiers.new("Thin", "DECIMATE")
        for a, b in k.items():
            setattr(mod, a, b)
        me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
        o.modifiers.clear()
        o.data = me

    def count():
        return [sum(len(p.vertices) - 2 for p in o.data.polygons) for o in objs]

    def cap():
        for o, t in zip(objs, count()):
            if t > MESH:
                change(o, ratio=MESH / t * .995, use_collapse_triangulate=True)

    if sum(count()) <= most:
        return cap()
    raw = sum(count())
    for o in objs:
        change(o, decimate_type="DISSOLVE", angle_limit=math.radians(4), delimit={"MATERIAL", "UV"})
    tris = count()
    print("THIN", raw, "flat", sum(tris), "limit", most)
    if sum(tris) <= most:
        return cap()
    small = sum(t for t in tris if t < 200)
    for o, t in zip(objs, tris):
        if t >= 200:
            change(o, ratio=(most - small) / (sum(tris) - small) * .995, use_collapse_triangulate=True)
    cap()
