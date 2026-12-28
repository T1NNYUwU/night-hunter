"""The ghost: tall, starved, hunched, no eyes, a hanging jaw, a rotted mourning shroud. One part for each Motor6D joint."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("HunterRig", tile=2)


def body(mat, rows, n=10, caps=(True, True)):
    p.rings(mat, [[(x + a, y + b, z) for a, b in ring(rx, n, 0, ry)] for x, y, z, rx, ry in rows], 2, caps)


p.part("Torso", (0, .1, 3.7))
body("Skin", [(0, .1, 3.4, .42, .32), (0, .1, 3.9, .55, .38), (0, .2, 4.4, .36, .26), (0, .15, 5.1, .58, .42), (0, -.05, 5.8, .78, .5),
              (0, -.3, 6.35, .7, .4), (0, -.5, 6.65, .26, .25), (0, -.7, 6.95, .17, .18)])
for i in range(4):  # ribs and spine under the skin
    z = 4.95 + i * .26
    for s in (-1, 1):
        p.tube("Skin", [(0, -.36 - i * .07, z - .1), (s * .4, -.27 - i * .07, z), (s * .62, .1 - i * .06, z + .16)], .05, 4)
for i in range(6):
    p.ball("Skin", (.16, .2, .2), (0, .5 - max(0, i - 2) * .1, 4.4 + i * .33), 5, 3)
for s in (-1, 1):   # upper arms belong to the body
    p.ball("Skin", (.5, .5, .5), (s * .8, -.22, 6.2), 7, 4)
    p.tube("Skin", [(s * .82, -.2, 6.2), (s * 1.05, -.05, 5.4), (s * 1.18, .1, 4.65)], .17, 6, .11)
# shroud: a torn cape on the shoulders and a skirt that hangs in rags
rag = p.rng
n = 14
def torn(rows, low, deep):
    r = [[(a, y + b, z) for a, b in ring(rx, n, 0, ry)] for y, z, rx, ry in rows]
    r.append([(a * 1.06, low[0] + b * 1.06, low[1] + (deep if i % 2 else 0) * rag.uniform(.5, 1)) for i, (a, b) in enumerate(ring(low[2], n, 0, low[3]))])
    p.rings("Rag", r, 2, (False, False))
torn([(-.5, 6.75, .3, .3), (-.28, 6.42, .86, .5), (-.1, 5.9, 1.05, .62)], (.05, 5.0, 1.08, .64), .6)
torn([(.15, 4.55, .42, .33), (.1, 4.0, .66, .5), (.1, 3.0, .74, .62)], (.12, 1.5, .88, .74), 1.1)

p.part("Head", (0, -.65, 6.9))
body("Skin", [(0, -.95, 6.62, .13, .14), (0, -.95, 6.75, .2, .24), (0, -.92, 7.0, .27, .33), (0, -.88, 7.25, .33, .38), (0, -.82, 7.55, .36, .42),
              (0, -.76, 7.8, .24, .3), (0, -.74, 7.9, .08, .1)])
p.ball("Void", (.26, .16, .44), (0, -1.2, 6.92), 7, 5)      # the mouth, torn too wide
for s in (-1, 1):
    p.ball("Skin", (.2, .14, .12), (s * .15, -1.2, 7.36), 6, 3)  # brows over smooth skin: nothing under them
    for x in (.05, .1):
        p.box("Enamel", (.035, .04, .07), (s * x, -1.27, 7.08))
for i in range(11):  # wet hair
    a = math.radians(-15 + i * 21)
    x, y = math.cos(a), math.sin(a)
    low = rag.uniform(5.7, 6.5)
    p.tube("Hair", [(x * .1, -.76 + y * .1, 7.9), (x * .37, -.8 + y * .42, 7.5), (x * .42, -.78 + y * .46, 7.0), (x * .4, -.7 + y * .42, low)], .11, 3, .02)

for s, side in ((1, "Left"), (-1, "Right")):   # the ghost faces -Y, so its left is +X
    p.part(side + " Forearm", (s * 1.18, .1, 4.65))
    p.tube("Skin", [(s * 1.18, .1, 4.75), (s * 1.24, -.15, 3.9), (s * 1.22, -.4, 3.05)], .13, 6, .075)
    p.ball("Skin", (.2, .32, .42), (s * 1.22, -.46, 2.86), 6, 3)
    for k in range(4):
        y = -.62 + k * .1
        p.tube("Skin", [(s * 1.22, y, 2.75), (s * (1.27 - abs(k - 1.5) * .02), y - .1, 2.35), (s * 1.18, y - .06, 1.85 + abs(k - 1.2) * .1)], .042, 4, .012)
    p.tube("Skin", [(s * 1.16, -.58, 2.9), (s * 1.02, -.75, 2.6), (s * 1.04, -.78, 2.35)], .042, 4, .012)
    p.part(side + " Leg", (s * .3, .1, 3.7))
    p.tube("Skin", [(s * .28, .1, 3.75), (s * .34, 0, 2.9), (s * .33, -.12, 2.05), (s * .35, .05, 1.1), (s * .36, .16, .2)], .22, 6, .085)
    p.ball("Skin", (.27, .27, .3), (s * .33, -.14, 2.05), 6, 3)
    p.rings("Skin", [[(s * .36 + a * w, y, z) for a, z in ((-1, 0), (1, 0), (.7, h), (-.7, h))] for y, w, h in ((.28, .09, .2), (0, .12, .24), (-.35, .17, .1), (-.5, .13, .05))], 1)
p.save()
