"""Two posts, two sagging lines, sheets that look like someone standing."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from kit import *

p = Piece("clothesline", tile=3)
W, H = 20, 8
for s in (-1, 1):
    p.box("Planks", (.3, .3, H), (s * (W / 2 - .15), 0, H / 2))
    p.box("Planks", (.22, 1.0, .22), (s * (W / 2 - .15), 0, H - .4))
    p.tube("Planks", [(s * (W / 2 - .15), 0, 6.9), (s * (W / 2 - .15), .42, 7.55)], .07, 4)
sag = lambda x: 7.6 - .45 * (1 - (x / (W / 2)) ** 2)
for y in (-.35, .35):
    p.tube("Card", [(x, y, sag(x)) for x in (-9.8, -6, -2, 2, 6, 9.8)], .03, 3)
for x, w, h, y, mat in ((-7, 3, 5.4, -.35, "Linen"), (-2.9, 2.6, 4.2, .35, "Linen"), (.4, 1.9, 3.4, -.35, "Rag"), (3.5, 3.0, 5.6, .35, "Linen"), (7.3, 2.6, 4.4, -.35, "Cloth")):
    rows = []
    n = 6
    for k, wave in ((0, .02), (.5, .08), (1, .13)):
        front = [(x - w / 2 + w * i / n, y + wave * math.cos(i * math.pi), sag(x) - h * k + (p.rng.uniform(-.25, .1) if k == 1 else 0)) for i in range(n + 1)]
        rows.append(front + [(a, b + .05, c) for a, b, c in front[::-1]])
    p.rings(mat, rows, 2)
p.save(size=(W, H, 1))
