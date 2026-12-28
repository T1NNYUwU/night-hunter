"""People and animals sculpted from clay.py, shared by several pieces. Sizes are for a head 1 high; c.at puts them in place."""
import math

from mathutils import Matrix, Vector


def head(c, eyes="closed", age=0., neck=True, ears=True):
    """Woman's head, chin at z = 0, crown at 1, facing the front (-y). age: 0 young, 1 hollow. eyes: closed, open (leaves room for eyeballs) or blank."""
    # skull and jaw
    c.ball((0, .075, .645), (.70, .84, .70), k=0)
    c.ball((0, -.12, .44), (.55, .52, .72), k=.12)
    c.limb([(.255, .02, .36), (.225, -.05, .2), (.12, -.2, .085), (0, -.27, .06)], [.07, .062, .06, .06], k=.1, pair=True)
    c.ball((0, -.17, .2), (.36, .36, .34), k=.1)
    c.ball((0, -.31, .068), (.13, .11, .1), k=.07)
    # cheeks and brow
    c.ball((.175, -.245, .385), (.2, .2, .17), k=.1, pair=True)
    c.limb([(.05, -.35, .57), (.14, -.335, .6), (.235, -.24, .575)], [.03, .03, .025], k=.07, pair=True)
    c.ball((.215, -.28, .27), (.14, .12, .2), k=.09, cut=True, pair=True) if age > .5 else None
    # eyes
    c.ball((.128, -.43, .505), (.185, .19, .115), rot=(0, 6, 0), k=.07, cut=True, pair=True)
    c.ball((.128, -.283, .5), (.148, .15, .14), k=.012, pair=True)
    if eyes == "closed":
        lid = [(.062, -.334, .484), (.1, -.362, .466), (.14, -.363, .463), (.195, -.318, .48)]
        c.limb(lid, [.007, .012, .012, .007], k=.012, pair=True)
        c.limb([(x, y - .012, z - .013) for x, y, z in lid], .0045, k=.008, cut=True, pair=True)
    else:
        c.limb([(.058, -.33, .487), (.09, -.366, .527), (.135, -.375, .54), (.18, -.342, .525), (.206, -.305, .495)], [.009, .014, .015, .014, .009], k=.012, pair=True)
        c.limb([(.058, -.33, .487), (.095, -.356, .463), (.14, -.358, .456), (.18, -.333, .468), (.206, -.305, .495)], [.007, .009, .01, .009, .007], k=.012, pair=True)
    c.limb([(.07, -.34, .54), (.13, -.366, .566), (.2, -.315, .54)], .006, k=.02, cut=True, pair=True)
    # nose
    c.limb([(0, -.345, .565), (0, -.372, .49), (0, -.412, .405), (0, -.45, .345)], [.032, .026, .03, .034], k=.045)
    c.ball((.04, -.405, .333), (.055, .085, .055), rot=(0, 0, 12), k=.022, pair=True)
    c.ball((.024, -.425, .309), (.024, .042, .02), k=.01, cut=True, pair=True)
    # mouth
    c.ball((0, -.315, .215), (.24, .17, .19), k=.08)
    c.limb([(0, -.4, .29), (0, -.408, .245)], [.012, .014], k=.02, cut=True)
    c.limb([(0, -.401, .226), (.026, -.404, .234), (.06, -.38, .221), (.094, -.343, .207)], [.015, .016, .013, .005], k=.014, pair=True)
    c.limb([(0, -.397, .187), (.04, -.387, .189), (.088, -.345, .203)], [.022, .019, .005], k=.014, pair=True)
    c.limb([(0, -.428, .209), (.028, -.424, .213), (.062, -.396, .208), (.1, -.35, .204)], [.006, .006, .006, .004], k=.007, cut=True, pair=True)
    c.ball((0, -.395, .137), (.13, .06, .04), k=.04, cut=True)
    if ears:
        c.ball((.335, .055, .44), (.05, .135, .215), rot=(-12, 0, 14), k=.02, pair=True)
        c.ball((.362, .045, .455), (.03, .075, .12), rot=(-12, 0, 14), k=.02, cut=True, pair=True)
    if neck:
        c.limb([(0, .1, .3), (0, .11, .05), (0, .15, -.3)], [.19, .165, .19], k=.09)
        c.limb([(.2, .12, .3), (.12, .0, .0), (.035, -.03, -.27)], [.03, .035, .03], k=.07, pair=True)


def hand(c, curl=(8, 14, 10), spread=5, thumb=(-26, 12)):
    """Right hand pointing up (+z), wrist at 0, 1 long, palm to the front (-y), thumb on +x. curl = bend of the three joints in degrees towards the palm."""
    at = c.at.copy()
    c.limb([(0, .0, -.18), (0, 0, .02)], [.105, .108], k=.06, flat=((0, 1, 0), .74))
    c.limb([(.07, 0, .1), (.13, 0, .42)], [.1, .078], k=.08, flat=((0, 1, 0), .7))
    c.limb([(-.05, 0, .1), (-.105, 0, .4)], [.1, .072], k=.08, flat=((0, 1, 0), .74))
    c.limb([(.01, .0, .12), (.02, .0, .44)], [.1, .08], k=.08, flat=((0, 1, 0), .74))
    c.ball((.115, -.05, .16), (.14, .13, .26), rot=(0, -14, 0), k=.06)        # ball of the thumb
    c.ball((-.09, -.045, .16), (.12, .1, .28), k=.06)
    for i, (fx, z, long, r) in enumerate(((.135, .455, .43, .046), (.045, .48, .49, .048), (-.045, .465, .45, .045), (-.128, .42, .35, .039))):
        a = math.radians(spread * (1.4 - i))
        d, q, pts, bend = Vector((math.sin(a), 0, math.cos(a))), Vector((fx, -.005, z)), [], 0
        pts.append(q - d * .06)
        pts.append(q.copy())
        for part, b in zip((.46, .3, .24), curl):
            bend += math.radians(b)
            q = q + Vector((d.x * math.cos(bend), -math.sin(bend), d.z * math.cos(bend))) * long * part
            pts.append(q.copy())
        rad = [r, r * 1.04, r * .97, r * .88, r * .74]
        for a0, a1, r0, r1 in zip(pts, pts[1:], rad, rad[1:]):
            c.limb([a0, (a0 + a1) / 2, a1], [r0, (r0 + r1) / 2 * .97, r1], k=.022, smooth=3)
        n = Vector((0, math.cos(bend), math.sin(bend) * d.z))
        c.ball(pts[-1] + n * r * .5 - (pts[-1] - pts[-2]).normalized() * r * .1, (r * 1.0, r * .6, r * 1.3), rot=(math.degrees(bend), 0, 0), k=.008)
    b, e = math.radians(thumb[0]), math.radians(thumb[1])
    q = Vector((.13, -.045, .13))
    d = Vector((-math.sin(b), -math.sin(e), math.cos(b))).normalized()
    pts = [q, q + d * .2, q + d * .33 + Vector((-.012, 0, 0)), q + d * .45 + Vector((-.03, 0, .01))]
    for a0, a1, r0, r1 in zip(pts, pts[1:], (.066, .054, .052), (.054, .052, .036)):
        c.limb([a0, a1], [r0, r1], k=.03)
    c.at = at


def scale(x, y=None, z=None):
    return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))


def spot(x, y, z, k=1., tilt=0., turn=0.):
    """Place and size, for c.at: tilt bows the front down, turn looks to the side."""
    return Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Rotation(math.radians(tilt), 4, "X") @ scale(k)


def praying(p, mat, Clay, base, bow=22, faces=(4600, 3800, 3000, 1700), back=1.2):
    """Mantled woman, 6.1 high, hands together before her breast. Feet at the origin of base. back: how far the figure goes behind it."""
    gown = Clay((-1.25, -1.2, 0), (1.25, back, 4.9), .022, base)
    gown.fold([(0, 1.0, .92, 0, .17), (.35, .9, .82, 0, .15), (1.4, .72, .64, .02, .12), (2.7, .56, .47, .04, .08), (3.35, .45, .36, .04, .045), (4.0, .53, .4, .02, .03), (4.6, .56, .36, .04, .02)], 9, turn=.12, seed=4)
    for s in (-1, 1):                                    # toes under the hem
        gown.ball((s * .24, -.82, .07), (.3, .5, .2), k=.03)
    gown.both = True
    # sleeves: tight to the elbow, then hanging wide
    gown.limb([(.46, .05, 4.4), (.66, -.02, 3.95), (.72, -.2, 3.52)], [.2, .2, .22], k=.08)
    gown.limb([(.72, -.2, 3.52), (.46, -.52, 3.68), (.2, -.72, 3.86)], [.21, .19, .15], k=.06)
    gown.limb([(.62, -.3, 3.45), (.5, -.45, 3.1), (.44, -.5, 2.55), (.42, -.48, 2.2)], [.17, .15, .11, .02], k=.12, flat=((.75, -.65, 0), .5))
    gown.limb([(.4, -.56, 3.6), (.33, -.6, 3.15), (.31, -.56, 2.75)], [.14, .12, .02], k=.07, flat=((.75, -.65, 0), .6))
    for i in range(3):                                   # creases round the elbow and down the sleeve
        gown.score([(.95 - i * .13, -.1, 3.66 - i * .03), (.74 - i * .13, -.4, 3.5 + i * .02), (.6 - i * .1, -.5, 3.3)], .05, .022, reach=.5)
        gown.score([(.62 - i * .1, -.5, 3.5), (.56 - i * .08, -.5, 3.0), (.46 - i * .03, -.5, 2.4)], .045, .025, reach=.3)
    p.clay(mat, gown, faces[0])

    top = Clay((-1.1, -.95, 2.4), (1.1, min(back, 1.0), 6.2), .0135, base)
    # mantle: over the head, open in front, falling down the back
    top.fold([(2.42, .98, .78, .16, .1), (3.2, .96, .7, .14, .08), (4.0, .92, .58, .1, .05), (4.4, .8, .5, .1, .035), (4.72, .56, .42, .08, .02), (5.0, .32, .3, .04, 0)], 13, turn=.2, seed=9)
    hood = spot(0, -.17, 4.98, .8, bow)
    top.at = hood
    top.ball((0, .1, .6), (.94, 1.06, 1.06), k=.2)
    top.limb([(0, .2, .45), (0, .3, -.2)], [.44, .5], k=.2)
    top.limb([(0, -.55, .45), (0, -.5, .1), (0, -.6, -.35)], [.3, .25, .15], k=.05, cut=True)
    top.ball((0, -.42, .5), (.66, .7, .92), k=.04, cut=True)
    top.at = Matrix.Identity(4)
    top.limb([(0, -.95, 4.72), (0, -.8, 3.7), (0, -.85, 2.3)], [.3, .5, .78], k=.05, cut=True)
    top.both = True
    top.at = hood                                         # the folded edge that frames the face
    top.limb([(0, -.29, 1.05), (.22, -.27, .98), (.37, -.22, .7), (.385, -.17, .4), (.33, -.15, .08), (.3, -.2, -.22)], [.05, .05, .045, .04, .045, .05], k=.06)
    for i in range(4):
        top.score([(.6, -.12 + i * .13, .95), (.6, .1 + i * .14, .55), (.6, .16 + i * .15, .0), (.6, .16 + i * .17, -.5)], .05, .02, along=(1, 0, 0), reach=.45)
    p.clay(mat, top, faces[1])

    face = Clay((-.36, -.8, 4.6), (.36, .2, 6.0), .0075, base)
    face.at = hood
    head(face, ears=False)
    face.limb([(0, .0, .98), (.17, -.0, .93), (.3, .04, .72), (.33, .08, .4)], [.1, .11, .11, .08], k=.05, pair=True)      # hair parted in the middle
    for i in range(4):
        face.limb([(.015 + i * .006, -.345 + i * .03, .87 + i * .032), (.17 + i * .012, -.29 + i * .03, .8 + i * .036), (.295 + i * .012, -.12 + i * .03, .57 + i * .035), (.31, -.01 + i * .02, .3)], .032, k=.01, pair=True)
    p.clay(mat, face, faces[2])

    palms = Clay((-.35, -1.05, 3.5), (.35, -.35, 4.75), .0095, base)
    palms.both = True
    palms.at = Matrix.Translation((.004, -.74, 3.93)) @ Matrix.Rotation(math.radians(14), 4, "X") @ Matrix.Rotation(math.radians(-90), 4, "Z") @ scale(-.64, .64, .64) @ Matrix.Translation((0, .06, 0))
    hand(palms, (1, 2, 2), .8, (-4, 0))
    p.clay(mat, palms, faces[3])


def skull(c):
    """Human skull with its jaw, 1 high, facing the front."""
    c.ball((0, .1, .665), (.7, .87, .66), k=0)
    c.ball((0, -.13, .56), (.56, .5, .5), k=.1)
    c.ball((0, .1, .42), (.5, .6, .3), k=.1)
    c.ball((0, -.22, .35), (.36, .32, .34), k=.07)
    c.ball((.375, -.12, .56), (.16, .36, .3), k=.08, cut=True, pair=True)
    c.limb([(.03, -.335, .575), (.15, -.34, .605), (.275, -.25, .56), (.285, -.2, .48)], [.034, .038, .036, .03], k=.05, pair=True)
    c.limb([(.12, -.33, .37), (.23, -.28, .4), (.315, -.1, .425), (.325, .08, .43)], [.05, .052, .03, .028], k=.04, pair=True)
    c.ball((.142, -.36, .485), (.2, .34, .175), rot=(0, 10, 0), k=.03, cut=True, pair=True)
    c.limb([(0, -.33, .56), (0, -.375, .48), (0, -.4, .445)], [.04, .032, .022], k=.03)
    c.limb([(0, -.42, .42), (.032, -.41, .335)], [.022, .034], k=.012, cut=True, pair=True)
    c.ball((0, -.28, .36), (.05, .2, .16), k=.02, cut=True)
    c.limb([(0, -.36, .27), (.09, -.33, .27), (.15, -.2, .28)], .045, k=.05, pair=True)                                      # upper gum
    c.limb([(0, -.325, .045), (.09, -.3, .05), (.19, -.12, .1), (.25, .02, .17), (.27, .05, .3), (.27, .03, .42)], [.055, .055, .05, .05, .04, .03], k=.04, pair=True)
    c.limb([(0, -.33, .1), (.09, -.31, .1), (.15, -.18, .12)], .035, k=.04, pair=True)                                       # lower gum
    for i in range(6):
        x = .019 + i * .031
        y = -.375 + 4.4 * x * x
        c.limb([(x, y + .012, .25), (x, y, .178)], [.013, .0175], k=.006, pair=True)
        c.limb([(x * .95, y + .03, .11), (x * .95, y + .022, .163)], [.013, .016], k=.006, pair=True)


def paw(c, x, y, z, k=1., claws=True):
    """Lion's paw, the wrist above (x, y, z); four toes to the front."""
    c.ball((x, y - .1 * k, z + .13 * k), (.42 * k, .56 * k, .32 * k), k=.08 * k)
    for i, (dx, dy) in enumerate(((-.145, .05), (-.05, 0), (.05, 0), (.145, .05))):
        c.limb([(x + dx * k * .85, y + (dy - .2) * k, z + .19 * k), (x + dx * k, y + (dy - .34) * k, z + .17 * k), (x + dx * 1.05 * k, y + (dy - .43) * k, z + .08 * k)], [.075 * k, .082 * k, .066 * k], k=.02 * k)
        if claws:
            c.limb([(x + dx * 1.05 * k, y + (dy - .47) * k, z + .1 * k), (x + dx * 1.08 * k, y + (dy - .54) * k, z + .03 * k)], [.026 * k, .006 * k], k=.006 * k)


def lion(c, depth=1., coats=(128, 102, 78, 56), seed=3):
    """Lion's head, 1 wide without its mane, middle of the skull at 0, facing the front. Use with c.both."""
    import random
    rng = random.Random(seed)
    mid = Vector((0, .3 * depth, -.06))
    c.ball(mid, (1.62, 1.3 * depth, 1.82), k=.1)
    c.ball((0, .02, .1), (.98, 1.0, .88), k=.1)
    c.mark()
    # the mane: coats of locks laid from the back to the face, like tiles
    for coat, phi0 in enumerate(coats):
        n = (7, 8, 8, 8)[coat % 4]
        for i in range(n):
            a = 180 * (i + (.5 if coat % 2 else .12)) / n + rng.uniform(-4, 4)
            long, s = rng.uniform(44, 56), rng.choice((-1, 1)) * rng.uniform(6, 10)
            guide = []
            for t in (0, .25, .5, .75, 1):
                th = math.radians(max(1.5, a + 26 * t * t * math.sin(math.radians(a)) + s * math.sin(t * 5.2)))
                ph = math.radians(phi0 + long * t)
                d = Vector((math.sin(ph) * math.sin(th), -math.cos(ph), math.sin(ph) * math.cos(th)))
                guide.append((mid + d * 1.6, -d))
            c.lock(guide, .145 if coat < 3 else .12, lift=.75)
    # muzzle: short, broad and square
    c.limb([(0, -.12, .36), (0, -.44, .24), (0, -.74, .09)], [.25, .2, .155], k=.12)
    c.ball((0, -.5, -.1), (.6, .78, .52), k=.12)
    c.ball((.3, -.26, -.04), (.42, .58, .5), k=.14, pair=True)
    c.ball((.135, -.72, -.1), (.31, .4, .29), k=.05, pair=True)                                                              # whisker pads
    c.limb([(.05, -.7, -.34), (.2, -.48, -.33), (.33, -.16, -.24)], [.13, .13, .16], k=.08, pair=True)
    c.ball((0, -.75, -.34), (.28, .28, .24), k=.05)
    # nose, a broad triangle
    c.limb([(0, -.87, .075), (.095, -.83, .085)], [.06, .05], k=.03, pair=True)
    c.ball((0, -.9, .02), (.17, .1, .15), k=.03)
    c.ball((.075, -.915, .035), (.075, .08, .042), rot=(0, 25, 0), k=.015, cut=True, pair=True)
    c.score([(0, -.9, -.03), (0, -.9, -.2)], .022, .035, reach=.2)
    c.score([(0, -.9, -.21), (.1, -.88, -.265), (.21, -.75, -.255), (.31, -.5, -.19)], .03, .05, reach=.25, pair=True)
    # eyes under a heavy brow
    c.ball((.235, -.55, .215), (.25, .28, .17), rot=(0, -14, 0), k=.06, cut=True, pair=True)
    c.ball((.23, -.385, .205), (.19, .19, .17), k=.012, pair=True)
    c.ball((.222, -.48, .205), (.05, .035, .05), k=.01, cut=True, pair=True)
    c.limb([(.12, -.53, .15), (.17, -.505, .235), (.26, -.475, .265), (.35, -.38, .245)], [.012, .026, .026, .012], k=.015, pair=True)
    c.limb([(.12, -.53, .15), (.19, -.5, .14), (.27, -.465, .15), (.35, -.38, .235)], [.012, .02, .02, .01], k=.015, pair=True)
    c.limb([(.07, -.5, .3), (.18, -.48, .365), (.3, -.42, .385), (.42, -.24, .33)], [.05, .06, .055, .04], k=.05, pair=True)
    c.score([(.04, -.5, .3), (.03, -.4, .5)], .035, .025, reach=.3, pair=True)
    for i in range(3):                                   # whisker lines
        c.score([(.08, -.85, -.07 - i * .045), (.19, -.8, -.06 - i * .055), (.27, -.65, -.05 - i * .055)], .014, .014, reach=.25, pair=True)
    # ears
    c.ball((.44, -.1, .53), (.3, .16, .32), rot=(0, 28, -18), k=.03, pair=True)
    c.ball((.435, -.18, .54), (.19, .14, .21), rot=(0, 28, -18), k=.02, cut=True, pair=True)


def deer(c):
    """Stag's skull without the jaw, snout to the front, 1.6 long, the brain case at 0."""
    c.ball((0, .1, .03), (.46, .6, .42), k=0)
    c.ball((0, -.2, .08), (.47, .56, .3), k=.1)
    c.limb([(0, -.35, .02), (0, -.75, -.06), (0, -1.15, -.13)], [.18, .125, .085], k=.08)
    c.limb([(.045, -.3, .19), (.045, -.7, .075), (.03, -1.08, -.005)], [.04, .042, .03], k=.03, pair=True)
    c.limb([(.09, -1.0, -.12), (.07, -1.25, -.17), (.035, -1.46, -.21)], [.045, .035, .022], k=.03, pair=True)
    c.limb([(.15, -.42, -.03), (.12, -.8, -.12), (.085, -1.1, -.16)], [.06, .06, .035], k=.05, pair=True)
    c.ball((0, -1.2, -.05), (.11, .42, .14), rot=(10, 0, 0), k=.02, cut=True)
    c.limb([(.17, -.52, .0), (.2, -.38, .0)], [.02, .03], k=.03, cut=True, pair=True)
    ringed = [(.225 + .045 * math.cos(t) * 0 + (.02 if math.sin(t) > 0 else .0), -.2 + .125 * math.cos(t), .055 + .115 * math.sin(t)) for t in [i * math.pi / 6 for i in range(13)]]
    c.ball((.3, -.215, .055), (.3, .2, .185), k=.02, cut=True, pair=True)
    c.limb(ringed, .03, k=.02, pair=True, smooth=2)
    c.limb([(.2, -.44, -.05), (.265, -.22, -.08), (.215, .12, -.06)], [.035, .03, .035], k=.03, pair=True)
    for i in range(6):
        c.limb([(.13 - i * .006, -.5 - i * .085, -.12 - i * .012), (.13 - i * .006, -.5 - i * .085, -.2 - i * .01)], [.03, .024], k=.01, pair=True)
    c.limb([(.12, .02, .16), (.15, .06, .34)], [.085, .075], k=.05, pair=True)


def horse(c):
    """Carved horse at the gallop, 3 high at the poll; the hooves reach z = .36 at y = -1.42 and 1.34. Use with c.both."""
    c.limb([(0, .55, 1.84), (0, 0, 1.74), (0, -.5, 1.82)], [.36, .335, .34], k=0)
    c.ball((.12, .7, 1.86), (.5, .7, .72), k=.1)
    c.ball((.1, -.64, 1.76), (.42, .56, .64), k=.1)
    c.limb([(0, -.5, 2.0), (0, -.84, 2.38), (0, -1.05, 2.74), (0, -1.16, 2.93)], [.29, .22, .155, .11], k=.1, flat=((1, 0, 0), .74))
    # head: long bony face, round cheek, soft muzzle
    c.limb([(0, -1.15, 2.95), (0, -1.36, 2.78), (0, -1.6, 2.52), (0, -1.74, 2.37)], [.1, .1, .078, .072], k=.04)
    c.ball((.045, -1.28, 2.74), (.13, .33, .34), rot=(-35, 0, 0), k=.05)
    c.limb([(0, -1.34, 2.62), (0, -1.55, 2.42), (0, -1.68, 2.29)], [.085, .055, .05], k=.05)
    c.ball((.03, -1.765, 2.365), (.12, .14, .15), k=.03)
    c.ball((.066, -1.81, 2.395), (.05, .05, .065), rot=(-30, 0, 0), k=.015, cut=True)
    c.score([(.1, -1.79, 2.3), (.1, -1.7, 2.33), (.1, -1.62, 2.38)], .02, .022, along=(1, 0, 0), reach=.12)
    c.score([(.1, -1.62, 2.55), (.1, -1.42, 2.72)], .04, .012, along=(1, 0, 0), reach=.12)
    c.ball((.1, -1.335, 2.835), (.08, .12, .1), k=.03, cut=True)
    c.ball((.082, -1.33, 2.832), (.07, .09, .08), k=.008)
    c.limb([(.08, -1.41, 2.85), (.108, -1.35, 2.885), (.1, -1.27, 2.88)], [.014, .022, .014], k=.02)
    c.limb([(.06, -1.1, 3.0), (.085, -1.1, 3.12), (.075, -1.13, 3.24)], [.04, .05, .008], k=.03, flat=((0, 1, 0), .6))
    c.limb([(.08, -1.15, 3.05), (.085, -1.155, 3.17)], [.022, .01], k=.015, cut=True)
    # forelegs
    c.ball((.2, -.6, 1.7), (.24, .46, .72), rot=(20, 0, 0), k=.09)
    c.limb([(.22, -.66, 1.5), (.27, -.9, 1.22), (.3, -1.02, 1.08)], [.15, .105, .085], k=.08)
    c.limb([(.3, -1.03, 1.07), (.335, -1.18, .76), (.35, -1.25, .62), (.36, -1.33, .5)], [.085, .052, .067, .052], k=.04)
    c.limb([(.36, -1.34, .5), (.36, -1.42, .38)], [.07, .1], k=.012)
    # hind legs
    c.limb([(.2, .66, 1.72), (.25, .64, 1.42), (.28, .72, 1.24), (.31, .93, .98)], [.27, .215, .15, .085], k=.1)
    c.limb([(.31, .97, 1.02), (.34, 1.06, .74), (.35, 1.12, .6), (.36, 1.22, .48)], [.082, .056, .069, .054], k=.04)
    c.limb([(.36, 1.23, .48), (.36, 1.27, .37)], [.072, .1], k=.012)
    c.score([(.4, -.42, 2.0), (.4, -.36, 1.7), (.4, -.5, 1.42)], .08, .02, along=(1, 0, 0), reach=.25)
    c.score([(.4, .42, 2.05), (.4, .34, 1.7), (.4, .46, 1.45)], .08, .02, along=(1, 0, 0), reach=.25)


def dancer(c):
    """Ballet dancer on one toe, the other foot at her knee, arms in a ring overhead. 1 high to the crown, the toe at 0."""
    c.ball((0, 0, .925), (.1, .118, .135), k=0)
    c.ball((0, -.02, .9), (.076, .09, .1), k=.03)
    c.limb([(0, -.06, .92), (0, -.068, .9)], [.006, .011], k=.012)
    c.ball((0, .055, .965), (.075, .07, .07), k=.008)                                  # bun
    c.limb([(0, .012, .9), (0, .014, .82)], [.029, .03], k=.03)
    c.limb([(-.075, .01, .795), (.075, .01, .795)], [.033, .033], k=.03)
    c.limb([(0, .005, .77), (0, .0, .69), (0, .004, .62), (0, .008, .555)], [.066, .064, .047, .062], k=.04, flat=((0, 1, 0), .75))
    c.ball((.03, -.035, .735), (.056, .05, .056), k=.025, pair=True)
    c.ball((.03, .03, .54), (.09, .1, .09), k=.03, pair=True)
    c.limb([(.09, .01, .8), (.17, -.045, .87), (.165, -.07, .98), (.09, -.085, 1.07), (.02, -.09, 1.09)], [.026, .021, .018, .013, .012], k=.02, pair=True)
    c.limb([(-.035, 0, .54), (-.03, -.008, .4), (-.022, -.005, .3), (-.014, .012, .2), (-.006, .003, .08), (0, 0, .035), (0, 0, .0)], [.05, .042, .029, .032, .017, .018, .009], k=.02)
    c.limb([(.04, 0, .54), (.13, -.05, .44), (.2, -.07, .36)], [.05, .04, .029], k=.02)
    c.limb([(.2, -.07, .36), (.12, -.045, .33), (.045, -.025, .31), (.0, -.03, .27)], [.029, .031, .017, .01], k=.015)


def bone(c, a, b, r=.06):
    """Long bone with its two knuckles at each end."""
    a, b = Vector(a), Vector(b)
    d = (b - a).normalized()
    s = d.cross(Vector((0, 0, 1))).normalized()
    c.limb([a, a + (b - a) * .3, a + (b - a) * .7, b], [r * 1.25, r * .8, r * .75, r * 1.2], k=.02)
    for q, e in ((a, -1), (b, 1)):
        for t in (-1, 1):
            c.ball(q + s * t * r * .95 + d * e * r * .3, (r * 2.4,) * 3, k=.03)
