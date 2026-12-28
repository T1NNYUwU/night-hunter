"""Gothic wardrobe to hide in; the doors open over their whole height (Poly Haven GothicCabinet_01, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("HideWardrobe")
q = dict(w=5.2, d=2.6, h=7.8, whole=True, tone=(.68, .8))
a.take("GothicCabinet_01", only=("_cabinet",), faces=3700, **q)
for name, doors in (("DoorL", ("door2", "door4")), ("DoorR", ("door1", "door3"))):
    a.part(name)
    a.take("GothicCabinet_01", only=doors, hinge=doors[0], faces=2300, **q)
a.save()
