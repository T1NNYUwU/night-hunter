"""Iron-bound chest (Poly Haven treasure_chest, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("Crate")
a.take("treasure_chest", w=2.6, d=1.7, h=1.9, faces=7500, tone=(.72, .7))
a.save()
