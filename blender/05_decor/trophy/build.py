"""Old shield over two crossed swords, for the wall. Hung by its middle (Poly Haven kite_shield and antique_estoc, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("trophy")
for s in (-1, 1):
    a.take("antique_estoc", k=3.1, roll=180 + s * 40, at=(0, .02 + s * .07, -1.95), faces=1300, tone=(.6, .7))
a.take("kite_shield", h=3.5, at=(0, -.3, -1.85), faces=4300, tone=(.3, .7))
a.save(floor=False)
