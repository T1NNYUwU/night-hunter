"""Chased brass urn (Poly Haven brass_vase_03, CC0)."""
import os
import sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "_kit"))
from adopt import *

a = Adopt("statuette")
a.take("brass_vase_03", w=1.1, d=1.1, h=2.4, faces=2600, tone=(1.1, .55))
a.save()
