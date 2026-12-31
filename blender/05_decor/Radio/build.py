"""Table radio of the coach house: a pointed-arch cabinet of about 1931, three lancets over the loudspeaker, a half-moon dial.

The Dial is a part of its own: the lobby lights it, and each player's own game puts it out."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("Radio", tile=1)
LOW, SPRING = .15, .74


def pointed(half, lean, low, spring, inset=0, x=0, n=14):
    """Outline of a pointed arch, drawn from two centres; inset makes a smaller one inside it, evenly all round."""
    r = half + lean - inset
    top = math.acos(lean / r)
    side = [(r * math.cos(top * i / n) - lean, spring + r * math.sin(top * i / n)) for i in range(n + 1)]
    return [(x + half - inset, low)] + [(x + a, z) for a, z in side] + [(x - a, z) for a, z in side[-2::-1]] + [(x - half + inset, low)]


def case(inset, low=SPRING):
    return pointed(.74, .25, low, SPRING, inset)


def moulding(mat, inner, outer, y0, y1):
    """Band that follows the arch, from one inset to another."""
    a, b = case(inner)[1:-1], case(outer)[1:-1]
    p.rings(mat, [[(i[0], y0, i[1]), (o[0], y0, o[1]), (o[0], y1, o[1]), (i[0], y1, i[1])] for i, o in zip(a, b)], None)


# plinth in three steps, cabinet
for w, d, z0, z1 in ((1.66, .98, 0, .07), (1.6, .93, .07, .11), (1.54, .88, .11, LOW)):
    p.box("Wood", (w, d, z1 - z0), (0, 0, (z0 + z1) / 2))
p.extrude("Wood", case(.03, LOW), "y", -.24, .42)
for k in range(5):                                 # air slots in the back
    p.box("Void", (.7, .012, .035), (0, .422, .42 + k * .09), chamfer=False)
# front board with the three lancets cut through it, cloth behind
LANCETS = [(.135, .08, .82, 1.2, 0), (.11, .065, .82, 1.03, -.32), (.11, .065, .82, 1.03, .32)]
b = bmesh.new()
for o in [case(.11, LOW)] + [pointed(h, c, z, s, 0, x, 8) for h, c, z, s, x in LANCETS]:
    v = [b.verts.new((x, -.37, z)) for x, z in o]
    for i in range(len(v)):
        b.edges.new((v[i - 1], v[i]))
bmesh.ops.triangle_fill(b, use_beauty=True, edges=b.edges[:])
deep = bmesh.ops.extrude_face_region(b, geom=b.faces[:])["geom"]
bmesh.ops.translate(b, vec=(0, .07, 0), verts=[g for g in deep if isinstance(g, bmesh.types.BMVert)])
p._add("Wood", b, 2)
p.extrude("Grille", case(.16, .7), "y", -.3, -.285, (True, False))
for h, c, z, s, x in LANCETS:                      # a bead round each opening
    o = [(a, -.372, q) for a, q in pointed(h, c, z, s, -.012, x, 8)]
    p.tube("Wood", o + [o[0]], .013, 5)
# arch mouldings, fluted pilasters with a cap
moulding("Wood", .1, 0, -.42, -.2)
moulding("Wood", .125, .1, -.395, -.33)
moulding("Wood", .03, -.012, -.44, -.4)
moulding("Brass", .14, .128, -.38, -.36)
for s in (-1, 1):
    x = s * .66
    p.box("Wood", (.16, .24, SPRING - LOW), (x, -.31, (SPRING + LOW) / 2))
    for k in range(4):
        p.tube("Wood", [(x + (k - 1.5) * .036, -.432, LOW + .05), (x + (k - 1.5) * .036, -.432, SPRING - .07)], .014, 5)
    p.box("Wood", (.2, .3, .035), (x, -.31, SPRING - .02))
    p.box("Wood", (.18, .28, .025), (x, -.31, SPRING - .05))
    p.box("Wood", (.18, .28, .035), (x, -.31, LOW + .02))
# half-moon dial: brass frame, scale and needle over the lit glass
C = (0, .5)
p.hoop("Brass", .2, .235, -.395, -.365, C, 0, 180, 24)
p.hoop("Brass", .235, .25, -.382, -.365, C, 0, 180, 24)
p.box("Brass", (.5, .03, .035), (0, -.38, C[1] - .017))
p.hoop("Brass", .001, .075, -.392, -.365, C, 0, 180, 14)
for i in range(13):
    a = math.radians(15 + i * 12.5)
    long = .035 if i % 3 == 0 else .02
    r = .19 - long / 2
    p.box("Void", (long, .006, .006), (r * math.cos(a), -.383, C[1] + r * math.sin(a)), rot=(0, -math.degrees(a), 0), chamfer=False)
a = math.radians(118)
p.box("Void", (.12, .006, .008), (.13 * math.cos(a), -.388, C[1] + .13 * math.sin(a)), rot=(0, -118, 0), chamfer=False)


def knob(x, z, r):
    p.m = move(x, -.37, z) @ turn("X", 90)
    p.lathe("Brass", [(r * 1.25, 0), (r * 1.25, .008), (r * 1.05, .014)], (0, 0, 0), 14, (False, True))
    n = 40                                         # ribbed grip
    rim = [[((q + (.05 * r if i % 2 else 0)) * math.cos(2 * math.pi * i / n), (q + (.05 * r if i % 2 else 0)) * math.sin(2 * math.pi * i / n), h) for i in range(n)] for q, h in ((r, .01), (r * .96, .06), (r * .8, .072))]
    p.rings("Void", rim, 2, (False, True), False)
    p.lathe("Brass", [(r * .42, .07), (r * .4, .077), (.001, .079)], (0, 0, 0), 10)
    p.m = None


knob(0, .335, .06)
knob(-.3, .275, .05)
knob(.3, .275, .05)
p.part("Dial")
p.hoop("Glow", .07, .205, -.38, -.37, C, 0, 180, 24)
p.save(pixels=1024)
